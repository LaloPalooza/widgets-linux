"""Cambios a end-4 de toda la colección. Cada línea lleva marca para poder quitarla."""
import re
from pathlib import Path

MARK = "// lalo"
OFF = "// lalo-off "          # línea original desactivada
LUA_MARK = "-- lalo"
SH_MARK = "# lalo"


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
    text, count = re.subn(rf"^(?P<indent>[ \t]*)(?![ \t])(?!// lalo)(?P<line>.*{pattern}.*)$", change, text,
                          count=0 if every else 1, flags=re.M)
    if not count:
        raise ValueError(f"No encontré qué cambiar: {pattern}")
    return text


def _lalo(text):
    if re.search(r"^import qs\.modules\.ii\.lalo\b", text, re.M):
        return text
    return _insert(text, r"^import ", ["import qs.modules.ii.lalo"])


SERVICES = r"^import qs\.services$"
# Expresiones de color de end-4
CAPA0_BARRA = r"Appearance\.colors\.colLayer0(?= : )"
# Fondo desenfocado prerenderizado bajo el color translúcido del panel (z -1: queda detrás del color y del borde)
VIDRIO = "Vidrio { z: -1; anchors.fill: parent; radius: parent.radius; bajoBarra: true"
FONDO0 = r"(?<![\w.])color: Appearance\.colors\.colLayer0\b"
FONDO1 = r"(?<![\w.])color: Appearance\.colors\.colLayer1\b"
EN_BARRA = "Cristal.enBarra(Appearance.colors.colLayer0)"


def barra(text):
    """Icono de ajustes y transparencia de la barra horizontal (apariencia)."""
    text = _insert(text, SERVICES, ["import qs.modules.ii.ajustes"], before=False)
    text = _lalo(text)
    text = _swap(text, r"active: Config\.options\.bar\.showBackground && .*floatStyleShadow", "active: false")
    text = _swap(text, CAPA0_BARRA, EN_BARRA, every=True)
    return _insert(text, r"^(?P<indent>[ \t]*)SysTray \{$", ["BarAjustes { Layout.alignment: Qt.AlignVCenter }"])


def barra_eq(text):
    """Icono del ecualizador a la izquierda de los indicadores de CPU/memoria (grupo central izquierdo)."""
    text = _insert(text, SERVICES, ["import qs.modules.ii.ecualizador"], before=False)
    return _insert(text, r"^(?P<indent>[ \t]*)Resources \{$", ["BarEq { Layout.alignment: Qt.AlignVCenter }"])


def barra_fotos(text):
    """Icono del gestor de fotos junto al de ajustes (antes de la bandeja)."""
    text = _insert(text, SERVICES, ["import qs.modules.ii.fotos"], before=False)
    return _insert(text, r"^(?P<indent>[ \t]*)SysTray \{$", ["BarFotos { Layout.alignment: Qt.AlignVCenter }"])


def barra_actualizador(text):
    """Icono del actualizador junto al de ajustes (antes de la bandeja)."""
    text = _insert(text, SERVICES, ["import qs.modules.ii.actualizador"], before=False)
    return _insert(text, r"^(?P<indent>[ \t]*)SysTray \{$", ["BarActualizador { Layout.alignment: Qt.AlignVCenter }"])


def barra_luna(text):
    """Icono de Luna (asistente) antes de la bandeja."""
    text = _insert(text, SERVICES, ["import qs.modules.ii.asistente"], before=False)
    return _insert(text, r"^(?P<indent>[ \t]*)SysTray \{$", ["BarLuna { Layout.alignment: Qt.AlignVCenter }"])


def barra_pozol(text):
    """Globo de PozolPhone cerca del centro (grupo central izquierdo, antes de CPU/memoria): el desplegable no choca
    con los bordes de la pantalla."""
    text = _insert(text, SERVICES, ["import qs.modules.ii.pozolphone"], before=False)
    return _insert(text, r"^(?P<indent>[ \t]*)Resources \{$", ["BarPozol { Layout.alignment: Qt.AlignVCenter }"])


def barra_spotify(text):
    """Icono de Spotify justo antes del de música (grupo central izquierdo)."""
    text = _insert(text, SERVICES, ["import qs.modules.ii.spotify"], before=False)
    text = _insert(text, r"^(?P<indent>[ \t]*)Media \{$", ["BarSpotify { Layout.alignment: Qt.AlignVCenter }"])
    # Reproductor de la barra más ancho: el grupo de recursos + música gana el ancho de Ajustes → Spotify (deslizador;
    # 120 px por omisión). Media tiene fillWidth, así que todo va al nombre de la canción.
    return _ancho_media(text)


def _ancho_media(text):
    m = _find(text, r"id: leftCenterGroup\n(?:.*\n){0,3}?(?P<indent>[ \t]*)(?P<line>implicitWidth: root\.centerSideModuleWidth)$")
    nueva = f"{m['indent']}{OFF}{m['line']}\n{m['indent']}implicitWidth: root.centerSideModuleWidth + SpotifyState.anchoReproductor {MARK}"
    return text[:m.start('indent')] + nueva + text[m.end():]


def spotify_atajo(text):
    """Super+Alt+P abre el desplegable de Spotify (~/.config/hypr/custom/keybinds.lua)."""
    return _al_final(text, ['hl.bind("SUPER + ALT + P", hl.dsp.exec_cmd("qs -c ii ipc call spotify toggle"), '
                            '{ description = "Spotify: fila y playlists" })'])


def pozol_atajo(text):
    """Super+Alt+V abre el historial del portapapeles de PozolPhone (~/.config/hypr/custom/keybinds.lua)."""
    return _al_final(text, ['hl.bind("SUPER + ALT + V", hl.dsp.exec_cmd("qs -c ii ipc call pozolphone portapapeles"), '
                            '{ description = "Portapapeles (PozolPhone)" })'])


def luna_atajo(text):
    """Super+Alt+L abre el panel de Luna (~/.config/hypr/custom/keybinds.lua)."""
    return _al_final(text, ['hl.bind("SUPER + ALT + L", hl.dsp.exec_cmd("qs -c ii ipc call luna toggle"), '
                            '{ description = "Luna (asistente)" })'])


def barra_esquinas(text):
    return _swap(_lalo(text), CAPA0_BARRA, EN_BARRA, every=True)


def barra_grupos(text):
    return _swap(_lalo(text), r'(?<="transparent" : )Appearance\.colors\.colLayer1\b',
                 "Cristal.recuadroBarra(Appearance.colors.colLayer1)")


def _recuadros_derecha(text):
    return _swap(text, FONDO1, "color: Cristal.recuadroDerecha(Appearance.colors.colLayer1)", every=True)


def derecha(text):
    """Barra lateral derecha: fondo, recuadros y sin sombra."""
    text = _swap(_lalo(text), FONDO0, "color: Cristal.enDerecha(Appearance.colors.colLayer0)")
    text = _insert(text, r"^(?P<indent>[ \t]*)color: Cristal\.enDerecha\(", [VIDRIO + "; derecha: true }"])
    text = _insert(text, r"^(?P<indent>[ \t]*)target: sidebarRightBackground$", ["visible: false"])
    return _recuadros_derecha(text)


def derecha_recuadros(text):
    return _recuadros_derecha(_lalo(text))


def popups(text):
    """StyledPopup.qml completo por la versión líquida; el original queda comentado."""
    new = (Path(__file__).parent / "barra/StyledPopup.qml").read_text()
    off = "".join(OFF + line for line in text.splitlines(True))
    if not off.endswith("\n"):
        raise ValueError("StyledPopup.qml no termina en salto de línea")
    return off + "".join(f"{line} {MARK}\n" for line in new.splitlines())


def menu_bandeja(text):
    """Menú de clic derecho de la bandeja con fondo líquido (barra horizontal)."""
    text = _insert(_lalo(text), r"^(?P<indent>[ \t]*)target: popupBackground$", ["visible: Config.options.bar.vertical"])
    text = _swap(text, FONDO0, 'color: Config.options.bar.vertical ? Appearance.colors.colLayer0 : "transparent"')
    text = _swap(text, r"border\.width: 1\b", "border.width: Config.options.bar.vertical ? 1 : 0")
    return _insert(text, r"^(?P<indent>[ \t]*)Rectangle \{\n[ \t]*id: popupBackground$",
                   ["LiquidDrop { target: popupBackground; neck: root.padding; visible: !Config.options.bar.vertical }"])


def cancion(text):
    text = _insert(text, SERVICES, ["import qs.modules.ii.multimedia"], before=False)
    return _insert(text, r"^(?P<indent>    )MouseArea \{$", ["MediaHover { anchors.fill: parent }"])


# Familia de paneles de end-4. Sin widgets de escritorio propios (anulado por Lalo).
FAMILIA_IMPORT = r"^import qs\.modules\.ii\.dock$"
FAMILIA_FONDO = r"^(?P<indent>[ \t]*)PanelLoader \{ component: Background \{\} \}$"


def familia_sistema(text):
    text = _insert(text, FAMILIA_IMPORT, ["import qs.modules.ii.sistema"], before=False)
    return _insert(text, FAMILIA_FONDO, ["PanelLoader { component: BarraSistema {} }"])


def familia_multimedia(text):
    """Sustituye el menú multimedia original."""
    text = _insert(text, FAMILIA_IMPORT, ["import qs.modules.ii.multimedia"], before=False)
    old = _find(text, r"^(?P<indent>[ \t]*)(?P<line>PanelLoader \{ component: MediaControls \{\} \})$")
    new = (f"{old['indent']}{OFF}{old['line']}\n"
           f"{old['indent']}PanelLoader {{ component: MediaMenu {{}} }} {MARK}")
    return text[:old.start()] + new + text[old.end():]


def familia_eq(text):
    """Ventana del analizador RTA (flotante o siempre al frente)."""
    text = _insert(text, FAMILIA_IMPORT, ["import qs.modules.ii.ecualizador"], before=False)
    return _insert(text, FAMILIA_FONDO, ["PanelLoader { component: RtaVentana {} }"])


def familia_fotos(text):
    """Widget de fotos en el escritorio (excepción autorizada por Lalo)."""
    text = _insert(text, FAMILIA_IMPORT, ["import qs.modules.ii.fotos"], before=False)
    return _insert(text, FAMILIA_FONDO, ["PanelLoader { component: FotosEscritorio {} }"])


def familia_lateral(text):
    """Dock de herramientas en la orilla derecha."""
    text = _insert(text, FAMILIA_IMPORT, ["import qs.modules.ii.lateral"], before=False)
    return _insert(text, FAMILIA_FONDO, ["PanelLoader { component: Lateral {} }"])


def familia_mascota(text):
    """Ajolote que cuelga bajo el centro de la barra (su panel gotea desde la barra)."""
    text = _insert(text, FAMILIA_IMPORT, ["import qs.modules.ii.mascota"], before=False)
    return _insert(text, FAMILIA_FONDO, ["PanelLoader { component: Mascota {} }"])


def familia_menu(text):
    """Menú de apps estilo Windows 11 (centrado)."""
    text = _insert(text, FAMILIA_IMPORT, ["import qs.modules.ii.menu"], before=False)
    return _insert(text, FAMILIA_FONDO, ["PanelLoader { component: MenuApps {} }"])


def barra_menu(text):
    """Botón de apps en la barra, junto al botón de la barra lateral izquierda."""
    text = _insert(text, SERVICES, ["import qs.modules.ii.menu"], before=False)
    return _insert(text, r"^(?P<indent>[ \t]*)ActiveWindow \{$",
                   ["BotonMenu { Layout.alignment: Qt.AlignVCenter; Layout.leftMargin: 4 }"])


def menu_atajo(text):
    """Super+Z abre el menú de apps (~/.config/hypr/custom/keybinds.lua)."""
    return _al_final(text, ['hl.bind("SUPER + Z", hl.dsp.exec_cmd("qs -c ii ipc call menuApps toggle"), '
                            '{ description = "Menú de apps" })'])


def familia_ola(text):
    """Ola que cuelga de la barra y se mueve con el audio."""
    text = _insert(text, FAMILIA_IMPORT, ["import qs.modules.ii.ola"], before=False)
    return _insert(text, FAMILIA_FONDO, ["PanelLoader { component: OlaBarra {} }"])


def familia_fondos(text):
    """Ventana del selector de fondos (se abre con qs -c ii ipc call fondos toggle)."""
    text = _insert(text, FAMILIA_IMPORT, ["import qs.modules.ii.fondos"], before=False)
    return _insert(text, FAMILIA_FONDO, ["PanelLoader { component: FondosVentana {} }"])


def lateral(text):
    """La pestaña de IA (Intelligence) de la barra lateral pasa a ser Noticias (espectáculos y belleza)."""
    text = _lalo(_insert(text, SERVICES, ["import qs.modules.ii.noticias"], before=False))
    text = _swap(text, r'\.\.\.\(root\.aiChatEnabled \? \[\{[^\]]*"neurology"[^\]]*\] : \[\]\)',
                 '{"icon": "favorite", "name": "Noticias"}')
    text = _swap(text, r"\.\.\.\(root\.aiChatEnabled \? \[aiChat\.createObject\(\)\] : \[\]\)",
                 "noticiasTab.createObject()")
    return _insert(text, r"^(?P<indent>[ \t]*)Component \{\n[ \t]*id: aiChat$",
                   ["Component { id: noticiasTab; NoticiasPanel {} }"])


def lateral_terminal(text):
    """Pestaña Terminal: ocupa el lugar de la IA; si Noticias ya lo tomó, va justo después de Noticias."""
    text = _lalo(_insert(text, SERVICES, ["import qs.modules.ii.terminal"], before=False))
    if '"name": "Noticias"' not in text:
        text = _swap(text, r'\.\.\.\(root\.aiChatEnabled \? \[\{[^\]]*"neurology"[^\]]*\] : \[\]\)',
                     '{"icon": "terminal", "name": "Terminal"}')
        text = _swap(text, r"\.\.\.\(root\.aiChatEnabled \? \[aiChat\.createObject\(\)\] : \[\]\)",
                     "terminalTab.createObject()")
    else:
        text = _insert(text, r'^(?P<indent>[ \t]*)\{"icon": "favorite", "name": "Noticias"\}.*$',
                       ['{"icon": "terminal", "name": "Terminal"},'], before=False)
        text = _insert(text, r"^(?P<indent>[ \t]*)noticiasTab\.createObject\(\).*$", ["terminalTab.createObject(),"], before=False)
    # Sin el fondo sólido de end-4 detrás de la terminal; las otras pestañas siguen el deslizador
    text = _swap(text, r"color: Appearance\.colors\.colLayer1\b",
                 'color: swipeView.currentItem?.glass ? "transparent" : Cristal.recuadroIzquierda(Appearance.colors.colLayer1)')
    return _insert(text, r"^(?P<indent>[ \t]*)Component \{\n[ \t]*id: aiChat$",
                   ["Component { id: terminalTab; TerminalPanel {} }"])


def lateral_tareas(text):
    """Pestaña "Tareas" (administrador de tareas) junto a la terminal y al monitor, antes del traductor."""
    text = _insert(text, SERVICES, ["import qs.modules.ii.tareas"], before=False)
    text = _insert(text, r'^(?P<indent>[ \t]*)\.\.\.\(root\.translatorEnabled \? \[\{"icon"',
                   ['{"icon": "browse_activity", "name": "Tareas"},'])
    text = _insert(text, r"^(?P<indent>[ \t]*)\.\.\.\(root\.translatorEnabled \? \[translator\.createObject\(\)\]",
                   ["tareasTab.createObject(),"])
    # Si las pestañas no caben (p. ej. con "Monitor de temperatura"), la barra lateral solo recibe clics dentro de su
    # fondo y el contenido quedaba fuera: entonces solo la pestaña activa muestra su nombre, las demás solo el icono.
    text = _swap(text, r"tabButtonList: root\.tabButtonList\b", "tabButtonList: root.pestanasVisibles")
    text = _insert(text, r"^(?P<indent>[ \t]*)property int tabCount: swipeView\.count$", [
        "ToolbarTabBar { id: medidaPestanas; visible: false; tabButtonList: root.tabButtonList }",
        "readonly property bool pestanasCompactas: medidaPestanas.implicitWidth > root.width - 2 * root.sidebarPadding - 32",
        "readonly property var pestanasVisibles: pestanasCompactas ? root.tabButtonList.map((t, i) => "
        "i === swipeView.currentIndex ? t : ({\"icon\": t.icon, \"name\": \"\"})) : root.tabButtonList"])
    return _insert(text, r"^(?P<indent>[ \t]*)Component \{\n[ \t]*id: aiChat$",
                   ["Component { id: tareasTab; TareasPanel {} }"])


def lateral_fondo(text):
    """Barra lateral izquierda translúcida (SidebarLeft.qml), sin sombra opaca detrás."""
    text = _swap(_lalo(text), FONDO0, "color: Cristal.fondoIzquierda")
    # Hermano detrás del fondo: el fondo cambia sus "children" al mover el contenido de la barra
    text = _insert(text, r"^(?P<indent>[ \t]*)Rectangle \{\n[ \t]*id: sidebarLeftBackground$",
                   ["Vidrio { anchors.fill: sidebarLeftBackground; radius: sidebarLeftBackground.radius; bajoBarra: true }"])
    text = _swap(text, r"border\.color: Appearance\.colors\.colLayer0Border\b", "border.color: Cristal.borde")
    return _insert(text, r"^(?P<indent>[ \t]*)target: sidebarLeftBackground$", ["visible: false"])


# Modo (lo fija el instalador): "optimizado" = sin desenfoque en vivo de Hyprland (cuesta GPU en cada cuadro), los
# paneles usan Vidrio (imagen prerenderizada); "normal" = desenfoque en vivo (end-4 ignora alfas < 0.79: con 0.05 todo
# lo translúcido se desenfoca).
MODO = "optimizado"


def _reglas_capas():
    base = [("blur", "false")] if MODO != "normal" else [("blur", "true"), ("ignore_alpha", "0.05")]
    return [("lalo-.*", base + [("xray", "false"), ("no_anim", "true")]),
            ("sidebarLeft", base + [("xray", "false")]),
            ("sidebarRight", base + [("xray", "false")]),
            ("bar", base), ("verticalBar", base)]


def _al_final(text, lines):
    if text and not text.endswith("\n"):
        text += "\n"
    return text + "".join(f"{line} {LUA_MARK}\n" for line in lines)


def reglas(text):
    """Desenfoque de las capas translúcidas (~/.config/hypr/custom/rules.lua)."""
    return _al_final(text, [f'hl.layer_rule({{ match = {{ namespace = "quickshell:{ns}" }}, {k} = {v} }})'
                            for ns, rules in _reglas_capas() for k, v in rules])


def reglas_eq(text):
    """Ventana del analizador RTA: flotante y centrada."""
    return _al_final(text, ['hl.window_rule({ match = { title = "^(Analizador RTA)$" }, float = true })',
                            'hl.window_rule({ match = { title = "^(Analizador RTA)$" }, center = true })'])


def reglas_fondos(text):
    """Ventana del selector de fondos: flotante y centrada. El abanico (pantalla completa) lleva sus propias
    animaciones: sin la de Hyprland para las capas."""
    return _al_final(text, ['hl.window_rule({ match = { title = "^(Fondos de pantalla)$" }, float = true })',
                            'hl.window_rule({ match = { title = "^(Fondos de pantalla)$" }, center = true })',
                            'hl.layer_rule({ match = { namespace = "lalo-fondos-abanico" }, no_anim = true })'])


def fondos_atajo(text):
    """Super+Shift+W abre o cierra la app de fondos (libre en end-4 21733c3 y en la colección).
    Si ya lo puso el instalador propio de la app (línea «-- lalo-fondos»), no se repite: dos atajos iguales
    abrirían y cerrarían la app con una sola pulsación."""
    if "lalo-fondos/abrir.sh alternar" in text:
        return text
    return _al_final(text, ['hl.bind("SUPER + SHIFT + W", hl.dsp.exec_cmd("sh ~/.config/quickshell/lalo-fondos/abrir.sh alternar"), '
                            '{ description = "Fondos de pantalla" })'])


def reglas_pozol(text):
    """App PozolPhone: flotante y centrada (tamaño propio 1120×720; en mosaico ocuparía la pantalla)."""
    return _al_final(text, ['hl.window_rule({ match = { title = "^(PozolPhone)$" }, float = true })',
                            'hl.window_rule({ match = { title = "^(PozolPhone)$" }, center = true })'])


def ventanas(text):
    """Carga el modo de ventanas al final de ~/.config/hypr/custom/keybinds.lua."""
    if text and not text.endswith("\n"):
        text += "\n"
    return text + ('do local ok, e = pcall(require, "custom.lalo-ventanas"); if not ok then '
                   'hl.exec_cmd("notify-send Ventanas \'No se pudo cargar el modo de ventanas\'"); '
                   f'print(e) end end {LUA_MARK}\n')


def botones(text):
    """Barra de título con minimizar/maximizar/cerrar (hyprbars) al final de ~/.config/hypr/custom/keybinds.lua."""
    if text and not text.endswith("\n"):
        text += "\n"
    return text + ('do local ok, e = pcall(require, "custom.lalo-botones"); if not ok then print(e) end end '
                   f'{LUA_MARK}\n')


def botones_arranque(text):
    """Carga el plugin hyprbars al iniciar Hyprland (hyprpm) y recarga la configuración para que tome los botones."""
    if text and not text.endswith("\n"):
        text += "\n"
    return text + ('hl.on("hyprland.start", function () hl.exec_cmd("hyprpm reload -n && hyprctl reload") end) '
                   f'{LUA_MARK}\n')


def fondos_arranque(text):
    """Arranca oculta la app de fondos animados al iniciar Hyprland (vuelve a poner el fondo animado)."""
    if text and not text.endswith("\n"):
        text += "\n"
    return text + ('hl.on("hyprland.start", function () hl.exec_cmd("LALO_FONDOS_OCULTO=1 qs -n -d -c lalo-fondos") end) '
                   f'{LUA_MARK}\n')


def rosa(text):
    """switchwall.sh de end-4: el color base sale del fondo pero con el matiz llevado al rosa (rosa.py)."""
    bloque = [
        'lalo_rosa="$XDG_CONFIG_HOME/lalo-widgets/rosa.py"; lalo_img=""',
        'for ((i=0; i<${#matugen_args[@]}; i++)); do [[ "${matugen_args[i]}" == image ]] && lalo_img="${matugen_args[i+1]}"; done',
        'if [[ -n "$lalo_img" && -f "$lalo_rosa" ]]; then',
        '    lalo_hex=$("$(eval echo $ILLOGICAL_IMPULSE_VIRTUAL_ENV)/bin/python" "$lalo_rosa" "$lalo_img" 2>/dev/null)',
        '    if [[ "$lalo_hex" =~ ^#[0-9a-f]{6}$ ]]; then',
        '        lalo_args=(); for ((i=0; i<${#matugen_args[@]}; i++)); do',
        '            if [[ "${matugen_args[i]}" == image ]]; then lalo_args+=(color hex "$lalo_hex"); i=$((i+1)); else lalo_args+=("${matugen_args[i]}"); fi',
        '        done; matugen_args=("${lalo_args[@]}")',
        '        lalo_args=(); for ((i=0; i<${#generate_colors_material_args[@]}; i++)); do',
        '            if [[ "${generate_colors_material_args[i]}" == --path ]]; then lalo_args+=(--color "$lalo_hex"); i=$((i+1)); else lalo_args+=("${generate_colors_material_args[i]}"); fi',
        '        done; generate_colors_material_args=("${lalo_args[@]}")',
        '    fi',
        'fi',
    ]
    found = _find(text, r'^(?P<indent>[ \t]*)matugen "\$\{matugen_args\[@\]\}"$')
    indent = found.group("indent")
    lineas = "".join(f"{indent}{l} {SH_MARK}\n" for l in bloque)
    return text[:found.start()] + lineas + text[found.start():]


def quitar(text):
    kept = "".join(l for l in text.splitlines(True) if not l.rstrip().endswith((MARK, LUA_MARK, SH_MARK)))
    return kept.replace(OFF, "")


# Rutas relativas a ~/.config
_II = "quickshell/ii/modules/ii/"
_FAMILIA = "quickshell/ii/panelFamilies/IllogicalImpulseFamily.qml"
# Orden de instalación (CLAUDE.md). Todos los módulos QML dependen de "apariencia" (comun/).
MODULOS = {
    "ventanas": {"hypr/custom/keybinds.lua": ventanas},
    "apariencia": {_II + "bar/BarContent.qml": barra,
                   _II + "bar/Bar.qml": barra_esquinas,
                   _II + "bar/BarGroup.qml": barra_grupos,
                   _II + "bar/StyledPopup.qml": popups,
                   _II + "bar/SysTrayMenu.qml": menu_bandeja,
                   _II + "sidebarLeft/SidebarLeft.qml": lateral_fondo,
                   _II + "sidebarRight/SidebarRightContent.qml": derecha,
                   _II + "sidebarRight/BottomWidgetGroup.qml": derecha_recuadros,
                   _II + "sidebarRight/CenterWidgetGroup.qml": derecha_recuadros,
                   _II + "sidebarRight/QuickSliders.qml": derecha_recuadros,
                   _II + "sidebarRight/quickToggles/AbstractQuickPanel.qml": derecha_recuadros,
                   _II + "sidebarRight/quickToggles/ClassicQuickPanel.qml": derecha_recuadros,
                   "hypr/custom/rules.lua": reglas},
    "sistema": {_FAMILIA: familia_sistema},
    "multimedia": {_II + "bar/Media.qml": cancion, _FAMILIA: familia_multimedia},
    "noticias": {_II + "sidebarLeft/SidebarLeftContent.qml": lateral},
    "ecualizador": {_II + "bar/BarContent.qml": barra_eq, _FAMILIA: familia_eq, "hypr/custom/rules.lua": reglas_eq},
    "terminal": {_II + "sidebarLeft/SidebarLeftContent.qml": lateral_terminal},
    "fotos": {_II + "bar/BarContent.qml": barra_fotos, _FAMILIA: familia_fotos},
    "ola": {_FAMILIA: familia_ola},
    "tareas": {_II + "sidebarLeft/SidebarLeftContent.qml": lateral_tareas},
    "menu": {_FAMILIA: familia_menu, _II + "bar/BarContent.qml": barra_menu, "hypr/custom/keybinds.lua": menu_atajo},
    "botones": {"hypr/custom/keybinds.lua": botones, "hypr/custom/execs.lua": botones_arranque},
    "rosa": {"quickshell/ii/scripts/colors/switchwall.sh": rosa},
    "fondos": {"hypr/custom/execs.lua": fondos_arranque, "hypr/custom/rules.lua": reglas_fondos,
               "hypr/custom/keybinds.lua": fondos_atajo},
    "actualizador": {_II + "bar/BarContent.qml": barra_actualizador},
    "asistente": {_II + "bar/BarContent.qml": barra_luna, "hypr/custom/keybinds.lua": luna_atajo},
    "pozolphone": {_II + "bar/BarContent.qml": barra_pozol, "hypr/custom/keybinds.lua": pozol_atajo,
                   "hypr/custom/rules.lua": reglas_pozol},
    "spotify": {_II + "bar/BarContent.qml": barra_spotify, "hypr/custom/keybinds.lua": spotify_atajo},
    "mascota": {_FAMILIA: familia_mascota},
    "lateral": {_FAMILIA: familia_lateral},
    "iconos": {},           # solo cambia el tema de iconos (instalar.py)
    "chrome": {},           # solo copia chrome-flags.conf; Chrome se instala con paru
}


def marcado(text):
    return any(l.rstrip().endswith((MARK, LUA_MARK, SH_MARK)) for l in text.splitlines())


def aplicar(rel, text, modulos):
    """Texto de `rel` con los módulos indicados, partiendo de la versión limpia (sin marcas)."""
    text = quitar(text)
    for nombre, archivos in MODULOS.items():
        if nombre in modulos and rel in archivos:
            text = archivos[rel](text)
    return text


def archivos(modulos):
    return sorted({rel for m in modulos for rel in MODULOS[m]})


def _todos(rel):
    def fn(text):
        return text if marcado(text) else aplicar(rel, text, MODULOS)
    fn.__name__ = rel
    return fn


# Toda la colección (lo usan las pruebas)
ARCHIVOS = {rel: _todos(rel) for rel in archivos(MODULOS)}
