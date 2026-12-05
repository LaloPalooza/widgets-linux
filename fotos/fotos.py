#!/usr/bin/env python3
"""Fuentes de fotos para el gestor y el widget del escritorio. Solo biblioteca estándar.

  fotos.py listar                 JSON con todas las fotos (carpetas locales + copias de Drive y Google Fotos)
  fotos.py elegir-carpeta         abre un selector de carpeta (kdialog, zenity o yad) e imprime la ruta
  fotos.py drive-estado           ¿rclone instalado?, ¿Drive conectado?
  fotos.py drive-conectar         inicia sesión en Google Drive (rclone abre el navegador; solo lectura)
  fotos.py drive-sincronizar      copia las fotos de la carpeta de Drive a la caché local
  fotos.py fotos-estado           ¿hay credenciales y sesión de Google Fotos?
  fotos.py fotos-elegir           abre el selector de Google Fotos y descarga copias de las fotos elegidas
  fotos.py borrar-copias FUENTE   borra la caché local de "drive" o "googlefotos" (nunca toca tus originales)

Cada orden escribe líneas JSON. Configuración: ~/.config/lalo-widgets/fotos.json (la escribe el panel).
Credenciales de Google Fotos (las creas tú): ~/.config/lalo-widgets/google-cliente.json.
Sesión (token): ~/.local/share/lalo-widgets/google-token.json, solo legible por ti.
"""
import base64
import hashlib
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
from pathlib import Path

HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config") / "lalo-widgets"
DATOS = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share") / "lalo-widgets"
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or HOME / ".cache") / "lalo-widgets/fotos"
AJUSTES = CONFIG / "fotos.json"
CLIENTE = CONFIG / "google-cliente.json"
TOKEN = DATOS / "google-token.json"
REMOTO = "lalo-gdrive"
EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
FUENTES = {"drive": CACHE / "drive", "googlefotos": CACHE / "googlefotos"}

# Se pueden cambiar para las pruebas (servidor falso local)
AUTH = os.environ.get("LALO_GOOGLE_AUTH", "https://accounts.google.com/o/oauth2/v2/auth")
TOKEN_URL = os.environ.get("LALO_GOOGLE_TOKEN", "https://oauth2.googleapis.com/token")
PICKER = os.environ.get("LALO_GOOGLE_PICKER", "https://photospicker.googleapis.com/v1")
SCOPE = "https://www.googleapis.com/auth/photospicker.mediaitems.readonly"


def emit(**data):
    print(json.dumps(data, ensure_ascii=False), flush=True)


def ajustes():
    try:
        return json.loads(AJUSTES.read_text())
    except (OSError, ValueError):
        return {}


def abrir_navegador(url):
    for cmd in (["xdg-open", url], ["gio", "open", url]):
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except FileNotFoundError:
            continue
    emit(estado="abre esta dirección en tu navegador", url=url)
    return False


# ---------- Listado ----------

def recorrer(carpeta, fuente, vistas):
    for raiz, dirs, archivos in os.walk(carpeta, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for nombre in sorted(archivos):
            if Path(nombre).suffix.lower() in EXT and not nombre.startswith("."):
                ruta = os.path.join(raiz, nombre)
                real = os.path.realpath(ruta)
                if real not in vistas:
                    vistas.add(real)
                    yield {"ruta": ruta, "fuente": fuente}


def listar():
    a, vistas, fotos = ajustes(), set(), []
    for carpeta in a.get("carpetas", []):
        p = Path(os.path.expanduser(carpeta))
        if p.is_dir():
            fotos.extend(recorrer(p, "local", vistas))
    if a.get("driveActivo", True):
        fotos.extend(recorrer(FUENTES["drive"], "drive", vistas))
    if a.get("googleFotosActivo", True):
        fotos.extend(recorrer(FUENTES["googlefotos"], "googlefotos", vistas))
    emit(fotos=fotos, total=len(fotos))


def elegir_carpeta():
    opciones = [["kdialog", "--getexistingdirectory", str(HOME)],
                ["zenity", "--file-selection", "--directory", "--title=Carpeta de fotos"],
                ["yad", "--file", "--directory", "--title=Carpeta de fotos"]]
    for cmd in opciones:
        if shutil.which(cmd[0]):
            hecho = subprocess.run(cmd, capture_output=True, text=True)
            ruta = hecho.stdout.strip()
            emit(carpeta=ruta) if ruta else emit(cancelado=True)
            return
    emit(error="No hay selector de carpetas (kdialog o zenity); escribe la ruta")


# ---------- Google Drive (rclone) ----------

def rclone(*args, timeout=None):
    return subprocess.run(["rclone", *args], capture_output=True, text=True, timeout=timeout)


def drive_estado():
    if not shutil.which("rclone"):
        emit(drive="sin-rclone")
        return
    conectado = f"{REMOTO}:" in rclone("listremotes").stdout.split()
    emit(drive="conectado" if conectado else "desconectado", copias=sum(1 for _ in recorrer(FUENTES["drive"], "drive", set())))


def drive_conectar():
    if not shutil.which("rclone"):
        emit(error="Falta rclone: sudo pacman -S --needed rclone")
        return
    emit(estado="Se abrió el navegador: inicia sesión en Google y acepta (solo lectura)")
    hecho = rclone("config", "create", REMOTO, "drive", "scope=drive.readonly", timeout=600)
    if hecho.returncode == 0 and f"{REMOTO}:" in rclone("listremotes").stdout.split():
        emit(ok=True, drive="conectado")
    else:
        emit(error=(hecho.stderr.strip() or "No se pudo conectar")[-200:])


def drive_sincronizar():
    if not shutil.which("rclone"):
        emit(error="Falta rclone: sudo pacman -S --needed rclone")
        return
    carpeta = ajustes().get("driveCarpeta", "Fotos").strip("/")
    destino = FUENTES["drive"]
    destino.mkdir(parents=True, exist_ok=True)
    emit(estado=f"Copiando «{carpeta}» de Google Drive…")
    filtro = ["--include", "*.{jpg,jpeg,png,webp,gif,bmp,JPG,JPEG,PNG,WEBP,GIF,BMP}"]
    # sync en la caché: refleja lo que hay en Drive (solo borra copias locales, nunca en Drive)
    hecho = rclone("sync", f"{REMOTO}:{carpeta}", str(destino), *filtro, "--max-size", "40M", "--transfers", "4")
    if hecho.returncode:
        emit(error=(hecho.stderr.strip() or "Falló la copia")[-200:])
    else:
        emit(ok=True, copias=sum(1 for _ in recorrer(destino, "drive", set())))


# ---------- Google Fotos (Picker API) ----------

def cliente():
    datos = json.loads(CLIENTE.read_text())
    datos = datos.get("installed") or datos.get("web") or datos
    return datos["client_id"], datos.get("client_secret", "")


def pedir(url, datos=None, token=None, metodo=None):
    cabeceras = {"Authorization": f"Bearer {token}"} if token else {}
    cuerpo = None
    if isinstance(datos, dict) and token:          # API: JSON
        cuerpo = json.dumps(datos).encode()
        cabeceras["Content-Type"] = "application/json"
    elif isinstance(datos, dict):                  # OAuth: formulario
        cuerpo = urllib.parse.urlencode(datos).encode()
    req = urllib.request.Request(url, data=cuerpo, headers=cabeceras, method=metodo)
    with urllib.request.urlopen(req, timeout=60) as r:
        contenido = r.read()
    return contenido


def guardar_token(datos):
    DATOS.mkdir(parents=True, exist_ok=True)
    TOKEN.touch(mode=0o600, exist_ok=True)
    os.chmod(TOKEN, 0o600)
    TOKEN.write_text(json.dumps(datos))


def iniciar_sesion(client_id, secret):
    """OAuth para apps de escritorio: navegador + servidor local en 127.0.0.1 (con PKCE)."""
    verificador = secrets.token_urlsafe(64)
    reto = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b"=").decode()
    estado = secrets.token_urlsafe(16)
    recibido = {}

    class Manejador(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state", [""])[0] == estado:
                recibido.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("<p>Listo. Ya puedes cerrar esta pestaña.</p>".encode())

        def log_message(self, *a):
            pass

    servidor = http.server.HTTPServer(("127.0.0.1", 0), Manejador)
    redirect = f"http://127.0.0.1:{servidor.server_port}"
    url = AUTH + "?" + urllib.parse.urlencode({
        "client_id": client_id, "redirect_uri": redirect, "response_type": "code", "scope": SCOPE,
        "code_challenge": reto, "code_challenge_method": "S256", "access_type": "offline",
        "prompt": "consent", "state": estado})
    emit(estado="Se abrió el navegador: inicia sesión en Google y acepta")
    abrir_navegador(url)
    servidor.timeout = 1
    limite = time.time() + 300
    while not recibido and time.time() < limite:
        servidor.handle_request()
    servidor.server_close()
    if "code" not in recibido:
        raise RuntimeError(recibido.get("error", "No se completó el inicio de sesión"))
    datos = json.loads(pedir(TOKEN_URL, {"code": recibido["code"], "client_id": client_id, "client_secret": secret,
                                         "redirect_uri": redirect, "grant_type": "authorization_code",
                                         "code_verifier": verificador}))
    datos["expira"] = time.time() + datos.get("expires_in", 3600) - 60
    guardar_token(datos)
    return datos["access_token"]


def acceso():
    client_id, secret = cliente()
    try:
        datos = json.loads(TOKEN.read_text())
    except (OSError, ValueError):
        return iniciar_sesion(client_id, secret)
    if datos.get("expira", 0) > time.time():
        return datos["access_token"]
    if datos.get("refresh_token"):
        try:
            nuevo = json.loads(pedir(TOKEN_URL, {"client_id": client_id, "client_secret": secret,
                                                 "refresh_token": datos["refresh_token"], "grant_type": "refresh_token"}))
            datos.update(nuevo, expira=time.time() + nuevo.get("expires_in", 3600) - 60)
            guardar_token(datos)
            return datos["access_token"]
        except urllib.error.HTTPError:
            pass                                    # sesión revocada: volver a iniciar
    return iniciar_sesion(client_id, secret)


def segundos(texto, defecto):
    try:
        return float(str(texto).rstrip("s"))
    except ValueError:
        return defecto


def fotos_estado():
    emit(credenciales=CLIENTE.exists(), sesion=TOKEN.exists(),
         copias=sum(1 for _ in recorrer(FUENTES["googlefotos"], "googlefotos", set())))


def fotos_elegir():
    if not CLIENTE.exists():
        emit(error=f"Faltan las credenciales: guarda el JSON de Google Cloud en {CLIENTE}")
        return
    token = acceso()
    sesion = json.loads(pedir(f"{PICKER}/sessions", {}, token, "POST"))
    emit(estado="Elige tus fotos en el navegador y pulsa «Listo»")
    abrir_navegador(sesion["pickerUri"].rstrip("/") + "/autoclose")
    espera = segundos(sesion.get("pollingConfig", {}).get("pollInterval"), 5)
    limite = time.time() + segundos(sesion.get("pollingConfig", {}).get("timeoutIn"), 1800)
    while not sesion.get("mediaItemsSet"):
        if time.time() > limite:
            emit(error="Se acabó el tiempo para elegir")
            return
        time.sleep(max(1, espera))
        sesion = json.loads(pedir(f"{PICKER}/sessions/{sesion['id']}", token=token))
    elegidas, pagina = [], None
    while True:
        q = {"sessionId": sesion["id"], "pageSize": 100, **({"pageToken": pagina} if pagina else {})}
        r = json.loads(pedir(f"{PICKER}/mediaItems?" + urllib.parse.urlencode(q), token=token))
        elegidas += [m for m in r.get("mediaItems", []) if m.get("type", "PHOTO") == "PHOTO"]
        pagina = r.get("nextPageToken")
        if not pagina:
            break
    destino = FUENTES["googlefotos"]
    destino.mkdir(parents=True, exist_ok=True)
    nuevas = 0
    for i, m in enumerate(elegidas, 1):
        archivo = m["mediaFile"]
        ext = Path(archivo.get("filename", "")).suffix.lower()
        ext = ext if ext in EXT else ".jpg"
        ruta = destino / f"{m['id'][:40]}{ext}"
        if not ruta.exists():
            datos = pedir(archivo["baseUrl"] + "=w2560-h2560", token=token)   # tamaño para pantalla
            tmp = ruta.with_suffix(ruta.suffix + ".part")
            tmp.write_bytes(datos)
            os.replace(tmp, ruta)
            nuevas += 1
        emit(estado=f"Descargando {i} de {len(elegidas)}", n=i, total=len(elegidas))
    try:
        pedir(f"{PICKER}/sessions/{sesion['id']}", token=token, metodo="DELETE")
    except urllib.error.URLError:
        pass
    emit(ok=True, nuevas=nuevas, elegidas=len(elegidas))


def borrar_copias(fuente):
    carpeta = FUENTES.get(fuente)
    if carpeta is None:
        emit(error="Fuente desconocida")
        return
    if carpeta.exists():
        shutil.rmtree(carpeta)
    emit(ok=True, borrada=fuente)


def main():
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    ordenes = {"listar": listar, "elegir-carpeta": elegir_carpeta, "drive-estado": drive_estado,
               "drive-conectar": drive_conectar, "drive-sincronizar": drive_sincronizar,
               "fotos-estado": fotos_estado, "fotos-elegir": fotos_elegir}
    try:
        if orden == "borrar-copias" and len(sys.argv) > 2:
            borrar_copias(sys.argv[2])
        elif orden in ordenes:
            ordenes[orden]()
        else:
            print(__doc__)
            return 2
    except (urllib.error.URLError, OSError, ValueError, KeyError, RuntimeError, subprocess.TimeoutExpired) as e:
        emit(error=str(e)[-200:])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
