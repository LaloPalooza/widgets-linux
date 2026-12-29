import qs.modules.common
import QtQuick

// Palitos con cabeza y la raya punteada del máximo; el más alto lleva el color.
Canvas {
    id: c
    property var datos: []                 // 0..1
    property color tinta: Appearance.colors.colPrimary
    readonly property color gris: Appearance.colors.colOnLayer0
    onDatosChanged: requestPaint()
    onTintaChanged: requestPaint()
    onGrisChanged: requestPaint()
    onPaint: {
        const x = getContext("2d"), l = datos ?? [], w = width, h = height
        x.reset()
        if (!l.length) return
        const an = w / l.length, r = Math.min(4, an / 3), alto = l.indexOf(Math.max(...l))
        const y = v => h - 3 - Math.max(0.06, Math.min(1, v)) * (h - r - 7)
        x.strokeStyle = Qt.rgba(gris.r, gris.g, gris.b, 0.28); x.lineWidth = 1
        x.beginPath(); for (let p = 0; p < w; p += 9) { x.moveTo(p, y(1)); x.lineTo(Math.min(w, p + 5), y(1)) } x.stroke()
        l.forEach((v, i) => {
            const p = an * (i + 0.5), t = i === alto ? tinta : Qt.rgba(gris.r, gris.g, gris.b, 0.85), g = x.createLinearGradient(0, y(v), 0, h)
            g.addColorStop(0, t); g.addColorStop(1, Qt.rgba(t.r, t.g, t.b, 0.2))
            x.strokeStyle = g; x.lineWidth = 2; x.beginPath(); x.moveTo(p, y(v)); x.lineTo(p, h); x.stroke()
            x.fillStyle = t; x.beginPath(); x.arc(p, y(v), r, 0, 6.3); x.fill()
        })
    }
}
