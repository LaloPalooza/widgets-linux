#!/usr/bin/env python3
"""Prueba de rendimiento.py: el interruptor deja rules.lua igual que el instalador en el otro modo.
Uso: python3 comun/prueba_rendimiento.py RUTA/dots/.config   (clon limpio de end-4; no escribe ahí)"""
import itertools
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "comun"))
import parches  # noqa: E402
import rendimiento  # noqa: E402

REL = "hypr/custom/rules.lua"


def con_modo(modo, texto, modulos):
    parches.MODO = modo
    return parches.aplicar(REL, texto, modulos)


def main():
    cfg = Path(sys.argv[1])
    limpio = (cfg / REL).read_text() if (cfg / REL).exists() else ""
    assert rendimiento.reglas_capas("normal") == (setattr(parches, "MODO", "normal") or parches._reglas_capas())
    assert rendimiento.reglas_capas("optimizado") == (setattr(parches, "MODO", "optimizado") or parches._reglas_capas())
    tocan = [m for m, a in parches.MODULOS.items() if REL in a]
    n = 0
    for k in range(len(tocan) + 1):
        for combo in itertools.combinations(tocan, k):
            opt, nor = con_modo("optimizado", limpio, combo), con_modo("normal", limpio, combo)
            assert rendimiento.cambiar_reglas(opt, "normal") == nor, combo
            assert rendimiento.cambiar_reglas(nor, "optimizado") == opt, combo
            assert rendimiento.cambiar_reglas(opt, "optimizado") == opt, combo
            n += 1
    # De punta a punta, en una carpeta desechable (sin Hyprland: no llama a hyprctl)
    with tempfile.TemporaryDirectory() as d:
        reglas = Path(d) / REL
        reglas.parent.mkdir(parents=True)
        reglas.write_text(con_modo("optimizado", limpio, tocan))
        env = dict(os.environ, XDG_CONFIG_HOME=d)
        env.pop("HYPRLAND_INSTANCE_SIGNATURE", None)
        correr = lambda *a: subprocess.run([sys.executable, str(RAIZ / "comun/rendimiento.py"), *a], env=env,
                                           capture_output=True, text=True, check=True).stdout.strip()
        assert correr("estado") == "on"
        correr("off")
        assert correr("estado") == "off" and reglas.read_text() == con_modo("normal", limpio, tocan)
        assert (Path(d) / "lalo-widgets/modo").read_text() == "normal\n"
        correr("on")
        assert correr("estado") == "on" and reglas.read_text() == con_modo("optimizado", limpio, tocan)
    print(f"RENDIMIENTO OK ({n} combinaciones de módulos en rules.lua)")


if __name__ == "__main__":
    main()
