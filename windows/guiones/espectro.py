#!/usr/bin/env python3
"""cava para Windows: lee la misma configuración (barras, cuadros por segundo, rango) y escribe «n;n;…» por línea."""
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "apoyo"))
from captura import Captura  # noqa: E402


def main():
    t = Path(sys.argv[1]).read_text(encoding="utf-8")
    val = lambda k, d: int((re.search(rf"^\s*{k}\s*=\s*(\d+)", t, re.M) or [0, d])[1])      # noqa: E731
    barras, fps, tope, suave = val("bars", 50), val("framerate", 60), val("ascii_max_range", 1000), val("noise_reduction", 77) / 100
    fps = min(fps, 30)
    c, N = Captura(), 4096
    anillo, ventana = np.zeros(N, np.float32), np.hanning(N)
    f = np.geomspace(50, 10000, barras + 1) * N / c.hz
    a = np.maximum(1, f[:-1].astype(int))
    b = np.maximum(a + 1, f[1:].astype(int))
    peso = np.linspace(0.6, 2.2, barras)                    # los agudos traen menos energía
    va, pico, callado = np.zeros(barras), 1e-3, False
    while True:
        x = c.leer(1 / fps)
        anillo = np.concatenate((anillo, x))[-N:]
        e = np.sqrt(np.add.reduceat(np.abs(np.fft.rfft(anillo * ventana)) ** 2, np.column_stack((a, b)).ravel())[::2] / (b - a)) * peso
        pico = max(e.max(), pico * 0.995, 0.5)              # sensibilidad automática
        e = np.clip(e / pico, 0, 1)
        va = np.where(e > va, va + (e - va) * (1 - suave * 0.5), va * (0.72 + 0.2 * suave))
        v = (va * tope).astype(int)
        if not v.any():
            if callado:
                continue
            callado = True
        else:
            callado = False
        print(";".join(map(str, v)) + ";", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, LookupError, KeyboardInterrupt) as e:
        print("espectro:", e, file=sys.stderr)
