import qs.modules.common
import QtQuick
import QtQuick.Shapes

// Anillo de progreso (0..1) con transición suave.
Item {
    id: root

    property real value: 0
    property real thickness: 10
    property color color: Appearance.colors.colPrimary
    property color pista: Appearance.colors.colSecondaryContainer
    property real shownValue: Math.max(0, Math.min(1, value))
    Behavior on shownValue { NumberAnimation { duration: 700; easing.type: Easing.OutCubic } }

    Shape {
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            fillColor: "transparent"
            strokeColor: root.pista
            strokeWidth: root.thickness
            PathAngleArc {
                centerX: root.width / 2; centerY: root.height / 2
                radiusX: (root.width - root.thickness) / 2; radiusY: radiusX
                startAngle: 0; sweepAngle: 360
            }
        }
        ShapePath {
            fillColor: "transparent"
            strokeColor: root.color
            strokeWidth: root.thickness
            capStyle: ShapePath.RoundCap
            PathAngleArc {
                centerX: root.width / 2; centerY: root.height / 2
                radiusX: (root.width - root.thickness) / 2; radiusY: radiusX
                startAngle: -90; sweepAngle: 360 * root.shownValue
            }
        }
    }
}
