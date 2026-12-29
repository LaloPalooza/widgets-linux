"""Servicios de Quickshell (Hyprland, ventanas, audio, reproductor, batería, Bluetooth, apps, avisos) con datos de Windows."""
import json
import os
import re
import subprocess
import sys
import threading
import time
from enum import IntEnum
from pathlib import Path

from PySide6.QtCore import QLocale, Property, QEnum, QObject, Qt, QThread, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QCursor, QGuiApplication, QImage
from PySide6.QtQml import QmlAttached
from PySide6.QtQuick import QQuickImageProvider

from . import ordenes
from .tipos import GlobalShortcut, IpcHandler, ObjectModel

WIN = sys.platform == "win32"
if WIN:
    from . import win


def props(ns, _escribe=(), **campos):
    """Declara propiedades con su señal «xChanged» dentro del cuerpo de una clase."""
    for n, (tipo, defecto) in campos.items():
        senal = ns[n + "Changed"] = Signal()

        def lee(s, n=n, d=defecto):
            return s.__dict__.get("_" + n, d)

        def pon(s, v, n=n, d=defecto):
            if s.__dict__.get("_" + n, d) != v:
                s.__dict__["_" + n] = v
                getattr(s, n + "Changed").emit()

        def usuario(s, v, n=n):
            getattr(s, "al_poner", lambda *_: None)(n, v)
            s.pon(**{n: v})
        ns[n] = Property(tipo, lee, usuario if n in _escribe else pon, notify=senal)


class Obj(QObject):
    def pon(self, **k):
        for n, v in k.items():
            d = self.__dict__
            if "_" + n not in d or d["_" + n] != v:
                d["_" + n] = v
                getattr(self, n + "Changed").emit()


# ---------- pantallas ----------
class ShellScreen(Obj):
    props(locals(), name=(str, ""), model=(str, ""), serialNumber=(str, ""), x=(int, 0), y=(int, 0), width=(int, 0), height=(int, 0),
          physicalPixelDensity=(float, 4.0), logicalPixelDensity=(float, 4.0), devicePixelRatio=(float, 1.0), orientation=(int, 0),
          primaryOrientation=(int, 0))

    def __init__(self, q, parent=None):
        super().__init__(parent)
        self.q = q
        q.geometryChanged.connect(self.lee)
        self.lee()

    def lee(self, *_):
        g = self.q.geometry()
        self.pon(name=re.sub(r"^\\\\\.\\", "", self.q.name()), model=self.q.model(), serialNumber=self.q.serialNumber(), x=g.x(), y=g.y(),
                 width=g.width(), height=g.height(), devicePixelRatio=self.q.devicePixelRatio())


# ---------- ventanas y escritorios ----------
class HyprlandWorkspace(Obj):
    props(locals(), id=(int, 1), name=(str, "1"), active=(bool, False), focused=(bool, False), urgent=(bool, False),
          hasFullscreen=(bool, False), toplevels=(QObject, None), monitor=(QObject, None), lastIpcObject=("QVariant", {}))

    def __init__(self, n, parent=None):
        super().__init__(parent)
        self._toplevels = ObjectModel(self)
        self.pon(id=n, name=str(n))

    @Slot()
    def activate(self):
        Escritorio.YO.ir_a(self.id)


class HyprlandMonitor(Obj):
    props(locals(), id=(int, 0), name=(str, ""), description=(str, ""), x=(int, 0), y=(int, 0), width=(int, 0), height=(int, 0),
          scale=(float, 1.0), activeWorkspace=(QObject, None), focused=(bool, False), lastIpcObject=("QVariant", {}))


class Toplevel(Obj):
    props(locals(), _escribe=("maximized", "minimized", "fullscreen"), appId=(str, ""), title=(str, ""), activated=(bool, False),
          maximized=(bool, False), minimized=(bool, False), fullscreen=(bool, False), screens=("QVariantList", []), parent=(QObject, None))
    closed = Signal()
    hwnd = 0

    def al_poner(self, n, v):
        if WIN and n == "minimized":
            win.minimizar(self.hwnd, v)
        elif WIN and n == "maximized":
            win.u32.ShowWindow(self.hwnd, 3 if v else 9)

    @Slot()
    def activate(self):
        if WIN:
            win.activar(self.hwnd)

    @Slot()
    def close(self):
        if WIN:
            win.cerrar(self.hwnd)

    @Slot("QVariant")
    def setRectangle(self, *_):
        pass


class HyprlandToplevel(Obj):
    props(locals(), address=(str, ""), title=(str, ""), activated=(bool, False), urgent=(bool, False), workspace=(QObject, None),
          monitor=(QObject, None), wayland=(QObject, None), lastIpcObject=("QVariant", {}))


class _Adjunto(QObject):
    cambio = Signal()

    def __init__(self, dueño=None):
        super().__init__(dueño)
        self._h = getattr(dueño, "hypr", None)
    address = Property(str, lambda s: s._h.address if s._h else "", notify=cambio)
    workspace = Property(QObject, lambda s: s._h.workspace if s._h else None, notify=cambio)
    title = Property(str, lambda s: s._h.title if s._h else "", notify=cambio)


@QmlAttached(_Adjunto)
class HyprlandToplevelQml(HyprlandToplevel):
    @staticmethod
    def qmlAttachedProperties(_, o):
        return _Adjunto(o)


def ficha_ventana(o):
    if isinstance(o, Toplevel):
        return o.hwnd
    if isinstance(o, HyprlandToplevel):
        return o.wayland.hwnd if o.wayland else 0
    return 0


class Escritorio(Obj):
    """Vigila las ventanas de Windows y sus escritorios virtuales; alimenta Hyprland y ToplevelManager."""
    YO = None
    cambio = Signal()

    def __init__(self, pantallas, parent=None):
        super().__init__(parent)
        Escritorio.YO = self
        self.pantallas = pantallas
        self.tops, self.hypr = ObjectModel(self), ObjectModel(self)
        self.escritorios, self.monitores = ObjectModel(self), ObjectModel(self)
        self.por, self.clientes, self.huella, self.activa = {}, [], None, None
        self.actual, self.total = 1, 1
        self._vd = None
        self.t = QTimer(self, interval=350)
        self.t.timeout.connect(self.mira)
        self.t.start()
        self.mira()

    def _virtuales(self):
        if not WIN:
            return 1, 1
        try:
            import platform
            if self._vd is None and not platform.release().isdigit():     # Windows Server se llama «2025Server»
                platform.release = lambda: "11"
            import pyvda
            self._vd = pyvda
            return pyvda.VirtualDesktop.current().number, len(pyvda.get_virtual_desktops())
        except Exception as e:                             # noqa: BLE001  versión de Windows que pyvda no conoce
            if self._vd is not False:
                print("[escritorios virtuales]", type(e).__name__, e, file=sys.stderr)
            self._vd = False
            return 1, 1

    def _de(self, h):
        if self._vd:
            try:
                return self._vd.AppView(h).desktop.number
            except Exception:                              # noqa: BLE001
                pass
        return self.actual

    def mira(self):
        self.n = getattr(self, "n", -1) + 1
        if self._vd is not False and self.n % 2 == 0:
            self.actual, self.total = self._virtuales()
        lista = win.ventanas() if WIN else []
        frente = win.u32.GetForegroundWindow() if WIN else 0
        if WIN and win.pid(frente) == os.getpid():
            frente = self.activa or 0                      # abrir un panel nuestro no cambia la app activa
        self.activa = frente
        huella = [(v["h"], v["titulo"], v["marco"], v["min"], v["max"], v["aqui"]) for v in lista], frente, self.actual, self.total, \
                 [(s.name, s.width, s.height) for s in self.pantallas()]
        if huella == self.huella:
            return
        self.huella = huella
        self._monitores()
        while len(self.escritorios._v) < self.total:
            self.escritorios.poner(self.escritorios._v + [HyprlandWorkspace(len(self.escritorios._v) + 1, self)])
        if len(self.escritorios._v) > self.total:
            self.escritorios.poner(self.escritorios._v[:self.total])
        viejos = self.por
        self.por, self.clientes = {}, []
        for v in lista:
            h = v["h"]
            if v["exe"]:                                    # programas sin acceso en el menú Inicio: el icono de su .exe
                Iconos.de.setdefault(v["clase"], v["exe"])
            t, y = viejos.pop(h, None) or self._nueva(h)
            n = self.actual if v["aqui"] else (y.workspace.id if y.workspace and y.workspace.id != self.actual else self._de(h))
            ws = self.escritorios._v[min(n, self.total) - 1]
            x, yy, an, al = self.logico(*v["marco"])
            m = next((m for m in self.monitores._v if m.x <= x + an / 2 < m.x + m.width and m.y <= yy + al / 2 < m.y + m.height),
                     self.monitores._v[0])
            llena = not v["min"] and (an, al) == (m.width, m.height) and (x, yy) == (m.x, m.y)
            t.pon(appId=v["clase"], title=v["titulo"], activated=h == frente, maximized=v["max"], minimized=v["min"], fullscreen=llena)
            c = {"address": hex(h), "class": v["clase"], "initialClass": v["clase"], "title": v["titulo"], "initialTitle": v["titulo"],
                 "at": [x, yy], "size": [an, al], "workspace": {"id": ws.id, "name": ws.name}, "monitor": m.id, "pid": v["pid"],
                 "mapped": True, "hidden": v["min"], "floating": True, "pinned": False, "xwayland": False,
                 "fullscreen": 2 if llena else 0, "focusHistoryID": 0 if h == frente else 1}
            y.pon(address=hex(h)[2:], title=v["titulo"], activated=h == frente, workspace=ws, monitor=m, wayland=t, lastIpcObject=c)
            self.por[h] = (t, y)
            self.clientes.append(c)
        self.tops.poner([t for t, _ in self.por.values()])
        self.hypr.poner([y for _, y in self.por.values()])
        for ws in self.escritorios._v:
            ws.toplevels.poner([y for _, y in self.por.values() if y.workspace is ws])
            ws.pon(active=ws.id == self.actual, focused=ws.id == self.actual, monitor=self.monitores._v[0],
                   hasFullscreen=any(t.fullscreen for t, y in self.por.values() if y.workspace is ws))
        for m in self.monitores._v:
            m.pon(activeWorkspace=self.escritorios._v[self.actual - 1])
        for t, y in viejos.values():
            t.closed.emit()
            QTimer.singleShot(3000, t.deleteLater)
            QTimer.singleShot(3000, y.deleteLater)
        self.cambio.emit()

    def logico(self, x, y, an, al):
        """Píxeles de Windows → los de Qt (pantallas con escala de 125 %, 150 %…)."""
        for s in QGuiApplication.screens():
            g, k = s.geometry(), s.devicePixelRatio()
            if g.x() <= x + an / 2 < g.x() + g.width() * k and g.y() <= y + al / 2 < g.y() + g.height() * k:
                return round(g.x() + (x - g.x()) / k), round(g.y() + (y - g.y()) / k), round(an / k), round(al / k)
        return x, y, an, al

    def _nueva(self, h):
        t, y = Toplevel(self), HyprlandToplevelQml(self)
        t.hwnd, t.hypr = h, y
        return t, y

    def _monitores(self):
        lista = []
        for i, s in enumerate(self.pantallas()):
            m = next((m for m in self.monitores._v if m.name == s.name), None) or HyprlandMonitor(self)
            m.pon(id=i, name=s.name, description=s.model, x=s.x, y=s.y, width=s.width, height=s.height)
            lista.append(m)
        self.monitores.poner(lista)
        p = QCursor.pos()
        for m in lista:
            m.pon(focused=len(lista) == 1 or (m.x <= p.x() < m.x + m.width and m.y <= p.y() < m.y + m.height))

    def frente(self):
        return self.por.get(self.activa)

    def datos(self, que):
        ws = [{"id": s.id, "name": s.name, "monitor": "", "windows": len(s.toplevels._v), "hasfullscreen": s.hasFullscreen}
              for s in self.escritorios._v]
        return {"clients": self.clientes, "workspaces": ws, "activeworkspace": ws[self.actual - 1] if ws else {}, "layers": {},
                "monitors": [{"id": m.id, "name": m.name, "description": m.description, "x": m.x, "y": m.y, "width": m.width,
                              "height": m.height, "scale": 1.0, "transform": 0, "focused": m.focused, "reserved": [0, 0, 0, 0],
                              "activeWorkspace": {"id": self.actual, "name": str(self.actual)},
                              "specialWorkspace": {"id": 0, "name": ""}} for m in self.monitores._v],
                "devices": {"keyboards": [{"main": True, "layout": QLocale.system().name()[:2], "active_keymap": QLocale.system().nativeLanguageName()}], "mice": []}, "cursorpos": {"x": QCursor.pos().x(), "y": QCursor.pos().y()},
                "activewindow": next((c for c in self.clientes if c["focusHistoryID"] == 0), {})}.get(que)

    def ir_a(self, n):
        if not self._vd:
            return
        try:
            while n > len(self._vd.get_virtual_desktops()) and n <= 10:
                self._vd.VirtualDesktop.create()
            self._vd.VirtualDesktop(n).go()
        except Exception as e:                             # noqa: BLE001
            print("[escritorios virtuales]", e, file=sys.stderr)
        self.mira()

    def mover(self, h, n):
        try:
            while n > len(self._vd.get_virtual_desktops()) and n <= 10:
                self._vd.VirtualDesktop.create()
            self._vd.AppView(h).move(self._vd.VirtualDesktop(n))
        except Exception as e:                             # noqa: BLE001
            print("[escritorios virtuales]", e, file=sys.stderr)
        self.mira()

    def despachar(self, t):
        """hl.dsp.… de Hyprland."""
        dir_ = re.search(r'address:(0x[0-9a-f]+)', t)
        h = int(dir_[1], 16) if dir_ else self.activa
        ws = re.search(r'workspace\s*=\s*"?(r?[+-]?\d+)"?', t)
        if "dsp.global" in t:
            n = re.search(r'quickshell:(\w+)', t)
            g = GlobalShortcut.TODOS.get(n[1]) if n else None
            if g:
                g.pressed.emit()
                g.released.emit()
        elif "dsp.focus" in t and ws:
            v = ws[1]
            self.ir_a(max(1, self.actual + int(v[1:]) if v.startswith("r") else int(v)))
        elif "dsp.focus" in t and h and WIN:
            win.activar(h)
        elif "window.close" in t and h and WIN:
            win.cerrar(h)
        elif "window.move" in t and ws and h:
            self.mover(h, int(ws[1]))


class HyprlandEvent(QObject):
    def __init__(self, n, parent=None):
        super().__init__(parent)
        self._n = n
    name = Property(str, lambda s: s._n, constant=True)
    data = Property(str, lambda s: "", constant=True)

    @Slot(int, result="QVariantList")
    def parse(self, n):
        return [""] * n


class Hyprland(QObject):
    cambio = Signal()
    rawEvent = Signal(QObject, arguments=["event"])

    def __init__(self, e, parent=None):
        super().__init__(parent)
        self.e = e
        self._ev = HyprlandEvent("cambio", self)
        e.cambio.connect(self.cambio)
        e.cambio.connect(lambda: self.rawEvent.emit(self._ev))
    workspaces = Property(QObject, lambda s: s.e.escritorios, constant=True)
    monitors = Property(QObject, lambda s: s.e.monitores, constant=True)
    toplevels = Property(QObject, lambda s: s.e.hypr, constant=True)
    focusedMonitor = Property(QObject, lambda s: next((m for m in s.e.monitores._v if m.focused), s.e.monitores._v[0]), notify=cambio)
    focusedWorkspace = Property(QObject, lambda s: s.e.escritorios._v[s.e.actual - 1], notify=cambio)
    activeToplevel = Property(QObject, lambda s: (s.e.frente() or (None, None))[1], notify=cambio)
    usingLua = Property(bool, lambda s: True, constant=True)
    requestSocketPath = Property(str, lambda s: "", constant=True)
    eventSocketPath = Property(str, lambda s: "", constant=True)

    @Slot(str)
    def dispatch(self, t):
        self.e.despachar(t)

    @Slot("QVariant", result=QObject)
    def monitorFor(self, s):
        n = getattr(s, "name", None)
        return next((m for m in self.e.monitores._v if m.name == n), None)

    @Slot()
    def refreshMonitors(self): pass

    @Slot()
    def refreshWorkspaces(self): pass

    @Slot()
    def refreshToplevels(self): pass


class ToplevelManager(QObject):
    cambio = Signal()

    def __init__(self, e, parent=None):
        super().__init__(parent)
        self.e = e
        e.cambio.connect(self.cambio)
    toplevels = Property(QObject, lambda s: s.e.tops, constant=True)
    activeToplevel = Property(QObject, lambda s: (s.e.frente() or (None, None))[0], notify=cambio)


# ---------- audio ----------
class PwAudio(Obj):
    props(locals(), _escribe=("volume", "muted"), volume=(float, 0.0), muted=(bool, False), volumes=("QVariantList", []), channels=("QVariantList", []))
    control = None

    def al_poner(self, n, v):
        c = self.control
        if c is None:
            return
        try:
            if n == "volume":
                v = max(0.0, min(1.0, v))
                c.SetMasterVolumeLevelScalar(v, None) if hasattr(c, "SetMasterVolumeLevelScalar") else c.SetMasterVolume(v, None)
            else:
                c.SetMute(int(v), None)
        except OSError as e:
            print("[audio]", e, file=sys.stderr)

    def lee(self):
        c = self.control
        v = c.GetMasterVolumeLevelScalar() if hasattr(c, "GetMasterVolumeLevelScalar") else c.GetMasterVolume()
        self.pon(volume=round(v, 3), muted=bool(c.GetMute()))


class PwNode(Obj):
    props(locals(), id=(int, 0), name=(str, ""), description=(str, ""), nickname=(str, ""), isSink=(bool, True), isStream=(bool, False),
          ready=(bool, True), type=(int, 0), properties=("QVariantMap", {}), audio=(PwAudio, None))

    def __init__(self, parent=None):
        super().__init__(parent)
        self._audio = PwAudio(self)


class Pipewire(Obj):
    props(locals(), _escribe=("preferredDefaultAudioSink", "preferredDefaultAudioSource"), defaultAudioSink=(PwNode, None),
          defaultAudioSource=(PwNode, None), preferredDefaultAudioSink=(QObject, None), preferredDefaultAudioSource=(QObject, None),
          nodes=(QObject, None), linkGroups=(QObject, None), links=(QObject, None), ready=(bool, True))

    def __init__(self, parent=None):
        super().__init__(parent)
        self._nodes, self._linkGroups, self._links = ObjectModel(self), ObjectModel(self), ObjectModel(self)
        self.por = {}
        self.n = 0
        if WIN:
            import comtypes
            try:
                comtypes.CoInitialize()
            except OSError:
                pass
            self.t = QTimer(self, interval=400)
            self.t.timeout.connect(self.mira)
            self.t.start()
            self.mira()

    def al_poner(self, n, v):
        if WIN and isinstance(v, PwNode):
            from pycaw.pycaw import AudioUtilities
            try:
                AudioUtilities.SetDefaultDevice(v.clave)
                self.n = 0
            except Exception as e:                         # noqa: BLE001
                print("[audio] cambiar dispositivo:", e, file=sys.stderr)

    def _nodo(self, clave, **k):
        n = self.por.get(clave)
        if n is None:
            n = self.por[clave] = PwNode(self)
            n.clave = clave
            k["id"] = len(self.por)
        n.pon(**k)
        return n

    def mira(self):
        try:
            if self.n % 8 == 0:
                self._lista()
            for nodo in self._nodes._v:
                nodo.audio.lee()
        except Exception as e:                             # noqa: BLE001  se desconectó un dispositivo: volver a listar
            if str(e) != getattr(self, "aviso", ""):        # sin salida de audio se repetiría siempre
                self.aviso = str(e)
                print("[audio]", type(e).__name__, e, file=sys.stderr)
            self.n = -1
        self.n += 1

    def _lista(self):
        from ctypes import POINTER, cast
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
        nodos, enum = [], AudioUtilities.GetDeviceEnumerator()
        for flujo, sink in ((0, True), (1, False)):
            try:
                pred = enum.GetDefaultAudioEndpoint(flujo, 1).GetId()
            except OSError:
                pred = None
            col = enum.EnumAudioEndpoints(flujo, 1)
            elegido = None
            for i in range(col.GetCount()):
                d = col.Item(i)
                ident = d.GetId()
                nombre = AudioUtilities.CreateDevice(d).FriendlyName or ident
                n = self._nodo(ident, name=ident, description=nombre, nickname=nombre.split(" (")[0], isSink=sink,
                               properties={"device.icon-name": "audio-card"})
                if n.audio.control is None:
                    n.audio.control = cast(d.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None), POINTER(IAudioEndpointVolume))
                nodos.append(n)
                if ident == pred:
                    elegido = n
            self.pon(**{"defaultAudioSink" if sink else "defaultAudioSource": elegido})
        for s in AudioUtilities.GetAllSessions():
            if s.ProcessId and s.State != 2:
                nombre = (s.Process.name() if s.Process else "").removesuffix(".exe")
                n = self._nodo(s.InstanceIdentifier, name=nombre, description=s.DisplayName or nombre, isSink=True, isStream=True,
                               properties={"application.name": nombre.capitalize(), "application.icon-name": nombre.lower(),
                                           "node.name": nombre, "media.name": ""})
                n.audio.control = s.SimpleAudioVolume
                nodos.append(n)
        self._nodes.poner(nodos)


# ---------- reproductor ----------
class MprisPlaybackState(QObject):
    @QEnum
    class E(IntEnum):
        Stopped = 0
        Playing = 1
        Paused = 2


class MprisLoopState(QObject):
    E = QEnum(IntEnum("E", {"None": 0, "Track": 1, "Playlist": 2}))


class MprisPlayer(Obj):
    props(locals(), _escribe=("position", "shuffle", "loopState", "volume", "isPlaying"), dbusName=(str, ""), identity=(str, ""),
          desktopEntry=(str, ""), uniqueId=(int, 0), trackTitle=(str, ""), trackArtist=(str, ""), trackArtists=(str, ""), trackAlbum=(str, ""),
          trackAlbumArtist=(str, ""), trackArtUrl=(str, ""), metadata=("QVariantMap", {}), length=(float, 0.0), lengthSupported=(bool, True),
          positionSupported=(bool, True), playbackState=(int, 0), isPlaying=(bool, False), canPlay=(bool, True), canPause=(bool, True),
          canTogglePlaying=(bool, True), canGoNext=(bool, False), canGoPrevious=(bool, False), canSeek=(bool, False), canControl=(bool, True),
          canQuit=(bool, False), canRaise=(bool, True), volume=(float, 1.0), volumeSupported=(bool, False), loopSupported=(bool, False),
          loopState=(int, 0), shuffleSupported=(bool, False), shuffle=(bool, False), rate=(float, 1.0), position=(float, 0.0))
    postTrackChanged = Signal()
    trackChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.base, self.cuando = 0.0, time.time()
        self.t = QTimer(self, interval=1000)
        self.t.timeout.connect(self._avanza)
        self.t.start()

    def _avanza(self):
        if self.isPlaying:
            self.pon(position=min(self.length or 1e9, self.base + time.time() - self.cuando))

    def ancla(self, pos):
        self.base, self.cuando = pos, time.time()
        self.pon(position=pos)

    def al_poner(self, n, v):
        if n == "position":
            self.base, self.cuando = v, time.time()
        self.hacer(n, v)

    def hacer(self, *a):
        Medios.YO.pedir(self.dbusName, *a)

    @Slot()
    def togglePlaying(self): self.hacer("alternar")

    @Slot()
    def play(self): self.hacer("play")

    @Slot()
    def pause(self): self.hacer("pausa")

    @Slot()
    def stop(self): self.hacer("alto")

    @Slot()
    def next(self): self.hacer("sig")

    @Slot()
    def previous(self): self.hacer("ant")

    @Slot(float)
    def seek(self, d): self.position = max(0.0, self.position + d)

    @Slot(name="raise")
    def raise_(self):
        for t in Escritorio.YO.tops._v:
            if t.appId and t.appId in self.dbusName.lower():
                t.activate()


class Medios(QObject):
    """Mpris: lo que esté sonando en Windows (Spotify, navegadores, reproductores) con la API de controles multimedia."""
    YO = None
    datos = Signal(str)

    def __init__(self, cache, parent=None):
        super().__init__(parent)
        Medios.YO = self
        self.lista, self.sesiones, self.propios = ObjectModel(self), [], []
        self.por, self.cache, self.pedidos, self.bucle = {}, Path(cache), [], None
        self.datos.connect(self._aplica)
        if WIN:
            threading.Thread(target=self._hilo, daemon=True).start()
    players = Property(QObject, lambda s: s.lista, constant=True)

    def junta(self, propios):
        """Las sesiones de Windows más el reproductor de la app Música."""
        self.propios = propios
        self.lista.poner(self.sesiones + propios)

    def pedir(self, *a):
        self.pedidos.append(a)

    def _hilo(self):
        import asyncio
        try:
            asyncio.run(self._corre())
        except Exception as e:                             # noqa: BLE001
            print("[reproductor]", type(e).__name__, e, file=sys.stderr)

    async def _corre(self):
        import asyncio
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as G
        g, antes, n = await G.request_async(), None, 0
        self.cache.mkdir(parents=True, exist_ok=True)
        self.tapas = {}
        while True:
            while self.pedidos:
                quien, que, *v = self.pedidos.pop(0)
                for s in g.get_sessions():
                    if s.source_app_user_model_id == quien:
                        await self._hace(s, que, v[0] if v else None)
                n = 0
            if n % 5 == 0:
                lista = []
                for s in g.get_sessions():
                    try:
                        lista.append(await self._lee(s))
                    except OSError:
                        pass
                t = json.dumps(lista)
                if t != antes:
                    antes = t
                    self.datos.emit(t)
            n += 1
            await asyncio.sleep(0.1)

    async def _hace(self, s, que, v):
        from winrt.windows.media import MediaPlaybackAutoRepeatMode as R
        f = {"alternar": s.try_toggle_play_pause_async, "play": s.try_play_async, "pausa": s.try_pause_async, "alto": s.try_stop_async,
             "sig": s.try_skip_next_async, "ant": s.try_skip_previous_async}.get(que)
        if f:
            await f()
        elif que == "position":
            await s.try_change_playback_position_async(int(v * 1e7))
        elif que == "shuffle":
            await s.try_change_shuffle_active_async(bool(v))
        elif que == "loopState":
            await s.try_change_auto_repeat_mode_async(R(v))

    async def _lee(self, s):
        m, i, t = await s.try_get_media_properties_async(), s.get_playback_info(), s.get_timeline_properties()
        c = i.controls
        clave = f"{s.source_app_user_model_id}|{m.title}|{m.artist}|{m.album_title}"
        if not self.tapas.get(clave) and m.thumbnail is not None:
            self.tapas[clave] = await self._tapa(m.thumbnail, clave)
        dur, pos = t.end_time.total_seconds(), t.position.total_seconds()
        return {"dbusName": s.source_app_user_model_id, "titulo": m.title or "", "artista": m.artist or "", "album": m.album_title or "",
                "tapa": self.tapas.get(clave) or "", "estado": {4: 1, 5: 2}.get(int(i.playback_status), 0), "dur": round(dur, 1),
                "pos": round(pos, 1), "hora": t.last_updated_time.timestamp(), "sig": c.is_next_enabled, "ant": c.is_previous_enabled,
                "mover": c.is_playback_position_enabled, "azar": i.is_shuffle_active, "azarok": c.is_shuffle_enabled,
                "rep": int(i.auto_repeat_mode) if i.auto_repeat_mode is not None else 0, "repok": c.is_repeat_enabled}

    async def _tapa(self, ref, clave):
        import hashlib
        from winrt.windows.storage.streams import Buffer, InputStreamOptions
        try:
            f = await ref.open_read_async()
            b = Buffer(f.size)
            await f.read_async(b, b.capacity, InputStreamOptions.READ_AHEAD)
            p = self.cache / (hashlib.sha1(clave.encode()).hexdigest()[:16] + ".jpg")
            p.write_bytes(bytes(b))
            return QUrl.fromLocalFile(str(p)).toString()
        except OSError:
            return ""

    @Slot(str)
    def _aplica(self, t):
        nuevos, salida = {}, []
        for d in json.loads(t):
            n = d["dbusName"]
            p = self.por.pop(n, None) or MprisPlayer(self)
            otra = (d["titulo"], d["artista"], d["album"]) != (p.trackTitle, p.trackArtist, p.trackAlbum)
            corto = re.split(r"[!_\\]", n)[0].split(".")[-1].removesuffix(".exe") or n
            corto = corto.removesuffix("exe").rstrip(".") if n.lower().endswith(".exe") else corto
            p.pon(dbusName=n, identity=corto, desktopEntry=corto.lower(), trackTitle=d["titulo"], trackArtist=d["artista"],
                  trackArtists=d["artista"], trackAlbum=d["album"], length=d["dur"], canGoNext=d["sig"], canGoPrevious=d["ant"],
                  canSeek=d["mover"], shuffleSupported=d["azarok"], shuffle=bool(d["azar"]), loopSupported=d["repok"], loopState=d["rep"],
                  playbackState=d["estado"], isPlaying=d["estado"] == 1,
                  metadata={"xesam:title": d["titulo"], "xesam:artist": [d["artista"]], "xesam:album": d["album"]})
            pasado = time.time() - d["hora"] if d["estado"] == 1 and d["hora"] > 1e9 else 0
            if otra or abs(d["pos"] + pasado - p.position) > 1.5:
                p.ancla(min(d["dur"] or 1e9, d["pos"] + pasado))
            if otra:
                p.pon(uniqueId=p.uniqueId + 1)
            p.pon(trackArtUrl=d["tapa"])
            if otra:
                p.trackChanged.emit()
                p.postTrackChanged.emit()
            nuevos[n] = p
            salida.append(p)
        viejos, self.por = self.por, nuevos
        self.sesiones = salida
        self.junta(self.propios)
        for p in viejos.values():
            QTimer.singleShot(2000, p.deleteLater)


# ---------- batería y perfiles ----------
class UPowerDeviceState(QObject):
    @QEnum
    class E(IntEnum):
        Unknown = 0
        Charging = 1
        Discharging = 2
        Empty = 3
        FullyCharged = 4
        PendingCharge = 5
        PendingDischarge = 6


class UPowerDevice(Obj):
    props(locals(), isLaptopBattery=(bool, False), isPresent=(bool, False), ready=(bool, True), state=(int, 0), percentage=(float, 1.0),
          changeRate=(float, 0.0), timeToEmpty=(float, 0.0), timeToFull=(float, 0.0), healthSupported=(bool, False), healthPercentage=(float, 0.0),
          energy=(float, 0.0), energyCapacity=(float, 0.0), model=(str, ""), iconName=(str, ""), nativePath=(str, ""), type=(int, 2))


class UPower(Obj):
    props(locals(), displayDevice=(UPowerDevice, None), devices=(QObject, None), onBattery=(bool, False))

    def __init__(self, parent=None):
        super().__init__(parent)
        self._displayDevice, self._devices = UPowerDevice(self), ObjectModel(self)
        self.t = QTimer(self, interval=5000)
        self.t.timeout.connect(self.mira)
        self.t.start()
        self.mira()

    def mira(self):
        import psutil
        b = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
        if b is None:
            return
        d = self._displayDevice
        lleno = b.percent >= 99.5
        d.pon(isLaptopBattery=True, isPresent=True, percentage=b.percent / 100, timeToEmpty=float(max(0, b.secsleft or 0)) if not b.power_plugged else 0.0,
              state=int(UPowerDeviceState.E.FullyCharged if lleno and b.power_plugged else UPowerDeviceState.E.Charging if b.power_plugged
                        else UPowerDeviceState.E.Discharging))
        self.pon(onBattery=not b.power_plugged)
        self._devices.poner([d])


class PowerProfile(QObject):
    @QEnum
    class E(IntEnum):
        PowerSaver = 0
        Balanced = 1
        Performance = 2


class PowerProfiles(Obj):
    """Modo de energía de Windows (el deslizador de Configuración)."""
    props(locals(), _escribe=("profile",), profile=(int, 1), hasPerformanceProfile=(bool, True), degradationReason=(int, 0), holds=("QVariantList", []))
    MODOS = {0: "{961cc777-2547-4f9d-8174-7d86181b8a7a}", 1: "{00000000-0000-0000-0000-000000000000}",
             2: "{ded574b5-45a0-4f42-8737-46345c09c238}"}

    def __init__(self, parent=None):
        super().__init__(parent)
        if WIN:
            import ctypes
            self.dll, g = ctypes.WinDLL("powrprof"), win.GUID(self.MODOS[1])
            try:
                self.dll.PowerGetEffectiveOverlayScheme(ctypes.byref(g))
            except AttributeError:
                return
            self.pon(profile=next((k for k, v in self.MODOS.items() if bytes(win.GUID(v)) == bytes(g)), 1))

    def al_poner(self, n, v):
        if WIN and n == "profile":
            f = self.dll.PowerSetActiveOverlayScheme
            f.argtypes = [win.GUID]
            f(win.GUID(self.MODOS[int(v)]))


# ---------- Bluetooth ----------
class BluetoothDevice(Obj):
    props(locals(), name=(str, ""), deviceName=(str, ""), address=(str, ""), icon=(str, ""), connected=(bool, False), paired=(bool, False),
          bonded=(bool, False), trusted=(bool, False), blocked=(bool, False), pairing=(bool, False), state=(int, 0),
          batteryAvailable=(bool, False), battery=(float, 0.0), adapter=(QObject, None))

    @Slot(name="connect")
    def connect_(self): ordenes.suelta(["xdg-open", "ms-settings:bluetooth"])

    @Slot(name="disconnect")
    def disconnect_(self): ordenes.suelta(["xdg-open", "ms-settings:bluetooth"])

    @Slot()
    def pair(self): ordenes.suelta(["xdg-open", "ms-settings:bluetooth"])

    @Slot()
    def forget(self): ordenes.suelta(["xdg-open", "ms-settings:bluetooth"])

    @Slot()
    def cancelPair(self): pass


class BluetoothAdapter(Obj):
    props(locals(), _escribe=("enabled", "discovering"), name=(str, "Bluetooth"), adapterId=(str, "hci0"), enabled=(bool, False),
          discovering=(bool, False), discoverable=(bool, False), pairable=(bool, False), state=(int, 0), devices=(QObject, None))

    def al_poner(self, n, v):
        if n == "enabled":
            Bluetooth.YO.radio(v)


class Bluetooth(Obj):
    YO = None
    props(locals(), defaultAdapter=(BluetoothAdapter, None), adapters=(QObject, None), devices=(QObject, None))
    datos = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        Bluetooth.YO = self
        self._adapters, self._devices, self.por, self.quiere = ObjectModel(self), ObjectModel(self), {}, None
        self.datos.connect(self._aplica)
        if WIN:
            threading.Thread(target=self._hilo, daemon=True).start()

    def radio(self, si):
        self.quiere = si

    def _hilo(self):
        import asyncio
        try:
            asyncio.run(self._corre())
        except Exception as e:                             # noqa: BLE001
            print("[bluetooth]", type(e).__name__, e, file=sys.stderr)

    async def _corre(self):
        import asyncio
        from winrt.windows.devices.bluetooth import BluetoothConnectionStatus as C, BluetoothDevice as B
        from winrt.windows.devices.enumeration import DeviceInformation
        from winrt.windows.devices.radios import Radio, RadioKind, RadioState
        n = 0
        while True:
            r = next((r for r in await Radio.get_radios_async() if r.kind == RadioKind.BLUETOOTH), None)
            if r is None:
                return
            if self.quiere is not None:
                q, self.quiere = self.quiere, None
                await r.set_state_async(RadioState.ON if q else RadioState.OFF)
            if n % 20 == 0:
                lista = []
                for d in await DeviceInformation.find_all_async_aqs_filter(B.get_device_selector_from_pairing_state(True)):
                    b = await B.from_id_async(d.id)
                    if b:
                        lista.append({"id": d.id, "nombre": b.name, "con": b.connection_status == C.CONNECTED,
                                      "clase": int(b.class_of_device.major_class)})
                self.datos.emit(json.dumps({"on": r.state == RadioState.ON, "lista": lista}))
            n += 1
            await asyncio.sleep(0.5)
            if self.quiere is not None:
                n = 0

    @Slot(str)
    def _aplica(self, t):
        d = json.loads(t)
        if self._adapters.rowCount() == 0:
            a = BluetoothAdapter(self)
            a._devices = self._devices
            self._adapters.poner([a])
            self.pon(defaultAdapter=a)
        self.defaultAdapter.pon(enabled=d["on"])
        lista = []
        for x in d["lista"]:
            o = self.por.setdefault(x["id"], None) or BluetoothDevice(self)
            self.por[x["id"]] = o
            o.pon(name=x["nombre"], deviceName=x["nombre"], address=x["id"][-17:], connected=x["con"], paired=True, bonded=True, trusted=True,
                  icon={4: "audio-headset", 2: "phone", 5: "input-mouse", 1: "computer"}.get(x["clase"], "bluetooth"), state=1 if x["con"] else 0)
            lista.append(o)
        self._devices.poner(lista)


# ---------- aplicaciones ----------
class DesktopEntry(Obj):
    props(locals(), id=(str, ""), name=(str, ""), genericName=(str, ""), comment=(str, ""), icon=(str, ""), execString=(str, ""),
          command=("QVariantList", []), workingDirectory=(str, ""), noDisplay=(bool, False), runInTerminal=(bool, False),
          categories=("QVariantList", []), keywords=("QVariantList", []), actions=("QVariantList", []), startupClass=(str, ""))

    @Slot()
    def execute(self):
        if self.id.startswith("lalo:"):
            return ordenes.suelta(self.command)
        if WIN:
            os.startfile(self.execString)                  # noqa: S606


class DesktopEntries(QObject):
    applicationsChanged = Signal()
    datos = Signal(str)
    # Apps sin .exe a la vista: el nombre del proceso con que se ven abiertas
    CLASES = {"microsoft.windows.explorer": "explorer", "microsoft.windowsterminal": "windowsterminal", "microsoft.windowsnotepad": "notepad",
              "windows.immersivecontrolpanel": "systemsettings", "microsoft.windowscalculator": "calculatorapp", "microsoft.paint": "mspaint"}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lista, self.por = ObjectModel(self), {}
        self.datos.connect(self._aplica)
        self.t = QTimer(self, interval=300000)
        self.t.timeout.connect(self.busca)
        self.t.start()
        self.busca()
    applications = Property(QObject, lambda s: s.lista, constant=True)

    def busca(self):
        if WIN:
            threading.Thread(target=self._hilo, daemon=True).start()

    def _hilo(self):
        guion = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8; $s=New-Object -ComObject Shell.Application; "
                 "$s.NameSpace('shell:AppsFolder').Items() | ForEach-Object { [pscustomobject]@{n=$_.Name;i=$_.Path;"
                 "d=$_.ExtendedProperty('System.Link.TargetParsingPath')} } | ConvertTo-Json -Compress")
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", guion], capture_output=True, creationflags=0x08000000)
        self.datos.emit(r.stdout.decode("utf-8", "replace"))

    @Slot(str)
    def _aplica(self, t):
        try:
            apps = json.loads(t)
        except ValueError:
            print("[apps] no se pudo leer la lista:", t[:200], file=sys.stderr)
            return
        lista = []
        for a in apps if isinstance(apps, list) else [apps]:
            i, exe_ = a["i"], os.path.basename(a.get("d") or "")
            if re.search(r"\.(url|html?|chm|txt|pdf)$", a.get("d") or i, re.I) or i.startswith("http"):
                continue
            clase = exe_[:-4].lower() if exe_.lower().endswith(".exe") else win.nombre_limpio(a["n"]) if WIN else ""
            clase = self.CLASES.get(i.split("_")[0].lower(), clase)
            e = self.por.get(i) or DesktopEntry(self)
            nombre_icono = "app:" + i
            Iconos.de[nombre_icono.lower()] = f"shell:AppsFolder\\{i}"
            Iconos.de.setdefault(clase, f"shell:AppsFolder\\{i}")
            e.pon(id=i, name=a["n"], icon=nombre_icono, execString=f"shell:AppsFolder\\{i}", command=["explorer.exe", f"shell:AppsFolder\\{i}"],
                  startupClass=clase, comment="")
            self.por[i] = e
            lista.append(e)
        for i, n, icono, *c in (("lalo:musica", "Música", "Spotify", "sh", "abrir-musica.sh"),
                                ("lalo:fondos", "Fondos de pantalla", "photos", "sh", "abrir-fondos.sh")):
            e = self.por.get(i) or DesktopEntry(self)
            e.pon(id=i, name=n, icon="lalo:" + i[5:], command=c, execString=" ".join(c), startupClass=i)
            self.por[i] = e
            lista.append(e)
        self.lista.poner(sorted(lista, key=lambda e: e.name.lower()))
        self.applicationsChanged.emit()

    @Slot(str, result=QObject)
    def byId(self, i):
        return self.por.get(i) or self.heuristicLookup(i)

    @Slot(str, result=QObject)
    def heuristicLookup(self, n):
        n = (n or "").lower().removesuffix(".desktop")
        if not n:
            return None
        limpio = re.sub(r"[^a-z0-9]+", "", n)
        for e in self.lista._v:
            if e.startupClass == n or e.id.lower() == n or e.icon.lower() == n:
                return e
        return next((e for e in self.lista._v if re.sub(r"[^a-z0-9]+", "", e.name.lower()) == limpio), None)


class Iconos(QQuickImageProvider):
    """image://icono/NOMBRE : iconos de apps y archivos de Windows, y los que trae la interfaz."""
    de = {}                                   # nombre → ruta del .exe o de la app
    ALIAS = {"firefox": "firefox", "application-x-executable": "", "inode-directory": "C:\\Windows", "folder": "C:\\Windows"}

    def __init__(self, carpeta):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.carpeta = Path(carpeta)

    @classmethod
    def existe(cls, n):
        return bool(n) and n.lower() in cls.de

    def requestImage(self, ident, tam, pedido):
        from urllib.parse import unquote
        n = unquote(ident).lower()
        lado = max(16, min(256, pedido.width() if pedido.width() > 0 else 96))
        img = None
        if n.startswith("lalo:"):
            from PySide6.QtGui import QColor, QFont, QPainter
            img = QImage(lado, lado, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(Qt.GlobalColor.transparent)
            p = QPainter(img)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#7a4fb5" if n == "lalo:musica" else "#3f6fb5"))
            p.drawRoundedRect(0, 0, lado, lado, lado * 0.26, lado * 0.26)
            f = QFont("Material Symbols Rounded")
            f.setPixelSize(int(lado * 0.64))
            p.setFont(f)
            p.setPen(QColor("white"))
            p.drawText(img.rect(), Qt.AlignmentFlag.AlignCenter, "music_note" if n == "lalo:musica" else "wallpaper")
            p.end()
            return img
        if WIN:
            import ctypes
            ctypes.windll.ole32.CoInitializeEx(None, 0)
            img = win.icono(self.de.get(n) or (r"C:\Windows\explorer.exe" if "director" in n or "folder" in n else r"C:\Windows\System32\cmd.exe"), 256 if lado > 96 else 96)
        if img is None or img.isNull():
            img = QImage(lado, lado, QImage.Format.Format_ARGB32_Premultiplied)
            img.fill(Qt.GlobalColor.transparent)
            return img
        return img.scaled(lado, lado, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


# ---------- avisos ----------
class NotificationUrgency(QObject):
    @QEnum
    class E(IntEnum):
        Low = 0
        Normal = 1
        Critical = 2


class Notification(Obj):
    props(locals(), id=(int, 0), tracked=(bool, False), appName=(str, ""), appIcon=(str, ""), summary=(str, ""), body=(str, ""),
          image=(str, ""), urgency=(int, 1), expireTimeout=(float, -1.0), hints=("QVariantMap", {}), actions=("QVariantList", []),
          transient=(bool, False), resident=(bool, False), desktopEntry=(str, ""), hasActionIcons=(bool, False), lastGeneration=(bool, False))
    closed = Signal(int)

    def _cierra(self):
        Avisos.YO.modelo_.poner([n for n in Avisos.YO.modelo_._v if n is not self])
        self.closed.emit(2)

    @Slot()
    def dismiss(self): self._cierra()

    @Slot()
    def expire(self): self._cierra()


class Avisos(QObject):
    YO = None
    nuevo = Signal(QObject)

    def __init__(self, parent=None):
        super().__init__(parent)
        Avisos.YO = self
        self.modelo_, self.n = ObjectModel(self), 0
    modelo = Property(QObject, lambda s: s.modelo_, constant=True)

    @Slot(str, str, str, str, str, int)
    def avisar(self, app, icono, titulo, cuerpo, urgencia, ms):
        self.n += 1
        x = Notification(self)
        x.pon(id=self.n, appName=app, appIcon=icono, summary=titulo, body=cuerpo, urgency={"low": 0, "critical": 2}.get(urgencia, 1),
              expireTimeout=float(ms))
        self.modelo_.poner(self.modelo_._v + [x])
        self.nuevo.emit(x)


class SystemTray(QObject):
    """Windows no da acceso a los iconos de otros programas en su bandeja."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.m = ObjectModel(self)
    items = Property(QObject, lambda s: s.m, constant=True)


# ---------- Quickshell ----------
class QuickshellGlobal(QObject):
    screensChanged = Signal()
    clipboardTextChanged = Signal()
    reloadCompleted = Signal()
    reloadFailed = Signal(str)
    lastWindowClosed = Signal()

    def __init__(self, raiz, parent=None):
        super().__init__(parent)
        self.raiz = str(raiz).replace("\\", "/")
        self._s = []
        app = QGuiApplication.instance()
        app.screenAdded.connect(self._pantallas)
        app.screenRemoved.connect(self._pantallas)
        QGuiApplication.clipboard().dataChanged.connect(self.clipboardTextChanged)
        self._pantallas()

    def _pantallas(self, *_):
        viejas = {s.q: s for s in self._s}
        p = QGuiApplication.primaryScreen()
        self._s = [viejas.get(q) or ShellScreen(q, self) for q in sorted(QGuiApplication.screens(), key=lambda q: q is not p)]
        self.screensChanged.emit()
    screens = Property("QVariantList", lambda s: s._s, notify=screensChanged)
    shellDir = Property(str, lambda s: s.raiz, constant=True)
    shellRoot = Property(str, lambda s: s.raiz, constant=True)
    configDir = Property(str, lambda s: s.raiz, constant=True)
    workingDirectory = Property(str, lambda s: s.raiz, constant=True)
    processId = Property(int, lambda s: os.getpid(), constant=True)
    watchFiles = Property(bool, lambda s: False, lambda s, v: None, notify=screensChanged)
    clipboardText = Property(str, lambda s: QGuiApplication.clipboard().text(), lambda s, v: QGuiApplication.clipboard().setText(v),
                             notify=clipboardTextChanged)

    @Slot(str, result="QVariant")
    def env(self, n):
        v = ordenes.ENTORNO.get(n, os.environ.get(n))
        return "/" + v if WIN and v and re.match(r"^[A-Za-z]:/", v) else v     # «file://» + ruta queda bien formado

    @Slot("QVariant")
    def execDetached(self, ctx):
        ctx = ctx.toVariant() if hasattr(ctx, "toVariant") else ctx
        env = None
        if isinstance(ctx, dict):
            env, ctx = ctx.get("environment"), ctx.get("command", [])
        ordenes.suelta([str(x) for x in ctx], env)

    @Slot(str, result=str)
    def shellPath(self, p):
        return ("/" if WIN else "") + self.raiz + ("/" + p if p else "")

    @Slot(str, result=str)
    def statePath(self, p): return self.env("XDG_STATE_HOME") + "/quickshell/" + p

    @Slot(str, result=str)
    def cachePath(self, p): return self.env("XDG_CACHE_HOME") + "/quickshell/" + p

    @Slot(str, result=str)
    @Slot(str, bool, result=str)
    @Slot(str, str, result=str)
    def iconPath(self, n, extra=None):
        from urllib.parse import quote
        if extra is True and not Iconos.existe(n):
            return ""
        if not n:
            return ""
        if re.match(r"^(/|[A-Za-z]:|file:)", n):
            return QUrl.fromLocalFile(ordenes.ruta(n)).toString()
        return "image://icono/" + quote(n, safe="")

    @Slot(str, result=bool)
    def hasThemeIcon(self, n): return Iconos.existe(n)

    @Slot(bool)
    def reload(self, *_):
        self.reloadCompleted.emit()

    @Slot()
    def inhibitReloadPopup(self): pass


# ---------- puente para ordenes.py (se llama desde otros hilos) ----------
class Puente(QObject):
    avisar = Signal(str, str, str, str, str, int)
    abrir_qml = Signal(str)
    luz = Signal(str, float)
    audio = Signal(str, str)
    gotero = Signal()
    medio = Signal(str, str)
    _principal = Signal(object)

    def __init__(self, escritorio, pw, parent=None):
        super().__init__(parent)
        self.e, self.pw, self.motor = escritorio, pw, None
        self.temp = 6500
        self._principal.connect(lambda f: f(), Qt.ConnectionType.QueuedConnection)
        self.luz.connect(self._luz)
        self.audio.connect(self._audio)
        self.medio.connect(self._medio)
        self.clip = None

    def _medio(self, quien, que):
        f = {"play-pause": "alternar", "play": "play", "pause": "pausa", "stop": "alto", "next": "sig", "previous": "ant"}.get(que)
        for p in Medios.YO.lista._v:
            if f and quien in p.dbusName.lower():
                p.hacer(f)
                if not quien:
                    break

    def en_principal(self, f):
        """Corre f en el hilo de la interfaz y espera su resultado."""
        if QThread.currentThread() is self.thread():
            return f()
        listo, r = threading.Event(), []

        def g():
            try:
                r.append(f())
            finally:
                listo.set()
        self._principal.emit(g)
        listo.wait(5)
        return r[0] if r else None

    def hypr(self, que):
        return self.en_principal(lambda: self.e.datos(que))

    def ipc(self, destino, funcion, args):
        return self.en_principal(lambda: IpcHandler.llamar(self.motor, destino, funcion, args))

    def temperatura(self):
        return self.temp

    def _luz(self, que, v):
        if que == "temperature":
            self.temp = int(v)
        else:
            self.gamma = v
        if WIN:
            win.rampa(self.temp, getattr(self, "gamma", 100) / 100)

    def _audio(self, que, _):
        n = self.pw.defaultAudioSource if que == "mic" else self.pw.defaultAudioSink
        if n:
            n.audio.muted = not n.audio.muted

    def brillo(self):
        if not WIN:
            return None
        try:
            import screen_brightness_control as b
            return b.get_brightness()[0]
        except Exception:                                  # noqa: BLE001  pantalla sin control de brillo
            return None

    def brillo_pon(self, v):
        try:
            import screen_brightness_control as b
            b.set_brightness(int(v))
        except Exception as e:                             # noqa: BLE001
            print("[brillo]", type(e).__name__, e, file=sys.stderr)

    def mhz(self):
        import psutil
        f = psutil.cpu_freq()
        return int(f.max or f.current) if f else 0

    def ventanas(self, guion, args):
        from . import teclas
        return teclas.orden(self, guion, args)

    def captura(self, pantalla, archivo):
        def f():
            s = next((s for s in QGuiApplication.screens() if pantalla and pantalla in s.name()), QGuiApplication.primaryScreen())
            img = s.grabWindow(0)
            if archivo:
                Path(archivo).parent.mkdir(parents=True, exist_ok=True)
                return 0 if img.save(archivo) else 1
            QGuiApplication.clipboard().setPixmap(img)
            return 0
        return self.en_principal(f)

    # Portapapeles (cliphist)
    def portapapeles(self, a, _):
        return self.en_principal(lambda: self.clip.orden(a)) if self.clip else None

    def clip_guion(self, m, sale):
        g = m.groupdict()
        n = re.match(r"\s*(\d+)", g["e"])
        if not n or not self.clip:
            return 1
        if g["q"] == "delete":
            return self.en_principal(lambda: self.clip.borra(int(n[1])))
        dest = re.search(r"> '([^']+)'", g["r"] or "")
        if dest:
            return self.en_principal(lambda: self.clip.a_archivo(int(n[1]), ordenes.ruta(dest[1])))
        return self.en_principal(lambda: self.clip.copia(int(n[1])))

    def clip_numero(self, m):
        return self.en_principal(lambda: self.clip.copia(int(m["n"]))) if self.clip else 1


class Portapapeles(QObject):
    """Historial del portapapeles, como cliphist (texto e imágenes). No guarda lo que un gestor de contraseñas marca como privado."""
    MAX = 150

    def __init__(self, carpeta, parent=None):
        super().__init__(parent)
        self.d = Path(carpeta)
        self.d.mkdir(parents=True, exist_ok=True)
        self.f = self.d / "lista.json"
        try:
            self.l = json.loads(self.f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.l = []
        self.c = QGuiApplication.clipboard()
        self.c.dataChanged.connect(self.nuevo)

    def nuevo(self):
        m = self.c.mimeData()
        if m is None or any("ExcludeClipboardContentFromMonitorProcessing" in f or "CanIncludeInClipboardHistory" in f for f in m.formats()):
            return
        n = max((x["n"] for x in self.l), default=0) + 1
        if m.hasText() and m.text().strip():
            t = m.text()[:100000]
            self.l = [x for x in self.l if x.get("t") != t]
            self.l.insert(0, {"n": n, "t": t})
        elif m.hasImage():
            img = self.c.image()
            if img.isNull():
                return
            img.save(str(self.d / f"{n}.png"))
            self.l.insert(0, {"n": n, "img": f"[[ binary data {img.sizeInBytes() // 1024} KiB png {img.width()}x{img.height()} ]]"})
        else:
            return
        for x in self.l[self.MAX:]:
            (self.d / f"{x['n']}.png").unlink(missing_ok=True)
        self.l = self.l[:self.MAX]
        self.guarda()

    def guarda(self):
        self.f.write_text(json.dumps(self.l, ensure_ascii=False), encoding="utf-8")

    def orden(self, a):
        if a[:1] == ["list"]:
            return "".join(f"{x['n']}\t{x.get('img') or ' '.join(x['t'].split())[:100]}\n" for x in self.l)
        if a[:1] == ["wipe"]:
            for x in self.l:
                (self.d / f"{x['n']}.png").unlink(missing_ok=True)
            self.l = []
            self.guarda()
            return ""
        return None

    def _de(self, n):
        return next((x for x in self.l if x["n"] == n), None)

    def borra(self, n):
        self.l = [x for x in self.l if x["n"] != n]
        (self.d / f"{n}.png").unlink(missing_ok=True)
        self.guarda()
        return 0

    def copia(self, n):
        x = self._de(n)
        if not x:
            return 1
        if "t" in x:
            self.c.setText(x["t"])
        else:
            self.c.setImage(QImage(str(self.d / f"{n}.png")))
        return 0

    def a_archivo(self, n, destino):
        x = self._de(n)
        if not x:
            return 1
        Path(destino).parent.mkdir(parents=True, exist_ok=True)
        Path(destino).write_bytes((self.d / f"{n}.png").read_bytes() if "img" in x else x["t"].encode())
        return 0
