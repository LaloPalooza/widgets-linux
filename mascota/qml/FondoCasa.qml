pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.ii.mascota
import QtQuick
import QtQuick.Shapes

// Casa de la mascota: pecera para el ajolote, rincón con telaraña para la arañita (mismo dibujo que FondoCasa en Casa.kt).
Item {
    id: root
    property bool animado: true
    readonly property bool arana: MascotaState.arana
    clip: true

    Rectangle {
        anchors.fill: parent
        gradient: Gradient {
            GradientStop { position: 0; color: root.arana ? Appearance.m3colors.m3secondaryContainer : "#a5e3f2" }
            GradientStop { position: 0.5; color: root.arana ? Appearance.m3colors.m3surfaceContainerHigh : "#4fa9cf" }
            GradientStop { position: 1; color: root.arana ? Appearance.m3colors.m3surfaceContainerHigh : "#2b6e9c" }
        }
    }
    // Telaraña y piso de madera
    Rectangle {
        visible: root.arana
        y: root.height * 0.86; width: root.width; height: root.height * 0.14
        color: Qt.darker(Appearance.m3colors.m3tertiaryContainer, 1.3)
    }
    Shape {
        visible: root.arana
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillColor: "transparent"
            strokeWidth: 1.2
            strokeColor: Qt.rgba(Appearance.m3colors.m3onSurface.r, Appearance.m3colors.m3onSurface.g, Appearance.m3colors.m3onSurface.b, 0.22)
            PathSvg {
                path: {
                    let p = ""
                    const r = root.height * 0.62, n = [0, 1, 2, 3, 4].map(k => k * Math.PI / 8), f = v => v.toFixed(1)
                    for (const [ox, s] of [[0, 1], [root.width, -1]]) {
                        for (const a of n) p += "M" + f(ox) + " 0L" + f(ox + s * Math.cos(a) * r) + " " + f(Math.sin(a) * r)
                        for (let k = 1; k <= 5; k++) {
                            const q = r * k / 5.4
                            n.forEach((a, i) => {
                                const m = a - Math.PI / 16, x = f(ox + s * Math.cos(a) * q), y = f(Math.sin(a) * q)
                                p += i ? "Q" + f(ox + s * Math.cos(m) * q * 0.86) + " " + f(Math.sin(m) * q * 0.86) + " " + x + " " + y : "M" + x + " " + y
                            })
                        }
                    }
                    return p
                }
            }
        }
    }
    // Rayos de luz, arena y burbujas
    Repeater {
        model: root.arana ? 0 : 4
        delegate: Rectangle {
            required property int index
            x: root.width * (0.06 + index * 0.26); y: -root.height * 0.2
            width: root.width * 0.09; height: root.height * 1.5
            rotation: 9
            antialiasing: true
            color: Qt.rgba(1, 1, 1, 0.08)
        }
    }
    Shape {
        visible: !root.arana
        preferredRendererType: Shape.CurveRenderer
        transform: Scale { xScale: root.width / 100; yScale: root.height / 100 }
        ShapePath { fillColor: "#eed9a8"; strokeColor: "transparent"; strokeWidth: -1; PathSvg { path: "M0 88Q30 80 55 88Q80 95 100 86L100 100L0 100Z" } }
    }
    Repeater {
        model: root.arana || !root.animado ? 0 : 8
        delegate: Rectangle {
            id: bu
            required property int index
            property real f: 0
            x: root.width * ((index * 0.137 + 0.08) % 1); y: root.height * 0.88 * (1 - f)
            width: 3 + index % 4 * 2; height: width; radius: width / 2
            color: Qt.rgba(1, 1, 1, 0.4 * (1 - f))
            NumberAnimation on f { running: root.visible; from: 0; to: 1; duration: 9000 + bu.index * 1700; loops: Animation.Infinite }
        }
    }
}
