#!/usr/bin/env python3
"""Desenfoque prerenderizado: guarda una versión pequeña y desenfocada del fondo para que los paneles la usen
como "vidrio" sin que Hyprland desenfoque en vivo (cero costo por cuadro). Se rehace solo si cambia el fondo.

  desenfoque.py RUTA [NIVEL]   imagen o video (de un video toma un cuadro con ffmpeg); NIVEL 0-1 (Ajustes)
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
RADIO_MAX = 22              # nivel 1 → 22 px a 480 de ancho (~88 px en 1920)
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lalo-widgets"
VIDEO = (".mp4", ".webm", ".mkv", ".mov", ".gif", ".ogv")


def main(origen, nivel=0.4):
    o = Path(origen)
    st = o.stat()
    radio = max(0, round(RADIO_MAX * min(1.0, max(0.0, nivel)), 1))
    huella = hashlib.sha1(f"{o.resolve()}|{st.st_mtime_ns}|{st.st_size}|{radio}".encode()).hexdigest()[:12]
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
        if radio:
            im = im.filter(ImageFilter.GaussianBlur(radio))
        im = ImageEnhance.Color(im).enhance(1.15)      # el desenfoque apaga los colores: devolverles viveza
        im.save(salida, quality=88)
        for viejo in sorted(CACHE.glob("desenfoque-*.jpg"), key=lambda p: p.stat().st_mtime)[:-3]:
            if viejo != salida:
                viejo.unlink()
    datos = CACHE / "desenfoque.json"
    tmp = datos.with_suffix(".tmp")
    tmp.write_text(json.dumps({"ruta": str(salida), "origen": str(o), "nivel": nivel, "t": time.time()}))
    tmp.replace(datos)
    print(salida)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        nivel = float(sys.argv[2])
    else:               # sin nivel (app de fondos): el que está guardado en Ajustes
        try:
            cfg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
            nivel = float(json.loads((cfg / "lalo-widgets/cristal.json").read_text()).get("desenfoque", 0.4))
        except (OSError, ValueError, TypeError):
            nivel = 0.4
    main(sys.argv[1], nivel)
