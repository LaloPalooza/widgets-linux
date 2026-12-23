#!/usr/bin/env python3
"""Spotify para el desplegable de la barra: fila de reproducción, playlists y búsqueda (API web de Spotify).

La fila, las playlists y la búsqueda no existen en MPRIS: hacen falta la API web y un permiso (OAuth con PKCE, sin
contraseña ni secreto). Lalo crea una app en developer.spotify.com (redirect http://127.0.0.1:8767/callback), pega su
Client ID en Ajustes → Spotify y autoriza una vez en el navegador (`spotify.py entrar`). El token se guarda en
~/.local/share/lalo-widgets/spotify/token.json (solo lectura para Lalo).

Uso (cada orden imprime un JSON): entrar | estado | fila | playlists | playlist ID | buscar TEXTO |
  reproducir URI [CONTEXTO] | encolar URI | saltar N | agregar PLAYLIST URI | quitar PLAYLIST URI | crear NOMBRE |
  gusta URI | megusta URI 1|0 | aleatorio apagado|normal | dispositivos
Sin Premium, Spotify no deja controlar la reproducción por la API: «reproducir» usa entonces la app abierta (MPRIS,
OpenUri) y «encolar» no está disponible.
"""
import base64
import hashlib
import inspect
import http.server
import json
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lalo-widgets"
DATOS = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "lalo-widgets/spotify"
AJUSTES = CONFIG / "spotify.json"
TOKEN = DATOS / "token.json"
API = os.environ.get("LALO_SPOTIFY_API", "https://api.spotify.com/v1")           # se cambia solo para pruebas
CUENTAS = os.environ.get("LALO_SPOTIFY_CUENTAS", "https://accounts.spotify.com")
PUERTO = 8767
REDIRECCION = f"http://127.0.0.1:{PUERTO}/callback"
PERMISOS = ("user-read-playback-state user-modify-playback-state user-read-currently-playing "
            "playlist-read-private playlist-read-collaborative playlist-modify-private playlist-modify-public "
            "user-library-read user-library-modify")


class Error(Exception):
    pass


def salir(datos):
    print(json.dumps(datos, ensure_ascii=False))
    sys.exit(0)


def ajustes():
    try:
        return json.loads(AJUSTES.read_text())
    except (OSError, ValueError):
        return {}


def guardar_token(t):
    DATOS.mkdir(parents=True, exist_ok=True)
    tmp = TOKEN.with_suffix(".tmp")
    tmp.touch(mode=0o600)
    tmp.chmod(0o600)
    tmp.write_text(json.dumps(t))
    tmp.replace(TOKEN)


def pedir_cuentas(datos):
    cuerpo = urllib.parse.urlencode(datos).encode()
    req = urllib.request.Request(CUENTAS + "/api/token", data=cuerpo,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise Error(f"Spotify rechazó el permiso ({e.code}): vuelve a conectar en Ajustes → Spotify") from None
    except urllib.error.URLError as e:
        raise Error(f"Sin conexión con Spotify: {e.reason}") from None


def token():
    cid = ajustes().get("client_id", "").strip()
    try:
        t = json.loads(TOKEN.read_text())
    except (OSError, ValueError):
        raise Error("sin_sesion") from None
    if t.get("expira", 0) - 60 > time.time():
        return t["access_token"]
    n = pedir_cuentas({"grant_type": "refresh_token", "refresh_token": t["refresh_token"], "client_id": cid})
    t["access_token"] = n["access_token"]
    t["refresh_token"] = n.get("refresh_token", t["refresh_token"])
    t["expira"] = time.time() + n.get("expires_in", 3600)
    guardar_token(t)
    return t["access_token"]


def api(metodo, ruta, cuerpo=None, consulta=None, vacio_ok=True):
    url = API + ruta + ("?" + urllib.parse.urlencode(consulta) if consulta else "")
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else (b"" if metodo in ("PUT", "POST") else None)
    req = urllib.request.Request(url, data=datos, method=metodo,
                                 headers={"Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            texto = r.read()
            return json.loads(texto) if texto.strip() else {}
    except urllib.error.HTTPError as e:
        try:
            m = json.loads(e.read()).get("error", {})
            razon, mensaje = m.get("reason", ""), m.get("message", "")
        except (ValueError, AttributeError):
            razon, mensaje = "", ""
        if e.code == 404 and ("NO_ACTIVE_DEVICE" in razon or "device" in mensaje.lower()):
            raise Error("sin_dispositivo") from None
        if e.code == 403 and ("PREMIUM" in razon or "premium" in mensaje.lower()):
            raise Error("premium") from None
        if e.code == 404:
            raise Error("no_existe") from None
        if e.code == 429:
            raise Error("Spotify pide esperar un momento (demasiadas peticiones)") from None
        raise Error(f"Spotify: {e.code} {mensaje}".strip()) from None
    except urllib.error.URLError as e:
        raise Error(f"Sin conexión con Spotify: {e.reason}") from None


# ---------------------------------------------------------------- formato compacto para el QML

def imagen(lista, chica=True):
    lista = [i for i in (lista or []) if i and i.get("url")]
    if not lista:
        return ""
    lista.sort(key=lambda i: i.get("width") or 0)
    return next((i["url"] for i in lista if (i.get("width") or 0) >= 60), lista[-1]["url"]) if chica else lista[-1]["url"]


def cancion(t):
    if not t:
        return None
    t = t.get("track") or t.get("item") or t       # elementos de playlist: {"track": …} o {"item": …}
    if not t or not t.get("uri"):
        return None
    album = t.get("album") or t.get("show") or {}
    return {"uri": t["uri"], "titulo": t.get("name", ""),
            "artista": ", ".join(a["name"] for a in t.get("artists", [])) or album.get("publisher", ""),
            "album": album.get("name", ""), "imagen": imagen(album.get("images") or t.get("images")),
            "ms": t.get("duration_ms", 0), "local": bool(t.get("is_local"))}


def lista_pl(p):
    return {"id": p["id"], "uri": p["uri"], "nombre": p.get("name", ""), "imagen": imagen(p.get("images")),
            "total": (p.get("items") or p.get("tracks") or {}).get("total", 0),
            "duenio": (p.get("owner") or {}).get("id", ""), "editable": False}


# ---------------------------------------------------------------- órdenes

def yo():
    cache = DATOS / "yo.json"
    try:
        return json.loads(cache.read_text())
    except (OSError, ValueError):
        d = api("GET", "/me")
        info = {"id": d.get("id", ""), "nombre": d.get("display_name") or d.get("id", ""),
                "premium": d.get("product") == "premium"}
        cache.write_text(json.dumps(info))
        return info


def estado():
    try:
        u = yo()
    except Error as e:
        return {"sesion": False, "client_id": bool(ajustes().get("client_id")), "error": str(e)}
    try:
        p = api("GET", "/me/player")
    except Error:
        p = {}
    actual = cancion(p.get("item"))
    try:
        le_gusta = bool(actual) and gustan([actual["uri"]])[0]
    except Error:
        le_gusta = False
    return {"sesion": True, "usuario": u, "sonando": bool(p.get("is_playing")),
            "dispositivo": (p.get("device") or {}).get("name", ""),
            "contexto": (p.get("context") or {}).get("uri", ""), "actual": actual, "gusta": le_gusta,
            # aleatorio: apagado | normal | inteligente (el inteligente solo se lee: la API no deja encenderlo)
            "aleatorio": "inteligente" if p.get("smart_shuffle") else ("normal" if p.get("shuffle_state") else "apagado")}


def fila():
    d = api("GET", "/me/player/queue")
    vistos, cola = set(), []
    for t in d.get("queue", []):
        c = cancion(t)
        # Spotify repite la fila automática hasta completar 20: se muestra cada canción una vez
        if c and c["uri"] not in vistos:
            vistos.add(c["uri"])
            cola.append(c)
    return {"actual": cancion(d.get("currently_playing")), "fila": cola}


GUSTA = "gusta"          # «Tus me gusta» (canciones guardadas) se muestra como una playlist más, de solo lectura


def playlists():
    u = yo()
    r, url = [], "/me/playlists"
    try:
        total = api("GET", "/me/tracks", consulta={"limit": 1}).get("total", 0)
        r.append({"id": GUSTA, "uri": GUSTA, "nombre": "Tus me gusta", "imagen": "", "total": total,
                  "duenio": u["id"], "editable": False})
    except Error:
        pass
    consulta = {"limit": 50}
    for _ in range(4):                      # hasta 200 playlists
        d = api("GET", url, consulta=consulta)
        for p in d.get("items", []):
            if p:
                x = lista_pl(p)
                x["editable"] = x["duenio"] == u["id"] or bool(p.get("collaborative"))
                r.append(x)
        if not d.get("next"):
            break
        consulta = dict(consulta, offset=consulta.get("offset", 0) + 50)
    return {"playlists": r}


def _items_ruta(pid):
    """Spotify renombró /tracks a /items (2026); se prueba el nuevo y, si no existe, el anterior."""
    return f"/playlists/{pid}/items", f"/playlists/{pid}/tracks"


def tus_me_gusta(limite=100):
    canciones, consulta = [], {"limit": 50}
    while len(canciones) < limite:
        d = api("GET", "/me/tracks", consulta=consulta)
        canciones += [c for c in (cancion(t) for t in d.get("items", [])) if c]
        if not d.get("next"):
            break
        consulta = dict(consulta, offset=consulta.get("offset", 0) + 50)
    return canciones, d.get("total", len(canciones))


def playlist(pid):
    if pid == GUSTA:
        canciones, total = tus_me_gusta()
        return {"id": pid, "canciones": canciones, "total": total}
    nuevo, viejo = _items_ruta(pid)
    consulta = {"limit": 100}
    try:
        d = api("GET", nuevo, consulta=consulta)
    except Error as e:
        if str(e) != "no_existe":
            raise
        d = api("GET", viejo, consulta=consulta)
    canciones = [c for c in (cancion(t) for t in d.get("items", [])) if c]
    return {"id": pid, "canciones": canciones, "total": d.get("total", len(canciones))}


def buscar(texto):
    if not texto.strip():
        return {"canciones": [], "playlists": []}
    d = api("GET", "/search", consulta={"q": texto, "type": "track,playlist", "limit": 10, "market": "from_token"})
    return {"canciones": [c for c in (cancion(t) for t in (d.get("tracks") or {}).get("items", [])) if c],
            "playlists": [lista_pl(p) for p in (d.get("playlists") or {}).get("items", []) if p]}


def spotify_abierto():
    return subprocess.run(["playerctl", "-p", "spotify", "status"], capture_output=True).returncode == 0


def _hypr(*args):
    try:
        return subprocess.run(["hyprctl", *args], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def ventanas_spotify():
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or not shutil.which("hyprctl"):
        return []
    try:
        return [c for c in json.loads(_hypr("clients", "-j") or "[]")
                if "spotify" in ((c.get("class") or "") + (c.get("initialClass") or "")).lower()]
    except ValueError:
        return []


def visibles_spotify():
    return [c["address"] for c in ventanas_spotify() if not c["workspace"]["name"].startswith("special:")]


def en_segundo_plano(antes):
    """Lo que se haga desde el desplegable no debe mostrar la app: si su ventana aparece (al abrirla, o porque
    OpenUri la trae al frente) y antes no estaba a la vista, pasa al espacio «minimizadas» (Super+Alt+N la muestra).
    Corre aparte para no retrasar la respuesta."""
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "_ocultar", ",".join(antes)],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)


def ocultar(antes="", espera="15"):
    previas = set(filter(None, antes.split(",")))
    fin = time.time() + float(espera)
    while time.time() < fin:
        for c in ventanas_spotify():
            if c["address"] in previas or c["workspace"]["name"].startswith("special:"):
                continue
            try:
                activa = json.loads(_hypr("activewindow", "-j") or "{}").get("address", "")
            except ValueError:
                activa = ""
            _hypr("dispatch", f'hl.dsp.focus({{ window = "address:{c["address"]}" }})')
            _hypr("dispatch", 'hl.dsp.window.move({ workspace = "special:minimizadas", follow = false })')
            if activa and activa != c["address"]:
                _hypr("dispatch", f'hl.dsp.focus({{ window = "address:{activa}" }})')
            time.sleep(1.5)                 # Spotify a veces vuelve a mostrarse al terminar de cargar
            previas.discard(c["address"])
        time.sleep(0.3)
    return {"ok": True}


def abrir_spotify():
    en_segundo_plano(visibles_spotify())
    for app in ("spotify", "spotify-launcher", "flatpak"):
        if shutil.which(app):
            cmd = ["flatpak", "run", "com.spotify.Client"] if app == "flatpak" else [app]
            subprocess.Popen(cmd + ["--minimized"] if app != "flatpak" else cmd, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return True
    return False


def activar_dispositivo():
    """Sin reproductor activo: usa la app de esta laptop (la abre en segundo plano si hace falta)."""
    if not spotify_abierto():
        abrir_spotify()
    for _ in range(20):
        ds = api("GET", "/me/player/devices").get("devices", [])
        propio = next((d for d in ds if d.get("type") == "Computer" and not d.get("is_restricted")), None)
        if propio:
            api("PUT", "/me/player", {"device_ids": [propio["id"]], "play": False})
            time.sleep(0.6)
            return True
        time.sleep(1)
    return False


def con_dispositivo(fn):
    try:
        return fn()
    except Error as e:
        if str(e) != "sin_dispositivo" or not activar_dispositivo():
            raise
        return fn()


def mpris_abrir(uri):
    """Sin Premium: la app de escritorio reproduce lo que le abran (canción, playlist o álbum)."""
    if not spotify_abierto():
        abrir_spotify()
        time.sleep(4)
    else:
        en_segundo_plano(visibles_spotify())
    r = subprocess.run(["playerctl", "-p", "spotify", "open", uri], capture_output=True)
    if r.returncode != 0:
        raise Error("No pude abrir la canción en Spotify (¿está abierto?)")
    return {"ok": True, "via": "app"}


def reproducir(uri, contexto=""):
    if uri == GUSTA:                        # «Reproducir» la lista entera
        uri, contexto = "", GUSTA
    if contexto == GUSTA:                   # sin URI de contexto propia: se manda la lista y se empieza en la elegida
        uris = [c["uri"] for c in tus_me_gusta()[0] if not c["local"]]
        if not uris:
            raise Error("vacia")
        if not yo()["premium"]:
            return mpris_abrir(uri or uris[0])
        cuerpo = {"uris": uris, "offset": {"uri": uri}} if uri in uris else {"uris": uris}
        con_dispositivo(lambda: api("PUT", "/me/player/play", cuerpo))
        return {"ok": True}
    if not yo()["premium"]:
        return mpris_abrir(contexto or uri)
    if uri.startswith("spotify:track:") and contexto and not contexto.startswith("spotify:track:"):
        cuerpo = {"context_uri": contexto, "offset": {"uri": uri}}
    elif uri.startswith("spotify:track:") or uri.startswith("spotify:episode:"):
        cuerpo = {"uris": [uri]}
    else:
        cuerpo = {"context_uri": uri}
    con_dispositivo(lambda: api("PUT", "/me/player/play", cuerpo))
    return {"ok": True}


def encolar(uri):
    if not yo()["premium"]:
        raise Error("premium")
    con_dispositivo(lambda: api("POST", "/me/player/queue", consulta={"uri": uri}))
    return {"ok": True}


def saltar(n):
    """Ir a una canción de la fila: Spotify no deja saltar directo, se avanza n veces."""
    if not yo()["premium"]:
        for _ in range(n):
            subprocess.run(["playerctl", "-p", "spotify", "next"], capture_output=True)
            time.sleep(0.25)
        return {"ok": True}
    for _ in range(n):
        api("POST", "/me/player/next")
        time.sleep(0.25)
    return {"ok": True}


def agregar(pid, uri):
    nuevo, viejo = _items_ruta(pid)
    try:
        api("POST", nuevo, {"uris": [uri]})
    except Error as e:
        if str(e) != "no_existe":
            raise
        api("POST", viejo, {"uris": [uri]})
    return {"ok": True}


def quitar(pid, uri):
    nuevo, viejo = _items_ruta(pid)
    try:
        api("DELETE", nuevo, {"items": [{"uri": uri}]})
    except Error as e:
        if str(e) != "no_existe":
            raise
        api("DELETE", viejo, {"tracks": [{"uri": uri}]})
    return {"ok": True}


# «Me gusta»: desde 2026 la biblioteca usa /me/library con URIs; si no existe, las rutas anteriores con ids
def _ids(uris):
    return ",".join(u.rsplit(":", 1)[-1] for u in uris)


def gustan(uris):
    try:
        r = api("GET", "/me/library/contains", consulta={"uris": ",".join(uris)})
    except Error as e:
        if str(e) != "no_existe":
            raise
        r = api("GET", "/me/tracks/contains", consulta={"ids": _ids(uris)})
    return [bool(x) for x in r] if isinstance(r, list) else [False] * len(uris)


def gusta(uri):
    return {"uri": uri, "gusta": gustan([uri])[0]}


def megusta(uri, si="1"):
    metodo = "PUT" if si in ("1", "si", "true") else "DELETE"
    try:
        api(metodo, "/me/library", consulta={"uris": uri})
    except Error as e:
        if str(e) != "no_existe":
            raise
        api(metodo, "/me/tracks", consulta={"ids": _ids([uri])})
    return {"ok": True, "uri": uri, "gusta": metodo == "PUT"}


def aleatorio(modo):
    """apagado | normal. El aleatorio inteligente no se puede encender por la API (Spotify no lo ofrece)."""
    if modo not in ("apagado", "normal"):
        raise Error("inteligente")
    encender = modo == "normal"
    try:
        con_dispositivo(lambda: api("PUT", "/me/player/shuffle", consulta={"state": "true" if encender else "false"}))
    except Error as e:
        if str(e) != "premium":
            raise
        subprocess.run(["playerctl", "-p", "spotify", "shuffle", "On" if encender else "Off"], capture_output=True)
    return {"ok": True, "aleatorio": modo}


def crear(nombre):
    cuerpo = {"name": nombre, "public": False, "description": ""}
    try:
        p = api("POST", "/me/playlists", cuerpo)
    except Error as e:
        if str(e) != "no_existe":
            raise
        p = api("POST", f"/users/{yo()['id']}/playlists", cuerpo)
    return {"ok": True, "playlist": lista_pl(p)}


# ---------------------------------------------------------------- inicio de sesión (PKCE)

def abrir_navegador(url):
    """Abre el navegador sin esperarlo. (Con subprocess.run y la salida capturada, si el navegador no estaba abierto
    hereda la tubería y run() espera a que se cierre: el servidor de retorno nunca atendía y la página se quedaba
    cargando.)"""
    for cmd in (["xdg-open", url], ["gio", "open", url]):
        if shutil.which(cmd[0]):
            subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             start_new_session=True)
            return
    webbrowser.open(url)


def entrar():
    cid = ajustes().get("client_id", "").strip()
    if not cid:
        raise Error("Primero pega tu Client ID en Ajustes → Spotify")
    verificador = secrets.token_urlsafe(64)[:96]
    reto = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()
    estado_ = secrets.token_urlsafe(16)
    url = CUENTAS + "/authorize?" + urllib.parse.urlencode({
        "client_id": cid, "response_type": "code", "redirect_uri": REDIRECCION, "scope": PERMISOS,
        "code_challenge_method": "S256", "code_challenge": reto, "state": estado_})
    resultado = {}

    class Manejador(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
            if urllib.parse.urlsplit(self.path).path == "/cancelar":     # otro «Conectar» reemplaza a este
                resultado.update(error="se volvió a pulsar «Conectar»")
                self.send_response(200)
                self.end_headers()
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return
            if urllib.parse.urlsplit(self.path).path != "/callback":
                self.send_response(404)
                self.end_headers()
                return
            ok = q.get("state", [""])[0] == estado_ and "code" in q
            resultado.update(codigo=q.get("code", [""])[0] if ok else "", error=q.get("error", [""])[0])
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(("<meta charset=utf-8><body style='font:18px system-ui;text-align:center;margin-top:20vh'>"
                              + ("Listo: ya puedes cerrar esta pestaña." if ok else "No se autorizó. Intenta de nuevo.")
                              + "</body>").encode())
            threading.Thread(target=self.server.shutdown, daemon=True).start()

    srv = None
    for intento in range(2):
        try:
            srv = http.server.HTTPServer(("127.0.0.1", PUERTO), Manejador)
            break
        except OSError:
            # Una autorización anterior sigue esperando: se cancela y se toma su lugar
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{PUERTO}/cancelar", timeout=3).read()
            except OSError:
                pass
            time.sleep(1)
    if srv is None:
        raise Error(f"El puerto {PUERTO} está ocupado por otro programa: ciérralo y vuelve a pulsar «Conectar»")
    temporizador = threading.Timer(300, srv.shutdown)    # 5 min para autorizar
    temporizador.daemon = True
    temporizador.start()
    abrir_navegador(url)
    srv.serve_forever()
    temporizador.cancel()
    srv.server_close()
    if not resultado.get("codigo"):
        raise Error("No se autorizó" + (f": {resultado['error']}" if resultado.get("error") else " (tiempo agotado)"))
    t = pedir_cuentas({"grant_type": "authorization_code", "code": resultado["codigo"], "redirect_uri": REDIRECCION,
                       "client_id": cid, "code_verifier": verificador})
    guardar_token({"access_token": t["access_token"], "refresh_token": t["refresh_token"],
                   "expira": time.time() + t.get("expires_in", 3600)})
    (DATOS / "yo.json").unlink(missing_ok=True)
    return estado()


def salir_sesion():
    TOKEN.unlink(missing_ok=True)
    (DATOS / "yo.json").unlink(missing_ok=True)
    return {"ok": True}


ORDENES = {"entrar": entrar, "salir": salir_sesion, "estado": estado, "fila": fila, "playlists": playlists,
           "playlist": playlist, "buscar": buscar, "reproducir": reproducir, "encolar": encolar,
           "saltar": lambda n: saltar(max(0, min(30, int(n)))), "agregar": agregar, "quitar": quitar,
           "crear": crear, "gusta": gusta, "megusta": megusta, "aleatorio": aleatorio, "dispositivos": lambda: api("GET", "/me/player/devices"),
           "_ocultar": ocultar}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ORDENES:
        print(__doc__)
        sys.exit(2)
    funcion, argumentos = ORDENES[sys.argv[1]], sys.argv[2:]
    try:                                    # faltan datos: se comprueba antes, para no tapar errores de adentro
        inspect.signature(funcion).bind(*argumentos)
    except TypeError:
        salir({"error": "Faltan datos para «" + sys.argv[1] + "»", "orden": sys.argv[1]})
    try:
        salir(dict(funcion(*argumentos), orden=sys.argv[1]))
    except Error as e:
        texto = {"sin_sesion": "Conecta tu cuenta en Ajustes → Spotify",
                 "sin_dispositivo": "Abre Spotify (no encontré dónde reproducir)",
                 "premium": "Eso requiere Spotify Premium",
                 "no_existe": "Spotify no lo encontró", "vacia": "No hay canciones",
                 "inteligente": "El aleatorio inteligente solo se enciende en la app de Spotify"}.get(str(e), str(e))
        salir({"error": texto, "codigo": str(e), "orden": sys.argv[1]})
    except Exception as e:                  # noqa: BLE001  nunca salir sin JSON («Respuesta ilegible»)
        salir({"error": f"Error en spotify.py ({sys.argv[1]}): {type(e).__name__}: {e}"[:300], "orden": sys.argv[1]})
