#!/usr/bin/env python3
"""eq.py para Windows. Windows no deja filtrar el audio de todas las apps sin un controlador, así que se usa
Equalizer APO (gratis, lo instala Lalo): aquí solo se escribe su archivo lalo.txt y se añade una línea Include."""
import importlib.util
import json
import math
import os
import sys
import winreg
from pathlib import Path

e = importlib.util.spec_from_file_location("eq_linux", Path(os.environ["XDG_CONFIG_HOME"]) / "lalo-widgets/eq.py")
E = importlib.util.module_from_spec(e)
e.loader.exec_module(E)
TIPO = {"peaking": "PK", "lowshelf": "LSC", "highshelf": "HSC", "lowpass": "LPQ", "highpass": "HPQ", "notch": "NO", "bandpass": "BP"}
FALTA = "Falta Equalizer APO (equalizerapo.com): sin él Windows no permite ecualizar todo el audio"


def carpeta():
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\EqualizerAPO", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            return Path(winreg.QueryValueEx(k, "ConfigPath")[0])
    except OSError:
        return None


def texto(s):
    pre = float(E.controls(s, False).get("pre_l:Mult", 1) or 1)
    r = ["# Generado por la colección de widgets de Lalo", f"Preamp: {20 * math.log10(max(pre, 1e-4)):.2f} dB"]
    for i, (t, f, q, g) in enumerate(E.filtros(s), 1):
        if t in ("peaking", "lowshelf", "highshelf") and abs(g) < 0.05:
            continue
        gan = f" Gain {g:.2f} dB" if t in ("peaking", "lowshelf", "highshelf") else ""
        r.append(f"Filter {i}: ON {TIPO[t]} Fc {f:g} Hz{gan} Q {q:g}")
    return "\n".join(r) + "\n"


def main(a):
    que, c = a[0] if a else "", carpeta()
    if que == "status":
        print(json.dumps({"comp": False}))
        return 0
    s = E.clean(json.loads(a[a.index("--json") + 1])) if "--json" in a else E.load()
    E.save(s)
    print(json.dumps({"comp": False}))
    if not c:
        print(FALTA, file=sys.stderr)
        return 1
    if s["power"] and s["on"]:
        (c / "lalo.txt").write_text(texto(s), encoding="utf-8")
    else:
        (c / "lalo.txt").write_text("# apagado\n", encoding="utf-8")
    m = c / "config.txt"
    t = m.read_text(encoding="utf-8", errors="replace") if m.exists() else ""
    if "Include: lalo.txt" not in t:
        m.write_text(t.rstrip("\n") + "\nInclude: lalo.txt\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
