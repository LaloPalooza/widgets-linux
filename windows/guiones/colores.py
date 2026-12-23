#!/usr/bin/env python3
"""switchwall.sh de end-4 para Windows: cambia el fondo y genera colors.json con los mismos esquemas (materialyoucolor).

  colores.py [IMAGEN | --image IMAGEN] [--mode dark|light] [--type ESQUEMA] [--color HEX|clear] [--noswitch]"""
import json
import os
import re
import sys
from pathlib import Path

WIN = sys.platform == "win32"
CFG = Path(os.environ["XDG_CONFIG_HOME"]) / "illogical-impulse/config.json"
GEN = Path(os.environ["XDG_STATE_HOME"]) / "quickshell/user/generated"
VIDEO = (".mp4", ".webm", ".mkv", ".mov", ".gif")
sys.path.insert(0, str(Path(__file__).resolve().parent / "apoyo"))


def leer():
    try:
        return json.loads(CFG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def guardar(d):
    CFG.parent.mkdir(parents=True, exist_ok=True)
    t = CFG.with_name("config.json.nuevo")
    t.write_text(json.dumps(d, indent=4, ensure_ascii=False), encoding="utf-8")
    os.replace(t, CFG)


def opciones(a):
    o, i = {"noswitch": False}, 0
    while i < len(a):
        x = a[i]
        if x == "--noswitch":
            o["noswitch"] = True
        elif x in ("--mode", "--type", "--image", "--color"):
            if i + 1 < len(a) and not a[i + 1].startswith("--"):
                i += 1
                o[x[2:]] = a[i]
            elif x == "--color":
                o["color"] = ""
        elif not x.startswith("--"):
            o["image"] = x
        i += 1
    return o


def argb(ruta):
    import math
    from PIL import Image
    from materialyoucolor.quantize import QuantizeCelebi
    from materialyoucolor.score.score import Score
    im = Image.open(ruta).convert("RGB")
    k = math.sqrt(128 * 128 / (im.width * im.height))
    if k < 1:
        im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.Resampling.BICUBIC)
    return Score.score(QuantizeCelebi(list(im.getdata()), 128))[0]


def en_windows(ruta, oscuro):
    """Fondo y tema claro/oscuro de Windows, para que las apps combinen. nucleo/escritorio.py guardó antes cómo estaban."""
    import ctypes
    import winreg
    if ruta:
        ctypes.WinDLL("user32").SystemParametersInfoW(0x14, 0, str(Path(ruta).resolve()), 3)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
        for n in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, 0 if oscuro else 1)
    ctypes.WinDLL("user32").SendNotifyMessageW(0xFFFF, 0x1A, 0, "ImmersiveColorSet")


def main():
    o, d = opciones(sys.argv[1:]), leer()
    fondo, pal = d.setdefault("background", {}), d.setdefault("appearance", {}).setdefault("palette", {})
    cambio = False
    if o.get("image") and not o["noswitch"]:
        fondo["wallpaperPath"] = re.sub(r"^(?=[A-Za-z]:)", "/", str(o["image"]).replace("\\", "/"))      # «/C:/…»: así Qt lo entiende como dirección
        cambio = True
    if "color" in o:
        pal["accentColor"] = "" if o["color"] in ("", "clear") else "#" + o["color"].lstrip("#")
        cambio = True
    if cambio:
        guardar(d)
    GEN.mkdir(parents=True, exist_ok=True)
    f = GEN / "modo.txt"
    if o.get("mode"):
        f.write_text(o["mode"])
    oscuro = (f.read_text() if f.exists() else "dark") != "light"
    ruta = re.sub(r"^/(?=[A-Za-z]:)", "", fondo.get("wallpaperPath") or "")
    from paleta import clase_esquema, esquema_auto
    from materialyoucolor.dynamiccolor.material_dynamic_colors import MaterialDynamicColors as M
    from materialyoucolor.hct import Hct
    tipo = o.get("type") or pal.get("type") or "auto"
    acento = pal.get("accentColor") or ""
    es_imagen = ruta and Path(ruta).is_file() and not ruta.lower().endswith(VIDEO)
    if acento:
        n = 0xFF000000 | int(acento.lstrip("#")[:6], 16)
    elif es_imagen:
        n = argb(ruta)
    else:
        n = 0xFF6750A4
    if tipo == "auto":
        tipo = esquema_auto(ruta) if es_imagen else "scheme-tonal-spot"
    esquema = clase_esquema(tipo)(Hct.from_int(n), oscuro, 0.0)
    plantilla = Path(os.environ["XDG_CONFIG_HOME"]) / "matugen/templates/colors.json"
    colores = {}
    for k in json.loads(plantilla.read_text(encoding="utf-8")):
        camel = re.sub(r"_([a-z])", lambda m: m[1].upper(), k)
        c = getattr(M, camel, None)
        if c is None:
            continue
        r, g, b = c.get_hct(esquema).to_rgba()[:3]
        colores[k] = f"#{r:02x}{g:02x}{b:02x}"
    t = GEN / "colors.json.nuevo"
    t.write_text(json.dumps(colores, indent=2))
    os.replace(t, GEN / "colors.json")
    (GEN / "color.txt").write_text(f"#{n & 0xFFFFFF:06x}")
    if WIN and os.environ.get("LALO_SIN_TEMA") != "1":
        en_windows(ruta if es_imagen and cambio else "", oscuro)


if __name__ == "__main__":
    main()
