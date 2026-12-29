import qs.modules.common
import QtQuick

// Línea delgada que se llena de luz hacia abajo (como Linea en android/…/Graficas.kt). puntos: cuadrícula de puntitos detrás.
Canvas {
    id: c
    property var datos: []                 // del más viejo al más nuevo
    property real maximo: 1                // <= 0: se ajusta sola
    property int cuantos: 40
    property bool puntos: false
    property color tinta: Appearance.colors.colPrimary
    readonly property color gris: Appearance.colors.colOnLayer0
    onDatosChanged: requestPaint()
    onTintaChanged: requestPaint()
    onGrisChanged: requestPaint()
    onPaint: {
        const x = getContext("2d"), w = width, h = height
        x.reset()
        if (puntos) {
            x.fillStyle = Qt.rgba(gris.r, gris.g, gris.b, 0.16)
            for (let a = 7; a < h; a += 13) for (let b = 9; b < w - 4; b += 13) { x.beginPath(); x.arc(b, a, 1, 0, 6.3); x.fill() }
        }
        const l = (datos ?? []).slice(-cuantos)
        if (l.length < 2) return
        const tope = maximo > 0 ? maximo : Math.max(1, ...l), paso = w / (cuantos - 1), x0 = w - paso * (l.length - 1)
        const y = v => h * 0.94 - Math.max(0, Math.min(1, v / tope)) * h * 0.86
        const trazar = () => {
            x.beginPath(); x.moveTo(x0, y(l[0]))
            for (let i = 1; i < l.length; i++) { const p = x0 + paso * i, m = p - paso / 2; x.bezierCurveTo(m, y(l[i - 1]), m, y(l[i]), p, y(l[i])) }
        }
        if (!puntos) {
            trazar(); x.lineTo(w, h); x.lineTo(x0, h); x.closePath()
            const g = x.createLinearGradient(0, 0, 0, h)
            g.addColorStop(0, Qt.rgba(tinta.r, tinta.g, tinta.b, 0.34)); g.addColorStop(1, Qt.rgba(tinta.r, tinta.g, tinta.b, 0))
            x.fillStyle = g; x.fill()
        }
        trazar(); x.strokeStyle = tinta; x.lineWidth = 2; x.lineCap = "round"; x.lineJoin = "round"; x.stroke()
    }
}
