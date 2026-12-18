"""Prueba de fotos.py sin internet: carpetas locales falsas y un servidor local que imita a Google
(OAuth con PKCE, Photos Picker API y descarga con token). No toca nada fuera de una carpeta temporal.
Uso: python3 fotos/prueba.py"""
import base64, hashlib, http.server, json, os, subprocess, sys, tempfile, threading, urllib.parse
from pathlib import Path

aqui = Path(__file__).parent
tmp = Path(tempfile.mkdtemp())
home = tmp / "home"
(home / ".config/lalo-widgets").mkdir(parents=True)
fotos = home / "Imágenes/Viaje con espacios"
(fotos / "sub").mkdir(parents=True)
for n in ("a.jpg", "b.PNG", "sub/c.webp", "nota.txt", ".oculta.jpg"):
    (fotos / n).write_bytes(b"x")
(home / "enlace").symlink_to(fotos)                       # la misma carpeta dos veces: sin duplicados
(home / ".config/lalo-widgets/fotos.json").write_text(json.dumps({"carpetas": [str(fotos), str(home / "enlace"), "/no/existe"]}))
(home / ".config/lalo-widgets/google-cliente.json").write_text(json.dumps({"installed": {"client_id": "cid", "client_secret": "sec"}}))

estado = {"verificador": None, "borrada": False}


class Google(http.server.BaseHTTPRequestHandler):
    def responder(self, datos, tipo="application/json", codigo=200):
        cuerpo = datos if isinstance(datos, bytes) else json.dumps(datos).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def autorizado(self):
        return self.headers.get("Authorization") == "Bearer AT1"

    def do_POST(self):
        largo = int(self.headers.get("Content-Length", 0))
        cuerpo = self.rfile.read(largo).decode()
        if self.path == "/token":
            q = dict(urllib.parse.parse_qsl(cuerpo))
            reto = base64.urlsafe_b64encode(hashlib.sha256(q["code_verifier"].encode()).digest()).rstrip(b"=").decode()
            assert q["code"] == "COD" and reto == estado["reto"] and q["client_id"] == "cid", q
            return self.responder({"access_token": "AT1", "refresh_token": "RT", "expires_in": 3600})
        if self.path == "/v1/sessions" and self.autorizado():
            return self.responder({"id": "S1", "pickerUri": "http://elegir/S1", "mediaItemsSet": False,
                                   "pollingConfig": {"pollInterval": "0.2s", "timeoutIn": "30s"}})
        self.responder({"error": "no"}, codigo=401)

    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        if not self.autorizado():
            return self.responder({"error": "sin token"}, codigo=401)
        if p.path == "/v1/sessions/S1":
            return self.responder({"id": "S1", "mediaItemsSet": True})
        if p.path == "/v1/mediaItems":
            q = dict(urllib.parse.parse_qsl(p.query))
            if "pageToken" not in q:
                return self.responder({"mediaItems": [
                    {"id": "F1", "type": "PHOTO", "mediaFile": {"baseUrl": f"{base}/img/1", "filename": "playa.JPG"}},
                    {"id": "V1", "type": "VIDEO", "mediaFile": {"baseUrl": f"{base}/img/v", "filename": "v.mp4"}}],
                    "nextPageToken": "P2"})
            return self.responder({"mediaItems": [{"id": "F2", "mediaFile": {"baseUrl": f"{base}/img/2", "filename": "x.heic"}}]})
        if p.path in ("/img/1=w2560-h2560", "/img/2=w2560-h2560"):
            return self.responder(b"JPEGDATA", "image/jpeg")
        self.responder({"error": p.path}, codigo=404)

    def do_DELETE(self):
        estado["borrada"] = self.path == "/v1/sessions/S1" and self.autorizado()
        self.responder({})

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Google)
base = f"http://127.0.0.1:{srv.server_port}"
threading.Thread(target=srv.serve_forever, daemon=True).start()

# "Navegador" falso: acepta el permiso y vuelve a la app con el código
bin_ = tmp / "bin"
bin_.mkdir()
(bin_ / "xdg-open").write_text(f"""#!{sys.executable}
import sys, urllib.parse, urllib.request, json
u = urllib.parse.urlparse(sys.argv[1]); q = dict(urllib.parse.parse_qsl(u.query))
if u.path.endswith("/auth"):
    open({str(tmp / 'reto')!r}, "w").write(q["code_challenge"])
    urllib.request.urlopen(q["redirect_uri"] + "?" + urllib.parse.urlencode({{"code": "COD", "state": q["state"]}}))
else:
    open({str(tmp / 'abierto')!r}, "w").write(sys.argv[1])
""")
(bin_ / "xdg-open").chmod(0o755)


def correr(*args):
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME="", XDG_DATA_HOME="", XDG_CACHE_HOME="",
               PATH=f"{bin_}:{os.environ['PATH']}", LALO_GOOGLE_AUTH=f"{base}/auth",
               LALO_GOOGLE_TOKEN=f"{base}/token", LALO_GOOGLE_PICKER=f"{base}/v1")
    env = {k: v for k, v in env.items() if v != ""}
    salida = subprocess.run([sys.executable, str(aqui / "fotos.py"), *args], env=env, capture_output=True, text=True, timeout=60)
    return [json.loads(l) for l in salida.stdout.splitlines()], salida.returncode


# Listado local
lineas, _ = correr("listar")
rutas = sorted(Path(f["ruta"]).name for f in lineas[-1]["fotos"])
assert rutas == ["a.jpg", "b.PNG", "c.webp"] and lineas[-1]["total"] == 3, lineas
print("listar ok:", rutas)

# Google Fotos: inicio de sesión + selector + descargas (el reto PKCE lo comprueba el servidor)
estado["reto"] = None          # el servidor lee el reto que el navegador falso guardó
orig_post = Google.do_POST
def do_POST(self):
    estado["reto"] = (tmp / "reto").read_text() if (tmp / "reto").exists() else None
    orig_post(self)
Google.do_POST = do_POST

lineas, codigo = correr("fotos-elegir")
assert codigo == 0 and lineas[-1].get("ok") and lineas[-1]["nuevas"] == 2 and lineas[-1]["elegidas"] == 2, lineas
assert (tmp / "abierto").read_text() == "http://elegir/S1/autoclose" and estado["borrada"]
copias = sorted(p.name for p in (home / ".cache/lalo-widgets/fotos/googlefotos").iterdir())
assert copias == ["F1.jpg", "F2.jpg"], copias
token = home / ".local/share/lalo-widgets/google-token.json"
assert oct(token.stat().st_mode & 0o777) == "0o600" and json.loads(token.read_text())["refresh_token"] == "RT"
print("google fotos ok:", copias)

# Segunda vez: usa el token guardado (sin navegador) y no vuelve a descargar
(tmp / "reto").unlink()
lineas, codigo = correr("fotos-elegir")
assert codigo == 0 and lineas[-1]["nuevas"] == 0 and not (tmp / "reto").exists(), lineas
lineas, _ = correr("listar")
assert lineas[-1]["total"] == 5 and sum(f["fuente"] == "googlefotos" for f in lineas[-1]["fotos"]) == 2
lineas, _ = correr("fotos-estado")
assert lineas[-1] == {"credenciales": True, "sesion": True, "copias": 2}, lineas

# Borrar copias: solo la caché
lineas, _ = correr("borrar-copias", "googlefotos")
assert lineas[-1]["ok"] and not (home / ".cache/lalo-widgets/fotos/googlefotos").exists() and (fotos / "a.jpg").exists()
lineas, codigo = correr("borrar-copias", "../../etc")
assert lineas[-1].get("error") and codigo == 0
print("FOTOS OK")
