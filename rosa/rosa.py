#!/usr/bin/env python3
"""Color base rosado para el tema de end-4: toma el color principal del fondo (igual que end-4) y acerca su matiz
al rosa, conservando su intensidad y luminosidad. Así el tema sigue al fondo, pero siempre con tonos rosas o lilas.
Uso (con el venv de end-4): rosa.py IMAGEN  ->  #rrggbb"""
import sys

from PIL import Image
from materialyoucolor.hct import Hct
from materialyoucolor.quantize import QuantizeCelebi
from materialyoucolor.score.score import Score

ROSA = 350.0          # matiz objetivo (HCT): rosa
FUERZA = 0.75         # cuánto se acerca (0 = color del fondo, 1 = siempre el mismo rosa)
CROMA_MIN = 32.0      # fondos grises o apagados: dar un poco de color


def main(ruta):
    im = Image.open(ruta)
    if getattr(im, "is_animated", False):
        im.seek(1)
    im = im.convert("RGB")
    im.thumbnail((128, 128))
    color = Score.score(QuantizeCelebi(list(im.getdata()), 128))[0]
    hct = Hct.from_int(color)
    diferencia = (ROSA - hct.hue + 540) % 360 - 180          # camino corto en el círculo de matices
    if abs(diferencia) <= 40:                               # ya es rosa, lila o rojo frambuesa: casi igual
        tono = hct.hue + diferencia * 0.3
    else:
        tono = hct.hue + diferencia * FUERZA
    nuevo = Hct.from_hct(tono % 360, max(hct.chroma, CROMA_MIN), hct.tone)
    print("#%06x" % (nuevo.to_int() & 0xFFFFFF))


if __name__ == "__main__":
    main(sys.argv[1])
