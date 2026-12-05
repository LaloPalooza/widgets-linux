pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.ii.lalo
import qs.modules.ii.ola
import QtQuick
import QtQuick.Shapes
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
        readonly property string camino: {
            const p = forma()
            const w = width, h = height
            const y = d => abajo ? h - d * h : d * h
            const edge = abajo ? h : 0
            let s = `M 0 ${edge} L 0 ${y(p[0])}`
            for (let i = 1; i < p.length; i++) {      // curvas suaves por los puntos medios
                const x0 = (i - 1) / (p.length - 1) * w, x1 = i / (p.length - 1) * w
                const xm = (x0 + x1) / 2
                s += ` C ${xm} ${y(p[i - 1])} ${xm} ${y(p[i])} ${x1} ${y(p[i])}`
            }
            return s + ` L ${w} ${edge} Z`
        }

        Shape {
            anchors.fill: parent
            opacity: win.a.opacidad
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: 0
                strokeColor: "transparent"
                fillColor: win.tinta
                PathSvg { path: win.camino }
            }
        }
    }
}
