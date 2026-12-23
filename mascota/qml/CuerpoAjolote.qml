import QtQuick
import QtQuick.Shapes

// Cuerpo del ajolote (va detrás de la cara, que dibuja Ajolote.qml): cola con aleta, patitas con dedos, tres branquias
// con plumitas por lado y cabeza ancha y chata. Las piezas son rígidas y solo giran: no se recalcula el dibujo por cuadro.
// Mismas medidas que android/…/CuerpoAjolote.kt (1/120 del ancho).
Item {
    id: c
    required property var a
    readonly property real u: a.u
    readonly property bool fiesta: a.animo === "festeja"
    readonly property bool sostiene: ["cafe", "taco", "chela"].includes(a.accesorio)
    readonly property color atras: Qt.darker(a.cuerpo, 1.05)

    component Figura: Shape {
        id: fig
        property string d
        property color relleno
        property bool borde: true
        preferredRendererType: Shape.CurveRenderer
        transform: Scale { xScale: c.u; yScale: c.u }
        ShapePath {
            fillColor: fig.relleno
            strokeColor: c.a.contorno && fig.borde ? c.a.linea : "transparent"
            strokeWidth: c.a.contorno && fig.borde ? 1.1 : -1
            PathSvg { path: fig.d }
        }
    }
    component Trazo: ShapePath {
        id: tr
        property string d
        fillColor: "transparent"
        capStyle: ShapePath.RoundCap
        joinStyle: ShapePath.RoundJoin
        PathSvg { path: tr.d }
    }
    // Patita con tres dedos; (px, py) es el hombro y apunta a la derecha antes de girar
    component Patita: Item {
        id: pt
        property real px
        property real py
        property real largo: 11
        property color tinta: c.a.cuerpo
        readonly property string brazo: "M0 0L" + largo + " 0"
        readonly property string dedos: "M" + largo + " 0l4.6 -4.2M" + largo + " 0l6.2 0M" + largo + " 0l4.6 4.2"
        visible: c.a.cuelga
        x: px * c.u; y: py * c.u
        transformOrigin: Item.TopLeft
        Shape {
            preferredRendererType: Shape.CurveRenderer
            transform: Scale { xScale: c.u; yScale: c.u }
            Trazo { d: pt.brazo; strokeWidth: 10.4; strokeColor: c.a.contorno ? c.a.linea : "transparent" }
            Trazo { d: pt.dedos; strokeWidth: 5.6; strokeColor: c.a.contorno ? c.a.linea : "transparent" }
            Trazo { d: pt.brazo; strokeWidth: 8.6; strokeColor: pt.tinta }
            Trazo { d: pt.dedos; strokeWidth: 3.9; strokeColor: pt.tinta }
        }
    }

    // Cola larga con su aleta
    Item {
        visible: c.a.cuelga           // asomada solo se ve la cabeza
        x: 60 * c.u; y: 90 * c.u
        rotation: c.a.ondea * 5 + c.a.mece * 17 - c.a.cae * 10
        transformOrigin: Item.TopLeft
        Item {
            x: -60 * c.u; y: -90 * c.u
            Figura { d: "M50 98C58 134 108 142 131 88C114 99 98 96 76 88Z"; relleno: c.a.branquias; borde: false; opacity: 0.6 }
            Figura { d: "M45 90C50 124 96 130 125 95C102 112 80 110 75 86Z"; relleno: c.atras }
        }
    }
    // Patitas de atrás, tronco, panza y manitas
    Patita { px: 47; py: 98; largo: 7; tinta: c.atras; rotation: 128 + c.a.ondea * 4 + c.a.mece * 20 + c.a.cae * 14 }
    Patita { px: 71; py: 98; largo: 7; tinta: c.atras; rotation: 62 - c.a.ondea * 4 + c.a.mece * 20 - c.a.cae * 14 }
    Figura { d: "M38 66C36 90 42 106 60 106C78 106 84 90 82 66Z"; relleno: c.a.cuerpo }
    Rectangle { x: 47 * c.u; y: 74 * c.u; width: 26 * c.u; height: 28 * c.u; radius: 13 * c.u; color: c.a.panza }
    Patita { px: 42; py: 84; rotation: c.fiesta ? 218 + c.a.ondea * 14 : 152 + c.a.ondea * 3 + c.a.mece * 12 + c.a.cae * 22 }
    Patita { px: 78; py: 84; rotation: c.fiesta ? -38 - c.a.ondea * 14 : c.sostiene ? -12 : 28 - c.a.ondea * 3 + c.a.mece * 12 - c.a.cae * 22 }

    // Branquias: tres por lado, hacia arriba y hacia afuera
    Repeater {
        model: 6
        delegate: Item {
            id: br
            required property int index
            readonly property int lado: index < 3 ? -1 : 1
            readonly property int n: 2 - index % 3
            // base, curva y punta (lado derecho, medido desde el centro)
            readonly property var g: [[34, 27, 44, 6, 60, 1], [41, 38, 58, 26, 75, 25], [44, 51, 60, 50, 74, 55]][n]
            readonly property real sube: c.a.animo === "sorpresa" || c.fiesta ? -6 : c.a.animo === "cansado" || c.a.animo === "dormido" || c.a.animo === "triste" ? 9 : 0
            x: (60 + lado * g[0]) * c.u; y: g[1] * c.u
            transformOrigin: Item.TopLeft
            rotation: lado * (c.a.ondea * (2.2 + n) * (n === 1 ? -1 : 1) + sube - c.a.cae * 11) * 1.8 - c.a.mece * [14, 6, 0][n]

            function en(t) {
                const s = 1 - t, q = lado
                return [q * (2 * s * t * (g[2] - g[0]) + t * t * (g[4] - g[0])), 2 * s * t * (g[3] - g[1]) + t * t * (g[5] - g[1])]
            }
            readonly property string plumas: {
                let r = ""
                for (let k = 1; k <= 8; k++) {
                    const t = 0.16 + k * 0.105, o = en(t), p = en(Math.min(1.04, t + 0.04)), m = en(t - 0.04)
                    const h = Math.max(0.01, Math.hypot(p[0] - m[0], p[1] - m[1])), dx = (p[0] - m[0]) / h, dy = (p[1] - m[1]) / h
                    const l = 10.5 - Math.abs(t - 0.5) * 11
                    for (const s of [-1, 1])
                        r += "M" + o[0].toFixed(2) + " " + o[1].toFixed(2) + "l" + ((-dy * s * 0.8 + dx * 0.6) * l).toFixed(2) + " " + ((dx * s * 0.8 + dy * 0.6) * l).toFixed(2)
                }
                return r
            }
            // tallo que se adelgaza hacia la punta
            readonly property string tallo: {
                const ida = [], vuelta = []
                for (let k = 0; k <= 10; k++) {
                    const t = k / 10, o = en(t), p = en(t + 0.02), m = en(t - 0.02), h = Math.max(0.01, Math.hypot(p[0] - m[0], p[1] - m[1]))
                    const w = 3.6 - t * 2.1, nx = -(p[1] - m[1]) / h * w, ny = (p[0] - m[0]) / h * w
                    ida.push((o[0] + nx).toFixed(2) + " " + (o[1] + ny).toFixed(2)); vuelta.unshift((o[0] - nx).toFixed(2) + " " + (o[1] - ny).toFixed(2))
                }
                return "M" + ida.concat(vuelta).join("L") + "Z"
            }
            Shape {
                preferredRendererType: Shape.CurveRenderer
                transform: Scale { xScale: c.u; yScale: c.u }
                Trazo { d: br.plumas; strokeWidth: 2.9; strokeColor: c.a.branquias }
            }
            Figura { d: br.tallo; relleno: Qt.darker(c.a.branquias, 1.18); borde: false }
        }
    }

    // Cabeza más ancha que alta, brillo y pequitas
    Figura { d: "M60 13C84 13 99 24 105 43C111 64 92 76 60 76C28 76 9 64 15 43C21 24 36 13 60 13Z"; relleno: Qt.lighter(c.a.cuerpo, 1.04) }
    Rectangle { x: 32 * c.u; y: 20 * c.u; width: 20 * c.u; height: 6.5 * c.u; radius: height / 2; rotation: -14; color: Qt.rgba(1, 1, 1, 0.35) }
    Repeater {
        model: [[66, 21, 1.7], [73, 25, 2.2], [81, 24, 1.4], [77, 31, 1.3], [48, 30, 1.3]]
        delegate: Rectangle {
            required property var modelData
            x: (modelData[0] - modelData[2]) * c.u; y: (modelData[1] - modelData[2]) * c.u
            width: modelData[2] * 2 * c.u; height: width; radius: width / 2
            color: c.a.branquias; opacity: 0.45
        }
    }
}
