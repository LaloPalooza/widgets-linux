import QtQuick
import QtQuick.Shapes

// Cuerpo de la arañita (va detrás de la cabeza y la cara, que dibuja Ajolote.qml): abdomen con corazón, ocho patas con
// calcetín y pelitos. Mismas medidas que android/…/Arana.kt (1/120 del ancho).
Item {
    id: c
    required property var a
    readonly property real u: a.u
    readonly property bool sostiene: ["cafe", "taco", "chela"].includes(a.accesorio)

    component Trazo: ShapePath {
        id: tr
        property string d
        fillColor: "transparent"
        capStyle: ShapePath.RoundCap
        joinStyle: ShapePath.RoundJoin
        PathSvg { path: tr.d }
    }

    Rectangle {
        id: abdomen
        x: (35 - c.a.mece * 6) * c.u; y: 59 * c.u
        width: 50 * c.u; height: 40 * c.u; radius: 20 * c.u
        color: Qt.darker(c.a.cuerpo, 1.12)
        border.width: c.a.contorno ? Math.max(1, c.u) : 0
        border.color: c.a.linea
        Shape {
            x: 25 * c.u; y: 32 * c.u
            preferredRendererType: Shape.CurveRenderer
            transform: Scale { xScale: c.u; yScale: c.u }
            ShapePath {
                fillColor: c.a.branquias; strokeColor: "transparent"; strokeWidth: -1
                PathSvg { path: "M0 5C-8 0 -5 -6 0 -2C5 -6 8 0 0 5Z" }
            }
        }
    }

    // Patas: cuatro por lado, con la rodilla arriba y la punta hacia abajo
    Repeater {
        model: 8
        delegate: Item {
            id: pata
            required property int index
            readonly property int lado: index < 4 ? -1 : 1
            readonly property int n: index % 4
            readonly property bool fiesta: c.a.animo === "festeja" && n === 0
            readonly property real x0: 60 + lado * (34 - n * 3)
            readonly property real y0: 44 + n * 8
            // rodilla y punta, medidas desde donde nace la pata
            readonly property real rx: 60 + lado * (58 - n * 1.5) - x0
            readonly property real ry: (fiesta ? 26 : 21 + n * 15.5) - y0
            readonly property real px: 60 + lado * (68 - n * 4.5 + (c.sostiene && lado > 0 && n === 2 ? -8 : 0)) - x0
            readonly property real py: (fiesta ? 2 : 50 + n * 16) - y0
            readonly property string d: "M0 0Q" + (rx - lado * 7) + " " + (ry - 3) + " " + rx + " " + ry
                                        + "Q" + (rx + lado * 7) + " " + (ry + (py - ry) * 0.4) + " " + px + " " + py
            x: x0 * c.u; y: y0 * c.u
            transformOrigin: Item.TopLeft
            rotation: lado * c.a.ondea * (fiesta ? 9 : 3.4) * (n % 2 ? -1 : 1) + c.a.mece * 7 - lado * c.a.cae * 12
            Shape {
                preferredRendererType: Shape.CurveRenderer
                transform: Scale { xScale: c.u; yScale: c.u }
                Trazo { d: pata.d; strokeWidth: 7; strokeColor: c.a.contorno ? c.a.linea : "transparent" }
                Trazo { d: pata.d; strokeWidth: 5.4; strokeColor: c.a.branquias }
            }
            Rectangle {
                x: (pata.px - 3.6) * c.u; y: (pata.py - 3.6) * c.u
                width: 7.2 * c.u; height: width; radius: width / 2
                color: Qt.lighter(c.a.branquias, 1.25)
            }
        }
    }

    // Pelitos en la coronilla
    Repeater {
        model: 5
        delegate: Rectangle {
            required property int index
            readonly property int k: index - 2
            x: (60 + k * 7) * c.u - width / 2; y: (3 + k * k * 1.2) * c.u
            width: 3.4 * c.u; height: 12 * c.u; radius: width / 2
            transformOrigin: Item.Bottom
            rotation: k * 14 - c.a.mece * 18
            color: Qt.darker(c.a.cuerpo, 1.15)
        }
    }
}
