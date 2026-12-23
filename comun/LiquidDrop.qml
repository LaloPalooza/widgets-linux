import qs.modules.common
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Shapes

// Fondo líquido para ventanas de end-4 que ya existen: va detrás de "target" y se pega arriba
// (o abajo, si la barra está abajo). Crece al crearse.
Item {
    id: root

    required property Item target
    property real neck: 10          // ensanche junto a la barra
    property real grow: 0
    property real sag: 0

    x: target.x - neck
    y: target.y
    width: target.width + neck * 2
    height: target.height

    Component.onCompleted: entering.start()
    ParallelAnimation {
        id: entering
        NumberAnimation { target: root; property: "grow"; to: 1; duration: 420
            easing.type: Easing.BezierSpline; easing.bezierCurve: [0.3, 1.12, 0.35, 1, 1, 1] }
        SequentialAnimation {
            NumberAnimation { target: root; property: "sag"; to: 9; duration: 160; easing.type: Easing.OutSine }
            NumberAnimation { target: root; property: "sag"; to: -3; duration: 200; easing.type: Easing.InOutSine }
            NumberAnimation { target: root; property: "sag"; to: 0; duration: 160; easing.type: Easing.InOutSine }
        }
    }

    Shape {
        id: drop
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        transform: Scale { origin.y: drop.height / 2; yScale: Config.options.bar.bottom ? -1 : 1 }

        readonly property real n: root.neck
        readonly property real w: root.target.width
        readonly property real h: root.target.height * root.grow
        readonly property real cima: Math.max(0, Math.min(n, h / 2))
        readonly property real r: Math.max(0, Math.min(Appearance.rounding.windowRounding, h - cima))

        ShapePath {
            strokeWidth: 1
            strokeColor: Cristal.borde
            fillGradient: LinearGradient {
                x1: 0; y1: 0; x2: 0; y2: 90
                GradientStop { position: 0; color: Cristal.enBarra(Appearance.colors.colLayer0) }
                GradientStop { position: 1; color: Cristal.fondo }
            }
            startX: 0; startY: 0
            PathQuad { controlX: drop.n; controlY: 0; x: drop.n; y: drop.cima }
            PathLine { x: drop.n; y: drop.h - drop.r }
            PathQuad { controlX: drop.n; controlY: drop.h; x: drop.n + drop.r; y: drop.h }
            PathQuad { controlX: drop.n + drop.w / 2; controlY: drop.h + 2 * root.sag; x: drop.n + drop.w - drop.r; y: drop.h }
            PathQuad { controlX: drop.n + drop.w; controlY: drop.h; x: drop.n + drop.w; y: drop.h - drop.r }
            PathLine { x: drop.n + drop.w; y: drop.cima }
            PathQuad { controlX: drop.n + drop.w; controlY: 0; x: drop.w + drop.n * 2; y: 0 }
        }
    }
}
