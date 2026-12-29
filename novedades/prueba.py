"""Actualización automática en Linux, sin interfaz, sobre una copia de end-4 LIMPIO:  python3 novedades/prueba.py RUTA/dots/.config
Llave de prueba; el paquete sale de dist/ (ejecutar antes empaquetar.py). Comprueba qué entra, qué se rechaza y que nada quede a medias."""
import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
t = Path(tempfile.mkdtemp(prefix="lalo-prueba-"))
cfg, web = t / "config", t / "web"
shutil.copytree(sys.argv[1], cfg, symlinks=True)
web.mkdir()
(t / "bin").mkdir()                                     # sin qs ni avisos: no toca la sesión de quien corre la prueba
for n in ("qs", "notify-send", "systemctl", "hyprctl", "pgrep"):
    (t / "bin" / n).write_text("#!/bin/sh\nexit 1\n")
    (t / "bin" / n).chmod(0o755)
env = {**os.environ, "XDG_CONFIG_HOME": str(cfg), "XDG_DATA_HOME": str(t / "data"), "HOME": str(t), "PATH": f"{t}/bin:{os.environ['PATH']}",
       "LALO_NOVEDADES_URL": (web / "l.json").as_uri(), "PYTHONDONTWRITEBYTECODE": "1"}
subprocess.run(["openssl", "genrsa", "-out", t / "k.pem", "4096"], check=True, capture_output=True)
mod = subprocess.run(["openssl", "rsa", "-in", t / "k.pem", "-noout", "-modulus"], check=True, capture_output=True, text=True).stdout.strip()[8:]
sh = (REPO / "dist/lalo-widgets-instalador.sh").read_bytes()
corte = sh.index(b"\n__PAQUETE__\n") + 13
base = {m.name: (m, d) for f in [tarfile.open(fileobj=io.BytesIO(base64.b64decode(sh[corte:])))] for m in f.getmembers() for d in [f.extractfile(m).read()]}


def paquete(numero, cambios=()):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:gz") as o:
        for n, (m, d) in base.items():
            c = n.split("/", 1)[1]
            d = {"NUMERO": str(numero).encode(), "VERSION": f"v{numero}".encode()}.get(c, d) + dict(cambios).get(c, b"")
            if c == "novedades/novedades.py":
                a, z = d.index(b'LLAVE = int("""') + 15, d.index(b'""".replace')
                d = d[:a] + mod.encode() + d[z:]
            i = tarfile.TarInfo(n)
            i.size, i.mode = len(d), m.mode
            o.addfile(i, io.BytesIO(d))
    return sh[:corte] + base64.encodebytes(b.getvalue())


def publica(numero, cambios=(), trampa="", **mas):
    p = paquete(numero, cambios)
    (web / "i.sh").write_bytes(p)
    datos = json.dumps({"notas": ["x"], "linux": {"numero": numero, "version": f"v{numero}", "url": (web / "i.sh").as_uri(),
                                                "sha256": hashlib.sha256(p).hexdigest(), "tam": len(p)} | mas})
    firma = subprocess.run(["openssl", "dgst", "-sha256", "-sign", t / "k.pem"], input=datos.encode(), check=True, capture_output=True).stdout
    (web / "l.json").write_text(json.dumps({"datos": datos + trampa, "firma": base64.b64encode(firma).decode()}))


def nov(que):
    subprocess.run([sys.executable, cfg / "lalo-widgets/novedades.py", que], env=env, capture_output=True, timeout=60)
    e = json.loads((cfg / "lalo-widgets/novedades-estado.json").read_text())
    return e.get("error") or e.get("situacion") or ""


def huella():
    h = hashlib.sha256()
    for p in sorted(cfg.rglob("*")):
        if p.is_file() and not p.is_symlink() and "respaldos" not in p.parts and "novedades-" not in p.name and p.suffix != ".lock":
            h.update(str(p).encode() + p.read_bytes())
    return h.hexdigest()


def version():
    return json.loads((cfg / "lalo-widgets/instalado.json").read_text())["version"]


try:
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(paquete(10)[corte:]))) as f:
        f.extractall(t / "data/lalo-widgets", filter="data")
    subprocess.run([sys.executable, "-c", """import sys; sys.path.insert(0, sys.argv[1])
import instalar, parches
parches.MODO = "optimizado"
m = instalar.ordenar(["ventanas", "apariencia", "sistema", "tareas", "mascota", "lateral", "menu"])
p = instalar.comprobar(m); assert not p["errores"], p["errores"]
assert instalar.ejecutar(p, m, set()); instalar.escribir(instalar.MODO, "optimizado\\n")""", t / "data/lalo-widgets/instalador"], env=env, check=True, capture_output=True)
    uno = huella()
    for nombre, dice, kw in (("firma cambiada", "firma", {"trampa": " "}), ("huella distinta", "no coincide", {"sha256": "0" * 64}),
                             ("más vieja", "", {"numero": 9}), (".py con error", "error en", {"cambios": [("sistema/sistema.py", b"\ndef (\n")]})):
        publica(11, **kw) if "numero" not in kw else publica(9)
        r = nov("aplicar")
        assert dice in r and huella() == uno and version() == "v10", (nombre, r)
        print("bien:", nombre)
    a_mano = cfg / "quickshell/ii/modules/ii/sistema/Anillo.qml"
    limpio = a_mano.read_bytes()
    a_mano.write_bytes(limpio + b"// mio\n")
    publica(12, [("sistema/qml/Anillo.qml", b"// nuevo\n")])
    r = nov("aplicar")
    assert "a mano" in r and a_mano.read_bytes() == limpio + b"// mio\n" and version() == "v10", r
    print("bien: archivo cambiado a mano se respeta")
    a_mano.write_bytes(limpio)
    assert huella() == uno
    r = nov("aplicar")
    assert version() == "v12" and a_mano.read_bytes() == limpio + b"// nuevo\n" and not r, r
    print("bien: se instala")
    r = nov("volver")
    assert version() == "v10" and huella() == uno, r
    print("bien: volver deja todo idéntico")
    # corte a la mitad: queda el diario y un archivo a medias
    publica(13, [("sistema/qml/Anillo.qml", b"// trece\n")])
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(paquete(13, [("sistema/qml/Anillo.qml", b"// trece\n")])[corte:]))) as f:
        f.extractall(t / "x", filter="data")
    subprocess.run([sys.executable, t / "x/instalador/instalar.py", "--actualizar"], env=env, check=True, capture_output=True)
    assert (cfg / "lalo-widgets/novedades-encurso.json").exists() and huella() != uno
    nov("buscar")
    assert huella() == uno and version() == "v10" and not (cfg / "lalo-widgets/novedades-encurso.json").exists()
    print("bien: interrumpida a la mitad, se restaura")
    print("NOVEDADES OK")
finally:
    shutil.rmtree(t)
