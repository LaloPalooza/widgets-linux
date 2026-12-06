pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.ii.lalo
import qs.modules.ii.ola
import QtQuick
import Quickshell
import Quickshell.Wayland

// Ola "líquida" que cuelga de la barra horizontal en cada pantalla. No recibe el mouse.
Variants {
    id: root
    model: Quickshell.screens

    Component.onCompleted: Secciones.agregar({ id: "ola", titulo: "Ola de la barra", simbolo: "waves",
                                               url: Qt.resolvedUrl("OlaAjustes.qml"), orden: 20 })

    PanelWindow {
        id: win
        required property var modelData
        screen: modelData

        readonly property bool abajo: Config.options.bar.bottom
        readonly property real borde: Config.options.bar.cornerStyle === 1
            ? Appearance.sizes.barHeight - Appearance.sizes.hyprlandGapsOut
            : Appearance.sizes.baseBarHeight
        readonly property var a: OlaState.ajustes
        readonly property color tinta: a.color === "acento" ? Appearance.colors.colPrimary
            : a.color === "blanco" ? "#ffffff" : Appearance.colors.colLayer0

        visible: a.activa && !Config.options.bar.vertical

        color: "transparent"
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.namespace: "quickshell:lalo-ola"
        WlrLayershell.layer: WlrLayer.Top
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
        anchors { left: true; right: true; top: !abajo; bottom: abajo }
        margins { top: borde; bottom: borde }
        implicitHeight: a.altura
        mask: Region {}

        // Profundidad (0..1) en cada punto; en reposo, una ondulación suave
        function forma() {
            const n = OlaState.niveles
            const k = Math.max(2, n.length)
            const puntos = []
            for (let i = 0; i < k; i++) {
                const j = a.simetrica ? Math.abs(i - (k - 1) / 2) / ((k - 1) / 2) * (k - 1) : i   // graves al centro
                const nivel = n.length ? (n[Math.round(j)] ?? 0) : 0
                const reposo = 0.22 + 0.08 * Math.sin(i / (k - 1) * Math.PI * 5)
                puntos.push(Math.min(1, reposo + 0.78 * nivel))
            }
            return puntos
        }
        // 36 profundidades en 9 vec4 para el shader (antes un camino SVG que la CPU rehacía en cada cuadro)
        readonly property var puntos: forma()
        function grupo(g) {
            const p = puntos
            return Qt.vector4d(p[g * 4] ?? 0, p[g * 4 + 1] ?? 0, p[g * 4 + 2] ?? 0, p[g * 4 + 3] ?? 0)
        }

        ShaderEffect {
            anchors.fill: parent
            opacity: win.a.opacidad
            fragmentShader: Qt.resolvedUrl("ola.frag.qsb")
            property vector2d res: Qt.vector2d(width, height)
            property real cuantos: Math.min(36, win.puntos.length)
            property real abajo: win.abajo ? 1 : 0
            property color tinta: win.tinta
            property vector4d p0: win.grupo(0)
            property vector4d p1: win.grupo(1)
            property vector4d p2: win.grupo(2)
            property vector4d p3: win.grupo(3)
            property vector4d p4: win.grupo(4)
            property vector4d p5: win.grupo(5)
            property vector4d p6: win.grupo(6)
            property vector4d p7: win.grupo(7)
            property vector4d p8: win.grupo(8)
        }
    }
}
