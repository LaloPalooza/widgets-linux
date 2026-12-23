#!/usr/bin/env python3
"""Publica la versión que está en dist/ para que Linux, Windows y Android la reciban solas.

  python3 publicar.py "Nota corta" ["Otra nota"…]

Antes: empaquetar todo, hacer commit y push. SOLO cuando Lalo dijo que el cambio quedó bien.
Comprueba que lo que hay en GitHub sea idéntico a dist/, arma dist/novedades.json y lo firma con la llave de Lalo
(android/firma.properties, fuera de git). Después hay que hacer commit y push de dist/novedades.json: ese push es el que publica."""
import base64
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI / "novedades"))
import novedades  # noqa: E402

DIST = AQUI / "dist"
RUTAS = {n: DIST / n for n in ("lalo-widgets-instalador.sh", "lalo-widgets-windows.ps1", "lalo-widgets-windows.zip", "lalo-capa.apk")}


def git(*a):
    return subprocess.run(["git", "-C", str(AQUI), *a], check=True, capture_output=True, text=True).stdout.strip()


def huella(d):
    return hashlib.sha256(d).hexdigest()


def firmar(datos):
    f = dict(x.split("=", 1) for x in (AQUI / "android/firma.properties").read_text().split() if "=" in x)
    pem = subprocess.run(["openssl", "pkcs12", "-in", f["archivo"], "-nocerts", "-nodes", "-passin", "stdin"], input=f["clave"].encode(),
                         check=True, capture_output=True).stdout
    # la llave privada solo pasa por memoria (tubería), nunca a un archivo
    import os
    r, w = os.pipe()
    os.write(w, pem)
    os.close(w)
    return subprocess.run(["openssl", "dgst", "-sha256", "-sign", f"/dev/fd/{r}"], input=datos, check=True, capture_output=True, pass_fds=(r,)).stdout


def armar(notas, base, leer=lambda n: RUTAS[n].read_bytes()):
    sh, ps, zi, apk = (leer(n) for n in RUTAS)
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(sh[sh.index(b"\n__PAQUETE__\n") + 13:]))) as t:
        numero, version = (t.extractfile("instalador/" + n).read().decode().strip() for n in ("NUMERO", "VERSION"))
    if re.search(rb"\$ZIP_SHA = '(\w+)'", ps)[1].decode() != huella(zi):
        raise SystemExit("El .ps1 y el .zip de Windows no son del mismo empaquetado")
    z = zipfile.ZipFile(io.BytesIO(zi))
    vw = json.loads(z.read("version.json"))
    aapt = sorted(Path("/opt/android-sdk/build-tools").glob("*/aapt2"))[-1]
    info = subprocess.run([str(aapt), "dump", "badging", str(RUTAS["lalo-capa.apk"])], check=True, capture_output=True, text=True).stdout
    codigo, nombre = re.search(r"versionCode='(\d+)' versionName='([^']+)'", info).groups()

    def ficha(n, d, **k):
        return k | {"url": f"{base}/{n}", "sha256": huella(d), "tam": len(d)}
    datos = json.dumps({
        "formato": 1, "fecha": time.strftime("%Y-%m-%d"), "notas": notas,
        "linux": ficha("lalo-widgets-instalador.sh", sh, numero=int(numero), version=version),
        "windows": ficha("lalo-widgets-windows.ps1", ps, numero=vw["numero"], version=vw["version"], base=base, requisitos=huella(z.read("requisitos.txt"))),
        "android": ficha("lalo-capa.apk", apk, numero=int(codigo), version=nombre)}, ensure_ascii=False)
    firma = firmar(datos.encode())
    assert novedades.firma_buena(datos.encode(), firma), "la firma no corresponde a la llave pública de novedades.py"
    return json.dumps({"datos": datos, "firma": base64.b64encode(firma).decode()}, ensure_ascii=False, indent=1) + "\n"


def main(notas):
    if not notas or notas[0].startswith("-"):
        raise SystemExit(__doc__)
    if git("status", "--porcelain", "--", *map(str, RUTAS.values())):
        raise SystemExit("dist/ tiene cambios sin commit")
    base = novedades.REPO + git("rev-parse", "HEAD") + "/dist"          # fijada a este commit: lo que se suba después no la cambia
    for n, p in RUTAS.items():
        with urllib.request.urlopen(f"{base}/{n}", timeout=60) as r:
            if r.read() != p.read_bytes():
                raise SystemExit(f"{n}: lo que hay en GitHub no es igual a dist/ (¿falta push?)")
    nuevo = armar(notas, base)
    (DIST / "novedades.json").write_text(nuevo, encoding="utf-8")
    d = json.loads(json.loads(nuevo)["datos"])
    print("Firmado: Linux", d["linux"]["version"], "· Windows", d["windows"]["version"], "· Android", d["android"]["version"])
    print("Falta commit y push de dist/novedades.json: con eso les llega a los equipos.")


if __name__ == "__main__":
    main(sys.argv[1:])
