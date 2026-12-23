"""ventanas.sh y ventana.sh de la colección, y los dos interruptores (atajos y tipo de ventanas)."""
import re
from pathlib import Path

from . import ordenes

MODOS = {"clasicas": "normales de Windows", "mosaico": "mosaico", "desplazables": "desplazables"}


def carpeta():
    return Path(ordenes.ENTORNO["XDG_CONFIG_HOME"]) / "lalo-widgets"


def _lee(n, defecto):
    try:
        return (carpeta() / n).read_text(encoding="utf-8").strip() or defecto
    except OSError:
        return defecto


def orden(p, guion, args):
    a = args[0] if args else ""
    if guion == "ventanas.sh":
        if a == "alternar":
            m = list(MODOS)
            a = m[(m.index(_lee("ventanas", m[0])) + 1) % 3]
        if a not in MODOS:
            return 2
        (carpeta() / "ventanas").write_text(a, encoding="utf-8")
        p.avisar.emit("Windows", "", "Ventanas", "Modo " + MODOS[a], "", 3000)
        return 0
    if guion == "atajos.sh":
        if a not in ("windows", "linux"):
            return 2
        (carpeta() / "atajos").write_text(a, encoding="utf-8")
        p.avisar.emit("Windows", "", "Atajos", "Como en " + a.capitalize(), "", 3000)
        return 0
    if guion == "ventana.sh" and ordenes.WIN:
        from . import win
        h = int(re.sub("^0x", "", args[1]), 16) if len(args) > 1 else p.e.activa
        if h:
            {"cerrar": win.cerrar, "restaurar": win.activar, "minimizar": win.minimizar,
             "maximizar": lambda h: win.u32.ShowWindow(h, 9 if win.u32.IsZoomed(h) else 3)}.get(a, lambda h: None)(h)
        return 0
    return 2
