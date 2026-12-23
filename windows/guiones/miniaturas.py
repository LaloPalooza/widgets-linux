#!/usr/bin/env python3
"""Miniaturas de imágenes con los nombres del estándar de Freedesktop, que es donde las busca end-4.

  miniaturas.py una ORIGEN DESTINO LADO                 (sale con 1 si la creó, 0 si ya estaba: así lo espera el QML)
  miniaturas.py --size TAM --machine_progress -d CARPETA"""
import hashlib
import os
import sys
from pathlib import Path
from urllib.parse import quote

from PIL import Image

LADO = {"normal": 128, "large": 256, "x-large": 512, "xx-large": 1024}


def hacer(o, d, lado):
    if Path(d).exists():
        return 0
    Path(d).parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(o)
    im.thumbnail((lado, lado))
    t = f"{d}.{os.getpid()}.png"
    im.convert("RGBA").save(t)
    os.replace(t, d)
    return 1


def main(a):
    if a[0] == "una":
        return hacer(a[1], a[2], int(a[3]))
    tam, dir_ = a[a.index("--size") + 1], Path(a[a.index("-d") + 1])
    f = sorted(p for p in dir_.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".avif"))
    for i, p in enumerate(f, 1):
        r = str(p).replace("\\", "/")
        u = r[0].lower() + r[1:] if r[1:2] == ":" else r    # Qt.resolvedUrl("C:/…") devuelve «c:/…»
        n = hashlib.md5(("file://" + "/".join(quote(x, safe="!*'()~") for x in u.split("/"))).encode()).hexdigest()
        try:
            hacer(p, f"{os.environ['XDG_CACHE_HOME']}/thumbnails/{tam}/{n}.png", LADO[tam])
        except (OSError, ValueError):
            pass
        print(f"PROGRESS {i}/{len(f)} FILE {r}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
