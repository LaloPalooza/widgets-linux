#!/usr/bin/env python3
"""Paleta de cada fondo para la app Fondos: la misma de Material You que end-4 generaría con ese fondo
(cuantiza, elige el color fuente y arma el esquema como scripts/colors/generate_colors_material.py).
Corre con el python del venv de end-4 (materialyoucolor, PIL; cv2 y numpy para el tipo «auto»).

  paleta.py --cache DIR --modo dark|light FUENTE...
      FUENTE: URL de una miniatura, imagen local o video local (de un video se saca un cuadro con ffmpeg).
      Una línea JSON por fuente, en cuanto está lista:
      {"clave": FUENTE, "miniatura": "ruta local de la imagen", "paleta": {"primario": "#RRGGBB", ...}}
      o {"clave": FUENTE, "error": "..."}.
Resultados guardados en DIR/paletas.json y miniaturas en DIR/miniaturas/ (no se repite el trabajo).
"""
import hashlib
import json
import math
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

AGENTE = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) lalo-widgets-fondos/2.0"}
VIDEO = (".mp4", ".webm", ".mkv", ".mov", ".ogv")
# nombre en la app -> color de MaterialDynamicColors
COLORES = {
    "primario": "primary", "sobre_primario": "onPrimary",
    "secundario": "secondary", "sobre_secundario": "onSecondary",
    "terciario": "tertiary", "sobre_terciario": "onTertiary",
    "contenedor": "primaryContainer", "sobre_contenedor": "onPrimaryContainer",
    "superficie": "surface", "sobre_superficie": "onSurface",
}


def tipo_de_paleta():
    """appearance.palette.type de end-4 («auto» si no se puede leer)."""
    cfg = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "illogical-impulse" / "config.json"
    try:
        datos = json.loads(cfg.read_text())
        return (datos.get("appearance", {}).get("palette", {}).get("type") or "auto").strip()
    except (OSError, ValueError, AttributeError):
        return "auto"


def esquema_auto(ruta):
    """Lo mismo que scripts/colors/scheme_for_image.py de end-4 (colorido de Hasler y Süsstrunk)."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return "scheme-tonal-spot"
    img = cv2.imread(str(ruta))
    if img is None:
        return "scheme-tonal-spot"
    h, w = img.shape[:2]
    if max(h, w) > 128:
        k = 128 / max(h, w)
        img = cv2.resize(img, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
    b, g, r = cv2.split(img.astype("float"))
    rg, yb = np.absolute(r - g), np.absolute(0.5 * (r + g) - b)
    colorido = np.sqrt(np.std(rg) ** 2 + np.std(yb) ** 2) + 0.3 * np.sqrt(np.mean(rg) ** 2 + np.mean(yb) ** 2)
    return "scheme-neutral" if colorido < 40 else "scheme-tonal-spot"


def clase_esquema(nombre):
    m = __import__("materialyoucolor.scheme", fromlist=["x"])
    modulos = {
        "scheme-fruit-salad": ("scheme_fruit_salad", "SchemeFruitSalad"),
        "scheme-expressive": ("scheme_expressive", "SchemeExpressive"),
        "scheme-monochrome": ("scheme_monochrome", "SchemeMonochrome"),
        "scheme-rainbow": ("scheme_rainbow", "SchemeRainbow"),
        "scheme-neutral": ("scheme_neutral", "SchemeNeutral"),
        "scheme-fidelity": ("scheme_fidelity", "SchemeFidelity"),
        "scheme-content": ("scheme_content", "SchemeContent"),
        "scheme-vibrant": ("scheme_vibrant", "SchemeVibrant"),
    }
    archivo, clase = modulos.get(nombre, ("scheme_tonal_spot", "SchemeTonalSpot"))
    return getattr(__import__(f"{m.__name__}.{archivo}", fromlist=[clase]), clase)


def paleta_de(ruta, oscuro, tipo):
    from PIL import Image
    from materialyoucolor.quantize import QuantizeCelebi
    from materialyoucolor.score.score import Score
    from materialyoucolor.hct import Hct
    from materialyoucolor.dynamiccolor.material_dynamic_colors import MaterialDynamicColors

    imagen = Image.open(ruta)
    if imagen.format == "GIF":
        imagen.seek(1)
    if imagen.mode in ("L", "P"):
        imagen = imagen.convert("RGB")
    w, h = imagen.size
    k = math.sqrt(128 * 128 / (w * h)) if w * h > 128 * 128 else 1       # calculate_optimal_size de end-4
    if k < 1:
        imagen = imagen.resize((max(1, round(w * k)), max(1, round(h * k))), Image.Resampling.BICUBIC)
    argb = Score.score(QuantizeCelebi(list(imagen.getdata()), 128))[0]
    esquema = clase_esquema(esquema_auto(ruta) if tipo == "auto" else tipo)(Hct.from_int(argb), oscuro, 0.0)
    salida = {}
    for nuestro, suyo in COLORES.items():
        r, g, b = getattr(MaterialDynamicColors, suyo).get_hct(esquema).to_rgba()[:3]
        salida[nuestro] = "#{:02X}{:02X}{:02X}".format(r, g, b)
    return salida


def miniatura(fuente, carpeta):
    """Imagen local para la fuente: la descarga, saca un cuadro del video o usa la imagen tal cual."""
    if fuente.startswith(("http://", "https://")):
        ext = os.path.splitext(fuente.split("?")[0])[1].lower()
        destino = carpeta / (hashlib.sha1(fuente.encode()).hexdigest()[:20] + (ext if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif") else ".jpg"))
        if not destino.exists():
            with urllib.request.urlopen(urllib.request.Request(fuente, headers=AGENTE), timeout=20) as r:
                datos = r.read()
            destino.write_bytes(datos)
        return destino
    ruta = Path(fuente)
    if ruta.suffix.lower() in VIDEO:
        destino = carpeta / (hashlib.sha1(fuente.encode()).hexdigest()[:20] + ".jpg")
        if not destino.exists():
            for segundo in ("2", "0"):                  # videos de menos de 2 s: el primer cuadro
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", segundo, "-i", str(ruta), "-frames:v", "1",
                                "-vf", "scale=640:-2", str(destino)], capture_output=True, timeout=30)
                if destino.exists() and destino.stat().st_size:
                    break
            else:
                raise ValueError("ffmpeg no pudo sacar un cuadro del video")
        return destino
    if not ruta.exists():
        raise ValueError("No existe " + fuente)
    return ruta


def main(argv):
    cache, oscuro, fuentes, i = None, True, [], 0
    while i < len(argv):
        if argv[i] == "--cache" and i + 1 < len(argv):
            cache, i = Path(argv[i + 1]), i + 2
        elif argv[i] == "--modo" and i + 1 < len(argv):
            oscuro, i = argv[i + 1] != "light", i + 2
        else:
            fuentes.append(argv[i])
            i += 1
    if not cache or not fuentes:
        print(json.dumps({"error": "Uso: paleta.py --cache DIR --modo dark|light FUENTE..."}))
        return 1
    carpeta = cache / "miniaturas"
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo = cache / "paletas.json"
    try:
        guardadas = json.loads(archivo.read_text())
    except (OSError, ValueError):
        guardadas = {}
    tipo = tipo_de_paleta()
    for fuente in fuentes:
        llave = f"{fuente}|{'dark' if oscuro else 'light'}|{tipo}"
        try:
            imagen = miniatura(fuente, carpeta)
            if llave not in guardadas:
                guardadas[llave] = paleta_de(imagen, oscuro, tipo)
                archivo.write_text(json.dumps(guardadas))
            r = {"clave": fuente, "miniatura": str(imagen), "paleta": guardadas[llave]}
        except Exception as e:                            # una fuente mala no detiene las demás
            r = {"clave": fuente, "error": f"{e.__class__.__name__}: {e}"[:200]}
        print(json.dumps(r), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
