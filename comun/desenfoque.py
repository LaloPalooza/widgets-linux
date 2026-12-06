#!/usr/bin/env python3
"""Desenfoque prerenderizado: guarda una versión pequeña y desenfocada del fondo para que los paneles la usen
como "vidrio" sin que Hyprland desenfoque en vivo (cero costo por cuadro). Se rehace solo si cambia el fondo.

  desenfoque.py RUTA        imagen o video (de un video toma un cuadro con ffmpeg)
Escribe ~/.cache/lalo-widgets/desenfoque-HUELLA.jpg y desenfoque.json {"ruta", "origen", "t"}."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

ANCHO = 480                 # basta: al ampliarse 4x el desenfoque oculta la falta de detalle
RADIO = 9                   # a 480 px equivale a ~36 px en 1920
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lalo-widgets"
VIDEO = (".mp4", ".webm", ".mkv", ".mov", ".gif", ".ogv")


def main(origen):
    o = Path(origen)
    st = o.stat()
    huella = hashlib.sha1(f"{o.resolve()}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:12]
    salida = CACHE / f"desenfoque-{huella}.jpg"
    CACHE.mkdir(parents=True, exist_ok=True)
    if not salida.exists():
        if o.suffix.lower() in VIDEO:
            with tempfile.TemporaryDirectory() as d:
                cuadro = Path(d) / "c.png"
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-i", str(o), "-frames:v", "1",
                                "-vf", f"scale={ANCHO}:-2", str(cuadro)], check=True, timeout=30)
                im = Image.open(cuadro).convert("RGB")
        else:
            im = Image.open(o)
            im.draft("RGB", (ANCHO * 2, ANCHO * 2))      # JPEG: decodifica ya reducido (rápido)
            im = im.convert("RGB")
        im.thumbnail((ANCHO, ANCHO * 4), Image.Resampling.BILINEAR)
        im = im.filter(ImageFilter.GaussianBlur(RADIO))
        im = ImageEnhance.Color(im).enhance(1.15)      # el desenfoque apaga los colores: devolverles viveza
        im.save(salida, quality=88)
        for viejo in sorted(CACHE.glob("desenfoque-*.jpg"), key=lambda p: p.stat().st_mtime)[:-3]:
            if viejo != salida:
                viejo.unlink()
    datos = CACHE / "desenfoque.json"
    tmp = datos.with_suffix(".tmp")
    tmp.write_text(json.dumps({"ruta": str(salida), "origen": str(o), "t": time.time()}))
    tmp.replace(datos)
    print(salida)


if __name__ == "__main__":
    main(sys.argv[1])
