"""El «mpv» de la app Música, hecho con Qt: entiende las órdenes que manda musica.py y aparece como un reproductor más
(YouTube Music, YouTube y SoundCloud; Spotify suena en su propia app)."""
import json
import subprocess
import sys
import threading

from PySide6.QtCore import QObject, QUrl, Signal

from . import ordenes
from .servicios import MprisPlayer


class Tocador(MprisPlayer):
    listo = Signal(int, str)
    YO = None

    def __init__(self, medios):
        super().__init__(medios)
        Tocador.YO = self
        self.medios, self.urls, self.pos, self.pausa, self.vez, self.jug = medios, [], -1, False, 0, None
        self.pon(dbusName="mpv", identity="mpv", desktopEntry="mpv", canSeek=True, volumeSupported=True)
        self.listo.connect(self._listo)

    def _nace(self):
        from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
        self.jug = QMediaPlayer(self)
        self.sal = QAudioOutput(self)
        self.jug.setAudioOutput(self.sal)
        self.jug.positionChanged.connect(lambda ms: self.ancla(ms / 1000) if abs(ms / 1000 - self.position) > 1.2 else None)
        self.jug.durationChanged.connect(lambda ms: ms > 0 and self.pon(length=ms / 1000))
        self.jug.playbackStateChanged.connect(lambda _: self._estado())
        self.jug.mediaStatusChanged.connect(lambda s: self.orden(["playlist-next"]) if s == QMediaPlayer.MediaStatus.EndOfMedia else None)
        self.jug.errorOccurred.connect(lambda e, t: print("[musica]", t, file=sys.stderr))

    def _estado(self):
        e = self.jug.playbackState().value if self.jug else 0
        self.ancla(self.jug.position() / 1000)
        self.pon(playbackState=e, isPlaying=e == 1)

    def orden(self, c):
        """Una orden de mpv ya separada; corre en el hilo de la interfaz."""
        que, a = c[0], c[1:]
        if que == "get_property":
            return {"playlist-pos": self.pos, "pause": self.pausa, "idle-active": self.pos < 0}.get(a[0])
        if self.jug is None:
            self._nace()
        if que == "loadfile":
            if a[1:2] == ["replace"]:
                self.urls = [a[0]]
                self._ir(0)
            else:
                self.urls.append(a[0])
                if self.pos < 0:
                    self._ir(len(self.urls) - 1)
        elif que == "set_property" and a[0] == "pause" or que == "cycle":
            self.pausa = not self.pausa if que == "cycle" else bool(a[1])
            self.jug.pause() if self.pausa else self.jug.play()
        elif que == "set_property" and a[0] == "playlist-pos":
            self._ir(int(a[1]))
        elif que == "set_property" and a[0] == "volume":
            self.sal.setVolume(a[1] / 100)
        elif que == "playlist-next":
            self._ir(self.pos + 1)
        elif que == "playlist-prev":
            self._ir(max(0, self.pos - 1))
        elif que == "stop":
            self._ir(-1)
        self.pon(canGoNext=0 <= self.pos < len(self.urls) - 1, canGoPrevious=self.pos > 0)

    def _ir(self, n):
        self.vez += 1
        self.jug.stop()
        if not 0 <= n < len(self.urls):
            self.pos = -1
            self.medios.junta([])
            return
        self.pos, self.pausa = n, False
        u, vez = self.urls[n], self.vez
        self.pon(length=0.0, trackTitle="", trackArtist="", trackArtUrl="", metadata={"xesam:url": u}, uniqueId=self.uniqueId + 1)
        self.medios.junta([self])
        threading.Thread(target=self._busca, args=(u, vez), daemon=True).start()

    def _busca(self, u, vez):
        r = subprocess.run([ordenes.PYTHON, "-m", "yt_dlp", "--no-warnings", "--no-playlist", "-f", "bestaudio/best", "-J", u],
                           capture_output=True, **ordenes.SIN_VENTANA)
        self.listo.emit(vez, r.stdout.decode("utf-8", "replace") or json.dumps({"error": r.stderr.decode("utf-8", "replace")[-300:]}))

    def _listo(self, vez, t):
        if vez != self.vez:
            return
        d = json.loads(t)
        if not d.get("url"):
            print("[musica]", d.get("error", "sin audio"), file=sys.stderr)
            return self.orden(["playlist-next"])
        artista = d.get("artist") or d.get("uploader") or ""
        self.pon(trackTitle=d.get("track") or d.get("title") or "", trackArtist=artista, trackArtists=artista, trackArtUrl=d.get("thumbnail") or "",
                 length=float(d.get("duration") or 0))
        self.jug.setSource(QUrl(d["url"]))
        if not self.pausa:
            self.jug.play()
        self.trackChanged.emit()
        self.postTrackChanged.emit()

    def al_poner(self, n, v):
        if self.jug is None:
            return
        if n == "position":
            self.base, self.cuando = v, __import__("time").time()
            self.jug.setPosition(int(v * 1000))
        elif n == "volume":
            self.sal.setVolume(v)

    def hacer(self, que, v=None):
        c = {"alternar": ["cycle", "pause"], "play": ["set_property", "pause", False], "pausa": ["set_property", "pause", True],
             "alto": ["stop"], "sig": ["playlist-next"], "ant": ["playlist-prev"]}.get(que)
        if c:
            self.orden(c)
