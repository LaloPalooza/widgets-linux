"""Cambios a end-4 de toda la colección. Cada línea lleva marca para poder quitarla."""
import re
from pathlib import Path

MARK = "// lalo"
OFF = "// lalo-off "          # línea original desactivada
LUA_MARK = "-- lalo"


def _find(text, anchor):
    found = re.search(anchor, text, re.M)
    if not found:
        raise ValueError(f"No encontré el punto de inserción: {anchor}")
    return found


def _insert(text, anchor, block, before=True):
    found = _find(text, anchor)
    indent = found.groupdict().get("indent") or ""
    lines = "".join(f"{indent}{line} {MARK}\n" for line in block)
    pos = found.start() if before else found.end() + 1
    return text[:pos] + lines + text[pos:]


def _swap(text, pattern, replacement, every=False):
    """Cambia solo la expresión dentro de su línea (conserva lo que otros hayan añadido).
    every=True cambia todas las líneas que coincidan; si no, solo la primera."""
    def change(found):
        line = found["line"]
        changed = re.sub(pattern, lambda _: replacement, line)
        return f"{found['indent']}{OFF}{line}\n{found['indent']}{changed} {MARK}"
    text, count = re.subn(rf"^(?P<indent>[ \t]*)(?!// lalo)(?P<line>.*{pattern}.*)$", change, text,
                          count=0 if every else 1, flags=re.M)
    if not count:
        raise ValueError(f"No encontré qué cambiar: {pattern}")
    return text


def _lalo(text):
    return _insert(text, r"^import ", ["import qs.modules.ii.lalo"])


SERVICES = r"^import qs\.services$"
# Expresiones de color de end-4
CAPA0_BARRA = r"Appearance\.colors\.colLayer0(?= : )"
FONDO0 = r"(?<![\w.])color: Appearance\.colors\.colLayer0\b"
FONDO1 = r"(?<![\w.])color: Appearance\.colors\.colLayer1\b"
EN_BARRA = "Cristal.enBarra(Appearance.colors.colLayer0)"


def barra(text):
    """Iconos de ecualizador y ajustes, y transparencia de la barra horizontal."""
    if MARK in text:
        return text
    text = _insert(text, SERVICES, ["import qs.modules.ii.ecualizador", "import qs.modules.ii.ajustes"], before=False)
    text = _lalo(text)
    text = _swap(text, r"active: Config\.options\.bar\.showBackground && .*floatStyleShadow", "active: false")
    text = _swap(text, CAPA0_BARRA, EN_BARRA, every=True)
    # Ecualizador a la izquierda de los indicadores de CPU/memoria (grupo central izquierdo)
    text = _insert(text, r"^(?P<indent>[ \t]*)Resources \{$", ["BarEq { Layout.alignment: Qt.AlignVCenter }"])
    return _insert(text, r"^(?P<indent>[ \t]*)SysTray \{$", ["BarAjustes { Layout.alignment: Qt.AlignVCenter }"])


def barra_esquinas(text):
    if MARK in text:
        return text
    return _swap(_lalo(text), CAPA0_BARRA, EN_BARRA, every=True)


def barra_grupos(text):
    if MARK in text:
        return text
    return _swap(_lalo(text), r'(?<="transparent" : )Appearance\.colors\.colLayer1\b',
                 "Cristal.recuadroBarra(Appearance.colors.colLayer1)")


def _recuadros_derecha(text):
    return _swap(text, FONDO1, "color: Cristal.recuadroDerecha(Appearance.colors.colLayer1)", every=True)


def derecha(text):
    """Barra lateral derecha: fondo, recuadros y sin sombra."""
    if MARK in text:
        return text
    text = _swap(_lalo(text), FONDO0, "color: Cristal.enDerecha(Appearance.colors.colLayer0)")
    text = _insert(text, r"^(?P<indent>[ \t]*)target: sidebarRightBackground$", ["visible: false"])
    return _recuadros_derecha(text)


def derecha_recuadros(text):
    if MARK in text:
        return text
    return _recuadros_derecha(_lalo(text))


def popups(text):
    """StyledPopup.qml completo por la versión líquida; el original queda comentado."""
    if MARK in text:
        return text
    new = (Path(__file__).parent / "barra/StyledPopup.qml").read_text()
    off = "".join(OFF + line for line in text.splitlines(True))
    if not off.endswith("\n"):
        raise ValueError("StyledPopup.qml no termina en salto de línea")
    return off + "".join(f"{line} {MARK}\n" for line in new.splitlines())


def menu_bandeja(text):
    """Menú de clic derecho de la bandeja con fondo líquido (barra horizontal)."""
    if MARK in text:
        return text
    text = _insert(_lalo(text), r"^(?P<indent>[ \t]*)target: popupBackground$", ["visible: Config.options.bar.vertical"])
    text = _swap(text, FONDO0, 'color: Config.options.bar.vertical ? Appearance.colors.colLayer0 : "transparent"')
    text = _swap(text, r"border\.width: 1\b", "border.width: Config.options.bar.vertical ? 1 : 0")
    return _insert(text, r"^(?P<indent>[ \t]*)Rectangle \{\n[ \t]*id: popupBackground$",
                   ["LiquidDrop { target: popupBackground; neck: root.padding; visible: !Config.options.bar.vertical }"])


def cancion(text):
    if MARK in text:
        return text
    text = _insert(text, SERVICES, ["import qs.modules.ii.multimedia"], before=False)
    return _insert(text, r"^(?P<indent>    )MouseArea \{$", ["MediaHover { anchors.fill: parent }"])


def familia(text):
    if MARK in text:
        return text
    # Sin widgets de escritorio propios (anulado por Lalo): solo la barra de sistema y el menú multimedia
    text = _insert(text, r"^import qs\.modules\.ii\.dock$",
                   [f"import qs.modules.ii.{m}" for m in ("multimedia", "sistema", "ecualizador")], before=False)
    text = _insert(text, r"^(?P<indent>[ \t]*)PanelLoader \{ component: Background \{\} \}$",
                   ["PanelLoader { component: BarraSistema {} }", "PanelLoader { component: RtaVentana {} }"])
    # Sustituir el menú multimedia original
    old = _find(text, r"^(?P<indent>[ \t]*)(?P<line>PanelLoader \{ component: MediaControls \{\} \})$")
    new = (f"{old['indent']}{OFF}{old['line']}\n"
           f"{old['indent']}PanelLoader {{ component: MediaMenu {{}} }} {MARK}")
    return text[:old.start()] + new + text[old.end():]


def lateral(text):
    """La pestaña de IA (Intelligence) de la barra lateral pasa a ser la terminal."""
    if MARK in text:
        return text
    text = _lalo(_insert(text, SERVICES, ["import qs.modules.ii.terminal"], before=False))
    text = _swap(text, r'\.\.\.\(root\.aiChatEnabled \? \[\{[^\]]*"neurology"[^\]]*\] : \[\]\)',
                 '{"icon": "terminal", "name": "Terminal"}')
    # Sin el fondo sólido de end-4 detrás de la terminal; las otras pestañas siguen el deslizador
    text = _swap(text, r"color: Appearance\.colors\.colLayer1\b",
                 'color: swipeView.currentItem?.glass ? "transparent" : Cristal.recuadroIzquierda(Appearance.colors.colLayer1)')
    text = _swap(text, r"\.\.\.\(root\.aiChatEnabled \? \[aiChat\.createObject\(\)\] : \[\]\)",
                 "terminalTab.createObject()")
    return _insert(text, r"^(?P<indent>[ \t]*)Component \{\n[ \t]*id: aiChat$",
                   ["Component { id: terminalTab; TerminalPanel {} }"])


def lateral_fondo(text):
    """Barra lateral izquierda translúcida (SidebarLeft.qml), sin sombra opaca detrás."""
    if MARK in text:
        return text
    text = _swap(_lalo(text), FONDO0, "color: Cristal.fondoIzquierda")
    text = _swap(text, r"border\.color: Appearance\.colors\.colLayer0Border\b", "border.color: Cristal.borde")
    return _insert(text, r"^(?P<indent>[ \t]*)target: sidebarLeftBackground$", ["visible: false"])


# end-4 ignora alfas menores a 0.79: con 0.05 todo lo translúcido se desenfoca
BASE = [("blur", "true"), ("ignore_alpha", "0.05")]
REGLAS = [("lalo-.*", BASE + [("xray", "false"), ("no_anim", "true")]),
          ("sidebarLeft", BASE + [("xray", "false")]),
          ("sidebarRight", BASE + [("xray", "false")]),
          ("bar", BASE), ("verticalBar", BASE)]


def reglas(text):
    """Desenfoque de las capas translúcidas (~/.config/hypr/custom/rules.lua)."""
    if LUA_MARK in text:
        return text
    if text and not text.endswith("\n"):
        text += "\n"
    return text + "".join(
        f'hl.layer_rule({{ match = {{ namespace = "quickshell:{ns}" }}, {k} = {v} }}) {LUA_MARK}\n'
        for ns, rules in REGLAS for k, v in rules) + (
        # Ventana del analizador (RTA): flotante y centrada
        f'hl.window_rule({{ match = {{ title = "^(Analizador RTA)$" }}, float = true }}) {LUA_MARK}\n'
        f'hl.window_rule({{ match = {{ title = "^(Analizador RTA)$" }}, center = true }}) {LUA_MARK}\n')


def ventanas(text):
    """Carga el modo de ventanas al final de ~/.config/hypr/custom/keybinds.lua."""
    if "custom.lalo-ventanas" in text:
        return text
    if text and not text.endswith("\n"):
        text += "\n"
    return text + ('do local ok, e = pcall(require, "custom.lalo-ventanas"); if not ok then '
                   'hl.exec_cmd("notify-send Ventanas \'No se pudo cargar el modo de ventanas\'"); '
                   f'print(e) end end {LUA_MARK}\n')


def quitar(text):
    kept = "".join(l for l in text.splitlines(True) if not l.rstrip().endswith((MARK, LUA_MARK)))
    return kept.replace(OFF, "")


# Rutas relativas a ~/.config
_II = "quickshell/ii/modules/ii/"
ARCHIVOS = {_II + "bar/BarContent.qml": barra,
            _II + "bar/Bar.qml": barra_esquinas,
            _II + "bar/BarGroup.qml": barra_grupos,
            _II + "bar/Media.qml": cancion,
            _II + "bar/StyledPopup.qml": popups,
            _II + "bar/SysTrayMenu.qml": menu_bandeja,
            "quickshell/ii/panelFamilies/IllogicalImpulseFamily.qml": familia,
            _II + "sidebarLeft/SidebarLeftContent.qml": lateral,
            _II + "sidebarLeft/SidebarLeft.qml": lateral_fondo,
            _II + "sidebarRight/SidebarRightContent.qml": derecha,
            _II + "sidebarRight/BottomWidgetGroup.qml": derecha_recuadros,
            _II + "sidebarRight/CenterWidgetGroup.qml": derecha_recuadros,
            _II + "sidebarRight/QuickSliders.qml": derecha_recuadros,
            _II + "sidebarRight/quickToggles/AbstractQuickPanel.qml": derecha_recuadros,
            _II + "sidebarRight/quickToggles/ClassicQuickPanel.qml": derecha_recuadros,
            "hypr/custom/rules.lua": reglas,
            "hypr/custom/keybinds.lua": ventanas}
