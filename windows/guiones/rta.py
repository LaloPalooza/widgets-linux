#!/usr/bin/env python3
"""rta.py para Windows: el mismo análisis que en Linux (se importa de ahí), leyendo el audio con WASAPI."""
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent / "apoyo"))
from captura import Captura  # noqa: E402

e = importlib.util.spec_from_file_location("rta_linux", Path(os.environ["XDG_CONFIG_HOME"]) / "lalo-widgets/rta.py")
R = importlib.util.module_from_spec(e)
e.loader.exec_module(R)


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in R.MODES else "basico"
    c = Captura()
    R.RATE = c.hz
    centros = R.CENTERS if modo == "basico" else R.FINE
    bandas = R.analyzer(centros, 2 ** (1 / 6) if modo == "basico" else 2 ** (1 / 24))
    anillo = np.zeros(R.LONG, np.float32)
    va, prom = np.full(len(centros), R.FLOOR), np.full(len(centros), 1e-9)
    pico, desde = va.copy(), np.zeros(len(centros))
    red = lambda v: [round(x, 1) for x in v.tolist()]       # noqa: E731
    while True:
        anillo = np.concatenate((anillo, c.leer(1 / R.FPS)))[-R.LONG:]
        p = np.nan_to_num(bandas(anillo), nan=0.0, posinf=1.0, neginf=0.0)
        nivel = R.db(p)
        if modo == "avanzado":
            prom = prom * 0.96 + p * 0.04
            print(json.dumps({"fine": red(nivel), "avg": red(R.db(prom))}), flush=True)
            continue
        va, ya = np.maximum(nivel, va - R.FALL), time.monotonic()
        sube = va >= pico
        pico = np.where(sube, va, np.where(ya - desde > R.HOLD, np.maximum(va, pico - R.PEAK_FALL), pico))
        desde = np.where(sube, ya, desde)
        print(json.dumps({"bands" if modo == "basico" else "fine": red(va), "peaks": red(pico)}), flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, LookupError) as x:
        print(json.dumps({"error": f"No se pudo leer el audio de salida: {x}"}), flush=True)
    except KeyboardInterrupt:
        pass
