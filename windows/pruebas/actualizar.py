"""Actualizaciones en un Windows real:  actualizar.py CARPETA_INSTALADA CARPETA_PAQUETE  (la corre GitHub Actions)
Con una llave de prueba (la de Lalo no está en el repositorio) publica en este equipo una versión buena, una que no abre y una
con la firma cambiada; comprueba que la buena entra, que las otras no dejan nada roto y que «volver» funciona."""
import base64
import hashlib
import http.server
import json
import os
import re
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

DIR, PAQ = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
PROG, CASA = DIR / "programa", DIR / "datos"
LW = CASA / "config/lalo-widgets"
WEB = PAQ / "web"
WEB.mkdir(exist_ok=True)
TUBO = "\\\\.\\pipe\\lalo-widgets-" + re.sub(r"\W", "", os.environ["USERNAME"])
fallas = []


def di(bien, que, extra=""):
    print("BIEN" if bien else "MAL ", que, extra, flush=True)
    if not bien:
        fallas.append(que)


def pide(**d):
    try:
        with open(TUBO, "r+b", buffering=0) as f:
            f.write((json.dumps(d) + "\n").encode())
            return json.loads(f.readline() or b"null")
    except (OSError, ValueError):
        return None


def espera(f, seg):
    t = time.time()
    while time.time() - t < seg:
        r = f()
        if r:
            return r
        time.sleep(1)
    return None


def lee(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def viva():
    r = pide(destino="novedades", funcion="nacida")
    return isinstance(r, str) and r.isdigit() and int(r)


class Callado(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a):
        super().__init__(*a, directory=str(WEB))

    def log_message(self, *a):
        pass


subprocess.run(["openssl", "genrsa", "-out", "prueba.pem", "4096"], check=True, capture_output=True)
mod = subprocess.run(["openssl", "rsa", "-in", "prueba.pem", "-noout", "-modulus"], check=True, capture_output=True, text=True).stdout.strip().split("=")[1]


def llave(texto):
    return re.sub(r'LLAVE = int\(""".*?"""', f'LLAVE = int("""{mod}"""', texto, flags=re.S)


def publica(nombre, extra, cambia=None, trampa=False):
    """Mismo paquete con otro número y, si se pide, un archivo cambiado."""
    o = zipfile.ZipFile(PAQ / "lalo-widgets-windows.zip")
    v = {"numero": int(time.time()) + extra, "version": f"prueba-{nombre}"}
    ps = (PAQ / "lalo-widgets-windows.ps1").read_text(encoding="utf-8")
    ps = re.sub(r"\$NUMERO = '.*?'", f"$NUMERO = '{v['numero']}'", re.sub(r"\$VERSION = '.*?'", f"$VERSION = '{v['version']}'", ps))
    with zipfile.ZipFile(WEB / "lalo-widgets-windows.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for n in o.namelist():
            d = o.read(n)
            if n == "version.json":
                d = json.dumps(v).encode()
            elif n.endswith("lalo-widgets/novedades.py"):
                d = llave(d.decode()).encode()
            elif n == "instalador.ps1":
                d = b"\xef\xbb\xbf" + ps.encode()
            if cambia and n == cambia[0]:
                d = cambia[1](d)
            z.writestr(n, d)
    ps = re.sub(r"\$ZIP_SHA = '.*?'", "$ZIP_SHA = '" + hashlib.sha256((WEB / "lalo-widgets-windows.zip").read_bytes()).hexdigest() + "'", ps).encode()
    (WEB / "i.ps1").write_bytes(ps)
    datos = json.dumps({"formato": 1, "fecha": "hoy", "notas": [nombre], "windows": v | {
        "url": BASE + "/i.ps1", "sha256": hashlib.sha256(ps).hexdigest(), "tam": len(ps), "base": BASE,
        "requisitos": hashlib.sha256(o.read("requisitos.txt")).hexdigest()}})
    firma = subprocess.run(["openssl", "dgst", "-sha256", "-sign", "prueba.pem"], input=datos.encode(), check=True, capture_output=True).stdout
    if trampa:
        datos = datos.replace("hoy", "ayer")
    (WEB / "novedades.json").write_text(json.dumps({"datos": datos, "firma": base64.b64encode(firma).decode()}))
    return v["version"]


def orden(que):
    pide(op="orden", cmd=["python3", str(LW / "novedades.py").replace("\\", "/"), que])


def version():
    return lee(PROG / "version.json").get("version")


sv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Callado)
threading.Thread(target=sv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{sv.server_port}"
for f in (PROG / "interfaz/config/lalo-widgets/novedades.py", LW / "novedades.py"):       # la llave de prueba en lugar de la de Lalo
    if f.exists():
        f.write_text(llave(f.read_text(encoding="utf-8")), encoding="utf-8")
original = version()
LW.mkdir(parents=True, exist_ok=True)
(LW / "novedades.json").write_text('{"modo": "avisar"}')
(LW / "notas-mias.txt").write_text("no me borres")
subprocess.Popen([str(DIR / "python/tools/pythonw.exe"), "-m", "nucleo.principal", str(PROG / "interfaz"), "--config", str(CASA)], cwd=PROG,
                 env={**os.environ, "LALO_NOVEDADES_URL": BASE + "/novedades.json"})
antes = espera(viva, 60)
di(antes, "abre", version())

publica("trampa", 10, trampa=True)
orden("aplicar")
r = espera(lambda: "firma" in (x := lee(LW / "novedades-estado.json").get("error", "")) and x, 20)
di("firma" in (r or "") and version() == original, "firma cambiada: rechazada", r)

buena = publica("buena", 20)
orden("aplicar")
di(espera(lambda: version() == buena, 60), "versión buena instalada", version())
n = espera(lambda: (viva() or 0) > antes and viva(), 60)
di(n, "y abierta")
time.sleep(12)                                              # el instalador termina de comprobarla
orden("buscar")
e = espera(lambda: (x := lee(LW / "novedades-estado.json")).get("instalada") == buena and x, 20) or lee(LW / "novedades-estado.json")
di(e.get("instalada") == buena and not e.get("hay") and e.get("volver"), "estado al día", e)

orden("volver")
di(espera(lambda: version() == original and viva(), 90), "volver a la anterior", version())
time.sleep(3)

mala = publica("rota", 30, ("interfaz/qs/shell.qml", lambda d: d + b"\nesto no es QML {\n"))
orden("aplicar")
di(espera(lambda: version() == mala, 60), "versión rota: se prueba")
di(espera(lambda: version() == original and viva(), 150), "versión rota: regresó sola y abrió", version())
time.sleep(5)
orden("buscar")
e = espera(lambda: "regresó" in (x := lee(LW / "novedades-estado.json")).get("situacion", "") and x, 20) or lee(LW / "novedades-estado.json")
di("regresó" in e.get("situacion", ""), "y lo dice", e.get("situacion"))

di((LW / "notas-mias.txt").read_text() == "no me borres", "los ajustes siguen")
di(sorted(p.name for p in DIR.iterdir() if p.name.startswith("programa")) in (["programa"], ["programa", "programa.anterior"]), "sin restos",
   [p.name for p in DIR.iterdir()])
pide(op="salir")
time.sleep(6)
print(len(fallas), "mal")
sys.exit(bool(fallas))
