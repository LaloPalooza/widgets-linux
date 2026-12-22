import qs.modules.common
import qs.modules.common.widgets
import QtQuick

// Medio círculo con rayitas alrededor y la cifra en medio.
Item {
    id: m
    property real valor: 0
    property string texto
    property string pie
    property color tinta: Appearance.colors.colPrimary
    property real visto: Math.max(0, Math.min(1, valor))
    Behavior on visto { enabled: !Modo.optimizado; NumberAnimation { duration: 700; easing.type: Easing.OutCubic } }

    Canvas {
        id: dibujo
        anchors.fill: parent
        property real v: m.visto
        property color t: m.tinta
        readonly property color gris: Appearance.colors.colOnLayer0
        onVChanged: requestPaint()
        onTChanged: requestPaint()
        onGrisChanged: requestPaint()
        onPaint: {
            const x = getContext("2d"), g = 8, r = Math.max(4, Math.min(width / 2 - 14, height - 20)), cx = width / 2, cy = height - 7
            x.reset(); x.lineWidth = 1
            for (let i = 0; i <= 36; i++) {
                const a = Math.PI + Math.PI * i / 36, l = i % 6 ? 4 : 6, r0 = r + 7
                x.strokeStyle = Qt.rgba(gris.r, gris.g, gris.b, i / 36 <= v ? 0.55 : 0.22)
                x.beginPath(); x.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0); x.lineTo(cx + Math.cos(a) * (r0 + l), cy + Math.sin(a) * (r0 + l)); x.stroke()
            }
            x.lineWidth = g; x.lineCap = "round"
            x.strokeStyle = Qt.rgba(gris.r, gris.g, gris.b, 0.12); x.beginPath(); x.arc(cx, cy, r, Math.PI, 2 * Math.PI); x.stroke()
            if (v > 0.005) { x.strokeStyle = t; x.beginPath(); x.arc(cx, cy, r, Math.PI, Math.PI * (1 + v)); x.stroke() }
        }
    }
    Column {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
        StyledText { anchors.horizontalCenter: parent.horizontalCenter; text: m.texto; font.pixelSize: 20; color: Appearance.colors.colOnLayer0 }
        StyledText {
            anchors.horizontalCenter: parent.horizontalCenter
            text: m.pie; font.pixelSize: 10; font.letterSpacing: 0.8; font.capitalization: Font.AllUppercase
            color: Cristal.suave
        }
    }
}
