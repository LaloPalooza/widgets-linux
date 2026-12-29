"""Noticias, Spotify, Fotos y fondos animados en un Android de verdad:  modulos.py CAPTURAS   (la Capa de prueba ya instalada y como inicio, adb root)
Las noticias son las reales. Spotify es SIMULADO (servidor en este equipo, puerto 8125): comprueba el permiso por navegador, la fila, las playlists y la búsqueda."""
import base64
import hashlib
import http.server
import json
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

SAL = Path(sys.argv[1])
SAL.mkdir(exist_ok=True)
P = "mx.lalo.capa"
D = f"/data/data/{P}"
CID = "0123456789abcdef0123456789abcdef"
mal = 0
pedidos = []
retos = {}


def sh(x, t=60):
    return subprocess.run(["adb", "shell", x], capture_output=True, timeout=t).stdout.decode("utf-8", "replace").strip()


def di(ok, que, extra=""):
    global mal
    mal += not ok
    print("BIEN" if ok else "MAL ", que, extra, flush=True)


def foto(n):
    (SAL / f"mod-{n}.png").write_bytes(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True).stdout)


def nodos():
    sh("rm -f /sdcard/u.xml; uiautomator dump /sdcard/u.xml")
    try:
        r = ET.fromstring(sh("cat /sdcard/u.xml"))
    except ET.ParseError:
        return []
    return [(n.get("text") or n.get("content-desc") or "", [int(v) for v in re.findall(r"\d+", n.get("bounds"))]) for n in r.iter("node")]


def ve(patron, seg=15):
    fin = time.time() + seg
    while True:
        for t, b in nodos():
            if t and re.fullmatch(patron, t, re.S | re.I):
                return t, b
        if time.time() > fin:
            return None


def toca(patron, seg=15):
    r = ve(patron, seg)
    if r:
        b = r[1]
        sh(f"input tap {(b[0] + b[2]) // 2} {(b[1] + b[3]) // 2}")
        time.sleep(1.5)
    return bool(r)


def cancion(n):
    return {"uri": f"spotify:track:{n}", "name": f"Canción {n}", "artists": [{"name": "Banda"}], "duration_ms": 200000, "album": {"images": []}}


class Falso(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def responde(self, d, n=200):
        c = json.dumps(d).encode()
        self.send_response(n)
        self.send_header("Content-Length", str(len(c)))
        self.end_headers()
        self.wfile.write(c)

    def todo(self):
        u = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        cuerpo = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        pedidos.append((self.command, u.path, q, cuerpo))
        if u.path == "/authorize":
            retos["c"] = q["code_challenge"]
            self.send_response(302)
            self.send_header("Location", q["redirect_uri"] + "?" + urllib.parse.urlencode({"code": "abc", "state": q["state"]}))
            self.end_headers()
        elif u.path == "/api/token":
            f = dict(urllib.parse.parse_qsl(cuerpo))
            ok = base64.urlsafe_b64encode(hashlib.sha256(f.get("code_verifier", "").encode()).digest()).rstrip(b"=").decode() == retos.get("c") and f["client_id"] == CID
            self.responde({"access_token": "T", "refresh_token": "R", "expires_in": 3600} if ok else {"error": "invalid_grant"}, 200 if ok else 400)
        elif self.headers.get("Authorization") != "Bearer T":
            self.responde({"error": {"status": 401, "message": "sin permiso"}}, 401)
        elif u.path == "/v1/me":
            self.responde({"id": "x", "display_name": "Prueba", "product": "premium"})
        elif u.path == "/v1/me/player/queue" and self.command == "GET":
            self.responde({"currently_playing": cancion(1), "queue": [cancion(2), cancion(3), cancion(3)]})
        elif u.path == "/v1/me/playlists":
            self.responde({"items": [{"id": "p1", "uri": "spotify:playlist:p1", "name": "Rolas de prueba", "items": {"total": 2}}, None], "next": None})
        elif u.path == "/v1/playlists/p1/items":
            self.responde({"items": [{"item": cancion(7)}, {"item": cancion(8)}]})
        elif u.path == "/v1/me/tracks":
            self.responde({"items": [], "total": 5})
        elif u.path == "/v1/me/library/contains":
            self.responde([True])
        else:
            self.responde({})
    do_GET = do_POST = do_PUT = do_DELETE = todo


threading.Thread(target=http.server.ThreadingHTTPServer(("0.0.0.0", 8125), Falso).serve_forever, daemon=True).start()


def editar(ruta, f):
    """Cambia un archivo de la Capa con ella cerrada."""
    sh(f"am force-stop {P}")
    n = f(sh(f"cat {D}/{ruta}"))
    Path("/tmp/x.lalo").write_text(n, encoding="utf-8")
    subprocess.run(["adb", "push", "/tmp/x.lalo", "/data/local/tmp/x.lalo"], capture_output=True)
    sh(f"cat /data/local/tmp/x.lalo > {D}/{ruta}; am force-stop {P}; cat /data/local/tmp/x.lalo > {D}/{ruta}")


def con_widgets(t):
    e = json.loads(t)
    e["paginas"] = [[{"id": 9001, "tipo": "widget", "clave": "noticias", "nombre": "", "x": 0, "y": 0, "w": 5, "h": 3, "apps": []},
                     {"id": 9002, "tipo": "widget", "clave": "fotos", "nombre": "", "x": 0, "y": 3, "w": 3, "h": 3, "apps": []}]] + e["paginas"]
    return json.dumps(e, ensure_ascii=False)


sh("input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; input keyevent KEYCODE_HOME")
time.sleep(5)
antes = sh(f"cat {D}/files/escritorio.json")
sh("mkdir -p /sdcard/Pictures; screencap -p /sdcard/Pictures/prueba.png; content call --uri content://media --method scan_file --arg /storage/emulated/0/Pictures/prueba.png")
editar("files/escritorio.json", con_widgets)
sh("logcat -c -b all; input keyevent KEYCODE_HOME")

# ---------- noticias reales ----------
di(bool(ve(r".+ · hace \d+ (min|h|d)", 60)), "noticias: el widget trae titulares de verdad")
try:
    d = json.loads(sh(f"cat {D}/files/noticias.json"))["noticias"]
except ValueError:
    d = []
print("fuentes que respondieron:", sorted({x["fuente"] for x in d}), len(d), "notas,", sum(bool(x["imagen"]) for x in d), "con foto")
di(len({x["fuente"] for x in d}) >= 3, "noticias: responden al menos 3 fuentes")
di(any(x["fecha"] for x in d) and all(x["titulo"] and "<" not in x["titulo"] for x in d), "noticias: títulos limpios y con fecha")

# ---------- fotos, con el selector de Android ----------
toca("Elige tus fotos")
toca("Agregar fotos")
time.sleep(4)
foto("selector")
r = ve(r"(photo|foto).*(taken|tomada).*|.*prueba\.png.*", 8)
if r:
    sh(f"input tap {(r[1][0] + r[1][2]) // 2} {(r[1][1] + r[1][3]) // 2}")
    time.sleep(2)
    toca(r"(add|agregar|añadir|done|listo)( \(1\))?", 6)
time.sleep(4)
n = sh(f"ls {D}/files/fotos | wc -l")
di(n == "1", "fotos: la elegida queda copiada en la Capa", n)
foto("fotos")
sh("input keyevent KEYCODE_HOME")
time.sleep(4)
foto("widgets")

# ---------- Spotify simulado ----------
sh("echo 'chrome --disable-fre --no-default-browser-check --no-first-run' > /data/local/tmp/chrome-command-line; am set-debug-app --persistent com.android.chrome")
editar("shared_prefs/ajustes.xml", lambda t: t.replace("</map>", f'<string name="spotify.id">{CID}</string></map>'))
sh("input keyevent KEYCODE_HOME")
time.sleep(5)
b = nodos()
ancho = int(re.search(r"(\d+)x", sh("wm size"))[1])
for y in (150, 110, 70, 190):
    sh(f"input tap {ancho // 2} {y}")
    time.sleep(1.5)
    if ve("Música", 1):
        break
toca("Música")
di(toca("Spotify", 8), "música: se abre con su pestaña de Spotify")
toca("Conectar", 8)
time.sleep(8)
foto("navegador")
di(any(p[1] == "/authorize" for p in pedidos) and any(p[1] == "/api/token" for p in pedidos), "Spotify: el navegador regresa el permiso a la Capa (PKCE)")
sh("input keyevent KEYCODE_HOME")
time.sleep(3)
if not ve("Canción 2", 6):
    for y in (150, 110, 70, 190):
        sh(f"input tap {ancho // 2} {y}")
        time.sleep(1.5)
        if ve("Música", 1):
            break
    toca("Música")
    toca("Spotify", 8)
di(bool(ve("Canción 2", 12)), "Spotify: muestra la fila")
foto("spotify-fila")
toca("Playlists")
di(toca("Rolas de prueba"), "Spotify: muestra las playlists")
di(toca("Canción 8"), "Spotify: abre una playlist")
p = [json.loads(x[3]) for x in pedidos if x[1] == "/v1/me/player/play"]
di(p and p[-1].get("context_uri") == "spotify:playlist:p1" and p[-1]["offset"]["uri"] == "spotify:track:8", "Spotify: toca esa canción dentro de su lista", str(p))
foto("spotify-lista")
di(sh(f"ls {D}/no_backup/spotify.json").endswith("spotify.json"), "Spotify: el permiso no sale en los respaldos")

# ---------- fondos animados: los cuatro, dibujados por el servicio de verdad ----------
sh("input keyevent KEYCODE_HOME")
time.sleep(2)
sh("am start -a android.service.wallpaper.CHANGE_LIVE_WALLPAPER --ecn android.service.wallpaper.extra.LIVE_WALLPAPER_COMPONENT mx.lalo.capa/.FondoVivo")
time.sleep(5)
foto("vista-previa")
toca(r"set wallpaper|apply|aplicar|establecer.*", 10)
toca(r"home screen|set on home screen|home and lock screens|home screen and lock screen|pantalla.*", 6)
time.sleep(3)
di("FondoVivo" in sh("dumpsys wallpaper"), "fondo animado: Android lo acepta como fondo")
sh("logcat -c; am start -n mx.lalo.capa/.Principal --es abrir fondos")
time.sleep(4)
toca("Animados")
for v in ("fluido", "ondas", "estrellas", "aurora"):
    toca(v.capitalize())
    di("FondoVivo" in sh("dumpsys wallpaper"), f"fondo animado: sigue puesto con {v}")
    sh("input keyevent KEYCODE_HOME")
    time.sleep(5)
    t = sh("logcat -d -s Capa")
    di(f"fondo animado: {v} " in t and "Exception" not in t, f"fondo animado: dibuja {v}", t[-300:])
    foto("vivo-" + v)
    sh("am start -n mx.lalo.capa/.Principal --es abrir fondos")
    time.sleep(3)
    toca("Animados", 4)

# ---------- Seguridad: la sección abre y los comandos se ven ----------
sh("am start -n mx.lalo.capa/.Principal --es abrir ajustes")
time.sleep(3)
for _ in range(8):
    if ve("Seguridad", 1):
        break
    sh("input swipe 500 1500 500 900 400")
    time.sleep(1)
toca("Seguridad", 3)
donde = []                   # posición del último paso tras cada arrastre: si no avanza, el panel no se desplaza
for _ in range(12):
    if ve(r"Termux no trae.*", 1):
        break
    donde.append((ve("2. Elige las categorías", 0) or (0, None))[1])
    t = time.time()
    sh("input swipe 60 1700 60 900 700")
    donde.append(round(time.time() - t, 1))
    time.sleep(1.5)
di(ve("Copiar comando", 8) and ve(r"Termux no trae.*", 1), "Seguridad: categorías y comando en Ajustes, hasta el final", donde)
foto("seguridad")

di(not sh("logcat -d -b crash | grep mx.lalo.capa"), "sin cierres")
editar("files/escritorio.json", lambda _: antes)
sh("input keyevent KEYCODE_HOME")
print(mal, "mal")
sys.exit(bool(mal))
