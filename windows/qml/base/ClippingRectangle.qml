import QtQuick
import QtQuick.Effects
// Rectángulo que recorta su contenido con las esquinas redondas
Item {
    id: raiz
    default property alias data: dentro.data
    property alias color: fondo.color
    property alias radius: fondo.radius
    property alias topLeftRadius: fondo.topLeftRadius
    property alias topRightRadius: fondo.topRightRadius
    property alias bottomLeftRadius: fondo.bottomLeftRadius
    property alias bottomRightRadius: fondo.bottomRightRadius
    property alias border: fondo.border
    property alias gradient: fondo.gradient
    property bool contentUnderBorder: false
    property bool contentInsideBorder: true
    property alias contentItem: dentro
    Rectangle { id: fondo; anchors.fill: parent; color: "white" }
    Item {
        id: dentro
        anchors.fill: parent
        anchors.margins: raiz.contentInsideBorder ? fondo.border.width : 0
        layer.enabled: true
        layer.smooth: true
        layer.effect: MultiEffect { maskEnabled: true; maskSource: molde; maskThresholdMin: 0.5; maskSpreadAtMin: 1 }
    }
    Item {
        id: molde
        anchors.fill: dentro
        visible: false
        layer.enabled: true
        layer.smooth: true
        Rectangle {
            anchors.fill: parent
            topLeftRadius: fondo.topLeftRadius; topRightRadius: fondo.topRightRadius
            bottomLeftRadius: fondo.bottomLeftRadius; bottomRightRadius: fondo.bottomRightRadius
        }
    }
}
