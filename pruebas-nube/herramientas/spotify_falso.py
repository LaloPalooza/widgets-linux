#!/usr/bin/env python3
"""Spotify falso para probar el desplegable de Spotify en el contenedor (no es parte de la colección).

- API web mínima en http://127.0.0.1:8799/v1 (lo que usa spotify.py: /me, reproductor, fila, playlists, búsqueda).
  spotify.py la usa con LALO_SPOTIFY_API=http://127.0.0.1:8799/v1 y un token de prueba (ver «token» abajo).
- Reproductor MPRIS org.mpris.MediaPlayer2.spotify (como la app de escritorio), sincronizado con la API.
Datos inventados. Uso: python3 spotify_falso.py [token RUTA_TOKEN]
"""
import json
import random
import struct
import sys
import threading
import time
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

COLORES = [(214, 144, 179), (136, 75, 107), (120, 160, 210), (240, 190, 120), (150, 200, 160), (200, 120, 120),
           (180, 160, 230), (90, 90, 120), (230, 220, 180), (110, 180, 190)]


def png(rgb, lado=64):
    fila = b"\x00" + bytes(rgb) * lado
    datos = zlib.compress(fila * lado)
    trozo = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))  # noqa: E731
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", lado, lado, 8, 2, 0, 0, 0)) + \
        trozo(b"IDAT", datos) + trozo(b"IEND", b"")


def cancion(i, titulo, artista, album, ms):
    return {"uri": f"spotify:track:t{i:03d}", "name": titulo, "duration_ms": ms, "is_local": False,
            "artists": [{"name": a} for a in artista.split(", ")],
            "album": {"name": album, "images": [{"url": f"http://127.0.0.1:8799/img/{i % 10}.png", "width": 64}]}}


CANCIONES = [cancion(i, *c) for i, c in enumerate([
    ("Ojitos Lindos", "Bad Bunny, Bomba Estéreo", "Un Verano Sin Ti", 258000),
    ("Kerosene!", "Crystal Castles", "Heaven To A Tortured Mind", 211000),
    ("Little Bit", "Lykke Li", "Essentials", 263000),
    ("The Dark Has Fallen", "Daylight Storms", "Daylight Storms", 199000),
    ("chaandni", "chaandni", "chaandni", 174000),
    ("Amor de Mis Amores", "Bomba Estéreo", "Deja", 201000),
    ("Tití Me Preguntó", "Bad Bunny", "Un Verano Sin Ti", 243000),
    ("La Bachata", "Manuel Turizo", "La Bachata", 162000),
    ("Columbia", "Quevedo", "Columbia", 186000),
    ("Flowers", "Miley Cyrus", "Endless Summer Vacation", 200000),
    ("Monotonía", "Shakira, Ozuna", "Monotonía", 158000),
    ("Despechá", "ROSALÍA", "MOTOMAMI +", 157000),
    ("Me Porto Bonito", "Bad Bunny, Chencho Corleone", "Un Verano Sin Ti", 178000),
    ("Bzrp Music Sessions, Vol. 53", "Bizarrap, Shakira", "Bzrp", 218000),
])]
POR_URI = {c["uri"]: c for c in CANCIONES}


def playlist(pid, nombre, propia, uris):
    return {"id": pid, "uri": f"spotify:playlist:{pid}", "name": nombre, "owner": {"id": "lalo" if propia else "spotify"},
            "collaborative": False, "images": [{"url": f"http://127.0.0.1:8799/img/{len(nombre) % 10}.png", "width": 64}],
            "lista": list(uris)}


PLAYLISTS = [playlist("p1", "Para el camino 🚗", True, [CANCIONES[i]["uri"] for i in (0, 5, 6, 7, 12)]),
             playlist("p2", "Chill de noche", True, [CANCIONES[i]["uri"] for i in (2, 3, 4, 1)]),
             playlist("p3", "Éxitos México", False, [CANCIONES[i]["uri"] for i in (8, 9, 10, 11, 13)])]
EST = {"contexto": "spotify:playlist:p1", "lista": PLAYLISTS[0]["lista"][:], "pos": 0, "extra": [], "sonando": True,
       "inicio": time.time(), "offset": 0.0}
GUSTAN = [CANCIONES[i]["uri"] for i in (9, 2, 11, 1, 4, 13)]     # «Tus me gusta», lo más nuevo primero
EST["aleatorio"] = "apagado"                                       # apagado | normal | inteligente
CANDADO = threading.Lock()
MPRIS = None


def actual():
    return POR_URI[EST["lista"][EST["pos"]]] if EST["lista"] else None


def posicion():
    return EST["offset"] + ((time.time() - EST["inicio"]) if EST["sonando"] else 0)


def siguiente():
    if EST["extra"]:
        uri = EST["extra"].pop(0)
        EST["lista"].insert(EST["pos"] + 1, uri)
    EST["pos"] = (EST["pos"] + 1) % max(1, len(EST["lista"]))
    EST["inicio"], EST["offset"] = time.time(), 0.0
    avisar()


def avisar():
    if MPRIS:
        GLib.idle_add(MPRIS.cambio)


def poner(lista, pos=0, contexto=""):
    EST.update(lista=list(lista), pos=pos, contexto=contexto, sonando=True, inicio=time.time(), offset=0.0)
    avisar()


class Api(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def responder(self, codigo, datos=None):
        cuerpo = json.dumps(datos).encode() if datos is not None else b""
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def cuerpo(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return {}

    def pl(self, ruta):
        pid = ruta.split("/")[2]
        return next((p for p in PLAYLISTS if p["id"] == pid), None)

    def vista_pl(self, p):
        return dict({k: v for k, v in p.items() if k != "lista"}, items={"total": len(p["lista"])})

    def do_GET(self):
        u = urlsplit(self.path)
        ruta, q = u.path.removeprefix("/v1"), parse_qs(u.query)
        if ruta.startswith("/img/"):
            datos = png(COLORES[int(ruta[5:-4]) % 10])
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)
            return
        with CANDADO:
            if ruta == "/me":
                return self.responder(200, {"id": "lalo", "display_name": "Lalo", "product": "premium"})
            if ruta == "/me/player":
                return self.responder(200, {"is_playing": EST["sonando"], "item": actual(),
                                            "device": {"name": "ZBook (prueba)", "type": "Computer"},
                                            "context": {"uri": EST["contexto"]}, "progress_ms": int(posicion() * 1000),
                                            "shuffle_state": EST["aleatorio"] != "apagado",
                                            "smart_shuffle": EST["aleatorio"] == "inteligente"})
            if ruta == "/me/library/contains":
                return self.responder(200, [u in GUSTAN for u in q.get("uris", [""])[0].split(",")])
            if ruta == "/me/player/queue":
                resto = EST["lista"][EST["pos"] + 1:] + EST["lista"][:EST["pos"]]
                return self.responder(200, {"currently_playing": actual(),
                                            "queue": [POR_URI[x] for x in EST["extra"] + resto][:20]})
            if ruta == "/me/player/devices":
                return self.responder(200, {"devices": [{"id": "d1", "name": "ZBook (prueba)", "type": "Computer",
                                                         "is_active": True, "is_restricted": False}]})
            if ruta == "/me/playlists":
                return self.responder(200, {"items": [self.vista_pl(p) for p in PLAYLISTS], "next": None})
            if ruta == "/me/tracks":                    # «Tus me gusta»
                lim, off = int(q.get("limit", ["20"])[0]), int(q.get("offset", ["0"])[0])
                gustan = [POR_URI[u] for u in GUSTAN]
                return self.responder(200, {"items": [{"track": c} for c in gustan[off:off + lim]], "total": len(gustan),
                                            "next": None if off + lim >= len(gustan) else "siguiente"})
            if ruta.startswith("/playlists/") and ruta.endswith("/items"):
                p = self.pl(ruta)
                if not p:
                    return self.responder(404, {"error": {"status": 404, "message": "Not found"}})
                return self.responder(200, {"items": [{"item": POR_URI[x]} for x in p["lista"]], "total": len(p["lista"])})
            if ruta == "/search":
                t = q.get("q", [""])[0].lower()
                cs = [c for c in CANCIONES if t in (c["name"] + " " + c["artists"][0]["name"]).lower()]
                ps = [self.vista_pl(p) for p in PLAYLISTS if t in p["name"].lower()]
                return self.responder(200, {"tracks": {"items": cs[:10]}, "playlists": {"items": ps}})
        self.responder(404, {"error": {"status": 404, "message": "Not found"}})

    def do_PUT(self):
        u = urlsplit(self.path)
        ruta, q, d = u.path.removeprefix("/v1"), parse_qs(u.query), self.cuerpo()
        with CANDADO:
            if ruta == "/me/library":
                for x in q.get("uris", [""])[0].split(","):
                    if x in POR_URI and x not in GUSTAN:
                        GUSTAN.insert(0, x)
                return self.responder(200)
            if ruta == "/me/player/shuffle":
                # como en Spotify: apagar el aleatorio normal no apaga el inteligente
                if EST["aleatorio"] != "inteligente":
                    EST["aleatorio"] = "normal" if q.get("state", ["false"])[0] == "true" else "apagado"
                avisar()
                return self.responder(204)
            if ruta == "/prueba/inteligente":          # solo pruebas: como encenderlo en la app
                EST["aleatorio"] = "inteligente"
                avisar()
                return self.responder(204)
            if ruta == "/me/player/play":
                if "context_uri" in d:
                    p = next((p for p in PLAYLISTS if p["uri"] == d["context_uri"]), None)
                    if not p:
                        return self.responder(404, {"error": {"status": 404, "message": "Not found"}})
                    off = d.get("offset", {}).get("uri")
                    poner(p["lista"], p["lista"].index(off) if off in p["lista"] else 0, p["uri"])
                else:
                    uris, off = d.get("uris", []), d.get("offset", {}).get("uri")
                    poner(uris, uris.index(off) if off in uris else 0, "")
                return self.responder(204)
            if ruta == "/me/player":
                return self.responder(204)
        self.responder(404, {"error": {"status": 404, "message": "Not found"}})

    def do_POST(self):
        u = urlsplit(self.path)
        ruta, q = u.path.removeprefix("/v1"), parse_qs(u.query)
        if u.path == "/api/token":          # cuentas (LALO_SPOTIFY_CUENTAS=http://127.0.0.1:8799): PKCE de prueba
            f = parse_qs(self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode())
            if f.get("code") == ["codigo-prueba"] and f.get("code_verifier") or f.get("grant_type") == ["refresh_token"]:
                return self.responder(200, {"access_token": "prueba", "refresh_token": "prueba", "expires_in": 3600})
            return self.responder(400, {"error": "invalid_grant"})
        d = self.cuerpo()
        with CANDADO:
            if ruta == "/me/player/queue":
                EST["extra"].append(q["uri"][0])
                return self.responder(204)
            if ruta == "/me/player/next":
                siguiente()
                return self.responder(204)
            if ruta.startswith("/playlists/") and ruta.endswith("/items"):
                p = self.pl(ruta)
                p["lista"] += d.get("uris", [])
                return self.responder(201, {"snapshot_id": "x"})
            if ruta == "/me/playlists":
                p = playlist(f"p{len(PLAYLISTS) + 1}", d.get("name", "Nueva"), True, [])
                PLAYLISTS.insert(0, p)
                return self.responder(201, self.vista_pl(p))
        self.responder(404, {"error": {"status": 404, "message": "Not found"}})

    def do_DELETE(self):
        u = urlsplit(self.path)
        ruta, q, d = u.path.removeprefix("/v1"), parse_qs(u.query), self.cuerpo()
        with CANDADO:
            if ruta == "/me/library":
                quitar = set(q.get("uris", [""])[0].split(","))
                GUSTAN[:] = [x for x in GUSTAN if x not in quitar]
                return self.responder(200)
            if ruta.startswith("/playlists/") and ruta.endswith("/items"):
                p = self.pl(ruta)
                quitar = {x["uri"] for x in d.get("items", [])}
                p["lista"] = [x for x in p["lista"] if x not in quitar]
                return self.responder(200, {"snapshot_id": "y"})
        self.responder(404, {"error": {"status": 404, "message": "Not found"}})


IFAZ, IREP = "org.mpris.MediaPlayer2", "org.mpris.MediaPlayer2.Player"


class Mpris(dbus.service.Object):
    def __init__(self, bus):
        self.nombre = dbus.service.BusName("org.mpris.MediaPlayer2.spotify", bus)
        super().__init__(bus, "/org/mpris/MediaPlayer2")

    def meta(self):
        c = actual()
        if not c:
            return dbus.Dictionary({}, signature="sv")
        return dbus.Dictionary({"mpris:trackid": dbus.ObjectPath("/com/spotify/track/" + c["uri"].split(":")[-1]),
                                "xesam:url": "https://open.spotify.com/track/" + c["uri"].split(":")[-1],
                                "xesam:title": c["name"], "xesam:artist": dbus.Array([a["name"] for a in c["artists"]], "s"),
                                "xesam:album": c["album"]["name"], "mpris:length": dbus.Int64(c["duration_ms"] * 1000),
                                "mpris:artUrl": c["album"]["images"][0]["url"]}, signature="sv")

    def props(self):
        return {"PlaybackStatus": "Playing" if EST["sonando"] else "Paused", "Metadata": self.meta(),
                "Position": dbus.Int64(int(posicion() * 1e6)), "CanGoNext": True, "CanGoPrevious": True,
                "CanPlay": True, "CanPause": True, "CanSeek": True, "CanControl": True, "Shuffle": EST["aleatorio"] != "apagado",
                "LoopStatus": "None", "Volume": 1.0, "Rate": 1.0, "MinimumRate": 1.0, "MaximumRate": 1.0}

    def cambio(self):
        p = self.props()
        self.PropertiesChanged(IREP, {k: p[k] for k in ("PlaybackStatus", "Metadata", "Shuffle")}, [])
        return False

    @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature="ss", out_signature="v")
    def Get(self, i, n):
        return self.GetAll(i)[n]

    @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature="s", out_signature="a{sv}")
    def GetAll(self, i):
        if i == IFAZ:
            return {"Identity": "Spotify", "DesktopEntry": "spotify", "CanQuit": True, "CanRaise": True,
                    "HasTrackList": False, "SupportedUriSchemes": dbus.Array(["spotify"], "s"),
                    "SupportedMimeTypes": dbus.Array([], "s")}
        with CANDADO:
            return self.props()

    @dbus.service.method(dbus.PROPERTIES_IFACE, in_signature="ssv")
    def Set(self, i, n, v):
        pass

    @dbus.service.signal(dbus.PROPERTIES_IFACE, signature="sa{sv}as")
    def PropertiesChanged(self, i, cambios, invalidas):
        pass

    @dbus.service.method(IREP)
    def PlayPause(self):
        with CANDADO:
            EST["offset"], EST["inicio"] = posicion(), time.time()
            EST["sonando"] = not EST["sonando"]
        self.cambio()

    @dbus.service.method(IREP)
    def Play(self):
        with CANDADO:
            EST["sonando"], EST["inicio"] = True, time.time()
        self.cambio()

    @dbus.service.method(IREP)
    def Pause(self):
        with CANDADO:
            EST["offset"], EST["sonando"] = posicion(), False
        self.cambio()

    @dbus.service.method(IREP)
    def Next(self):
        with CANDADO:
            siguiente()

    @dbus.service.method(IREP)
    def Previous(self):
        with CANDADO:
            EST["pos"] = max(0, EST["pos"] - 1)
            EST["inicio"], EST["offset"] = time.time(), 0.0
        self.cambio()

    @dbus.service.method(IREP, in_signature="s")
    def OpenUri(self, uri):
        with CANDADO:
            p = next((p for p in PLAYLISTS if p["uri"] == uri), None)
            poner(p["lista"], 0, uri) if p else poner([uri], 0, "")


def main():
    global MPRIS
    if len(sys.argv) > 2 and sys.argv[1] == "token":
        with open(sys.argv[2], "w") as f:
            json.dump({"access_token": "prueba", "refresh_token": "prueba", "expira": time.time() + 10 ** 8}, f)
    srv = ThreadingHTTPServer(("127.0.0.1", 8799), Api)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    DBusGMainLoop(set_as_default=True)
    MPRIS = Mpris(dbus.SessionBus())

    def avanzar():                                    # la canción termina y pasa la siguiente
        with CANDADO:
            c = actual()
            if c and EST["sonando"] and posicion() * 1000 >= c["duration_ms"]:
                siguiente()
        return True
    GLib.timeout_add_seconds(1, avanzar)
    random.seed(1)
    GLib.MainLoop().run()


if __name__ == "__main__":
    main()
