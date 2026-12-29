#!/usr/bin/env python3
"""Arma dist/lalo-widgets-windows.zip y dist/lalo-widgets-windows.ps1.   empaquetar.py DOTS_DE_END4 [CARPETA_DIST]"""
import hashlib
import json
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import date
from pathlib import Path

AQUI = Path(__file__).resolve().parent
dots = Path(sys.argv[1]).resolve()
dist = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else AQUI.parent / "dist"
dist.mkdir(parents=True, exist_ok=True)
numero = int(time.time())                      # siempre sube: así se sabe cuál es más nueva
version = date.today().strftime("%Y.%m.%d")
ps = (AQUI / "instalador.ps1").read_text(encoding="utf-8").replace("\r\n", "\n")
with tempfile.TemporaryDirectory() as t:
    subprocess.run([sys.executable, str(AQUI / "armar.py"), str(dots), f"{t}/interfaz"], check=True)
    h = hashlib.sha256()
    for c in (Path(t) / "interfaz", AQUI / "nucleo", AQUI / "guiones", AQUI / "qml"):
        for p in sorted(c.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                h.update(p.relative_to(c).as_posix().encode() + b"\0" + p.read_bytes())
    version += "+" + h.hexdigest()[:8]                                         # cambia siempre que cambie un archivo
    ps = ps.replace("@VERSION@", version).replace("@NUMERO@", str(numero))
    z = dist / "lalo-widgets-windows.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as f:
        def mete(nombre, datos):
            i = zipfile.ZipInfo(nombre, (2026, 1, 1, 0, 0, 0))                 # mismo contenido, mismo archivo
            i.compress_type = zipfile.ZIP_DEFLATED
            f.writestr(i, datos)
        for c, base in (("interfaz", Path(t) / "interfaz"), *((n, AQUI / n) for n in ("nucleo", "guiones", "qml"))):
            for p in sorted(base.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts:
                    mete(f"{c}/{p.relative_to(base).as_posix()}", p.read_bytes())
        for n in ("requisitos.txt", "fuentes.txt", "icono.ico", "LEEME.md"):
            mete(n, (AQUI / n).read_bytes())
        mete("version.json", json.dumps({"numero": numero, "version": version}))
        lic = next(dots.parent.glob("LICENSE*"))
        mete("LICENCIA-end4-GPL3.txt", lic.read_bytes())
        # Con BOM: PowerShell 5 lo necesita para leer los acentos desde un archivo
        mete("instalador.ps1", b"\xef\xbb\xbf" + ps.replace("\n", "\r\n").encode())
ps = ps.replace("@ZIP_SHA@", hashlib.sha256(z.read_bytes()).hexdigest())
(dist / "lalo-widgets-windows.ps1").write_text(ps, encoding="utf-8", newline="\n")
print(z, round(z.stat().st_size / 1e6, 1), "MB", version)
