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


# Lo que muestra la hoja de atajos (Win+/): (modificadores, tecla, «Grupo: qué hace»). S = Win, C = Ctrl, A = Alt, M = Mayús
SIEMPRE = [("SCA", "V", "Widgets: Cambiar tipo de ventanas"), ("SCA", "Q", "Widgets: Cerrar y volver a Windows")]
LINUX = [
    ("S", "Super_L", "Panel: Buscar"), ("S", "Z", "Panel: Menú de apps"), ("S", "Tab", "Panel: Escritorios"), ("S", "V", "Panel: Portapapeles"),
    ("S", "Period", "Panel: Emojis"), ("S", "A", "Panel: Barra izquierda"), ("S", "N", "Panel: Barra derecha"), ("S", "M", "Panel: Multimedia"),
    ("S", "K", "Panel: Teclado en pantalla"), ("S", "G", "Panel: Capa de widgets"), ("S", "J", "Panel: Mostrar u ocultar la barra"),
    ("S", "Slash", "Panel: Esta hoja"), ("SC", "T", "Panel: Elegir fondo"), ("SCM", "D", "Panel: Claro u oscuro"), ("SA", "P", "Panel: Spotify"),
    ("SM", "S", "Pantalla: Recorte"), ("SM", "X", "Pantalla: Copiar texto"), ("SM", "C", "Pantalla: Color"), ("SM", "R", "Pantalla: Grabar"),
    ("SM", "N", "Música: Siguiente"), ("SM", "B", "Música: Anterior"), ("SM", "P", "Música: Reproducir o pausar"), ("SM", "M", "Música: Silenciar"),
    ("S", "←↑→↓", "Ventana: Ir a otra"), ("SM", "←↑→↓", "Ventana: Mover"), ("S", "Q", "Ventana: Cerrar"), ("S", "D", "Ventana: Maximizar"),
    ("S", "F", "Ventana: Pantalla completa"), ("S", "P", "Ventana: Fijar encima"), ("SA", "Space", "Ventana: Soltar del acomodo"),
    ("S", "Semicolon", "Ventana: Más angosta"), ("S", "Apostrophe", "Ventana: Más ancha"), ("SA", "↑↓", "Ventana: Anchos fijos"),
    ("S", "1…0", "Escritorio: Ir a uno"), ("SA", "1…0", "Escritorio: Enviar ventana"), ("SC", "←→", "Escritorio: Anterior o siguiente"),
    ("S", "Return", "Apps: Terminal"), ("S", "E", "Apps: Archivos"), ("S", "W", "Apps: Navegador"), ("S", "C", "Apps: Editor"),
    ("S", "X", "Apps: Bloc de notas"), ("S", "I", "Apps: Ajustes"), ("SC", "V", "Apps: Mezclador")]
WINDOWS = [
    ("S", "Super_L", "Windows: Menú Inicio"), ("S", "E", "Windows: Archivos"), ("S", "I", "Windows: Configuración"), ("S", "V", "Windows: Portapapeles"),
    ("S", "Period", "Windows: Emojis"), ("SM", "S", "Windows: Recorte"), ("S", "L", "Windows: Bloquear"), ("S", "Tab", "Windows: Vista de tareas"),
    ("S", "←↑→↓", "Ventana: Acomodar"), ("A", "Tab", "Ventana: Cambiar"), ("A", "F4", "Ventana: Cerrar"), ("S", "D", "Ventana: Ver el escritorio"),
    ("SC", "D", "Escritorio: Nuevo"), ("SC", "←→", "Escritorio: Anterior o siguiente"), ("SC", "F4", "Escritorio: Cerrar")]


def chuleta():
    peso = {"S": 64, "C": 4, "A": 8, "M": 1}
    lista = SIEMPRE + (LINUX if _lee("atajos", "windows") == "linux" else WINDOWS)
    return [{"modmask": sum(peso[x] for x in m), "key": k, "description": d, "dispatcher": "", "arg": "", "mouse": False, "release": False}
            for m, k, d in lista]
