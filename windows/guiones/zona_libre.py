#!/usr/bin/env python3
"""least_busy_region.py de end-4 (dónde poner el reloj) con numpy en vez de OpenCV: la zona del fondo con menos detalle."""
import argparse
import json

import numpy as np
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument("imagen")
for n, d in (("width", 300), ("height", 200), ("screen-width", 1920), ("screen-height", 1080), ("horizontal-padding", 50), ("vertical-padding", 50)):
    p.add_argument("--" + n, type=lambda v: int(float(v)), default=d)
p.add_argument("--busiest", action="store_true")
a = p.parse_args()
im = Image.open(a.imagen).convert("RGB")
k = max(a.screen_width / im.width, a.screen_height / im.height)
E = 4                                                       # se trabaja a un cuarto de tamaño
W, H = a.screen_width // E, a.screen_height // E
im = im.resize((max(W, round(im.width * k / E)), max(H, round(im.height * k / E))))
x, y = (im.width - W) // 2, (im.height - H) // 2
im = im.crop((x, y, x + W, y + H))
g = np.asarray(im.convert("L"), np.float64)
suma = lambda m: np.pad(m.cumsum(0).cumsum(1), ((1, 0), (1, 0)))               # noqa: E731
i1, i2 = suma(g), suma(g * g)
hp, vp = a.horizontal_padding // E, a.vertical_padding // E
w, h = max(1, min(a.width // E, W - 2 * hp)), max(1, min(a.height // E, H - 2 * vp))
caja = lambda i: i[h:, w:] - i[:-h, w:] - i[h:, :-w] + i[:-h, :-w]             # noqa: E731
n = w * h
v = (caja(i2) / n - (caja(i1) / n) ** 2)[vp:H - h - vp + 1, hp:W - w - hp + 1]
fy, fx = np.unravel_index(v.argmax() if a.busiest else v.argmin(), v.shape)
fx, fy = int(fx) + hp, int(fy) + vp
c = im.crop((fx, fy, fx + w, fy + h)).quantize(3)
dom = c.getpalette()[3 * max(c.getcolors())[1]:][:3]
print(json.dumps({"center_x": (fx + w / 2) * E, "center_y": (fy + h / 2) * E, "width": a.width, "height": a.height,
                  "variance": float(v.min()), "dominant_color": "#%02x%02x%02x" % tuple(dom)}))
