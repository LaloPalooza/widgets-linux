import QtQuick

// Fondo interactivo (shaders/NOMBRE.frag.qsb). Lo usan el motor, la ventana clásica y el abanico.
ShaderEffect {
    id: sh
    property string nombre: "aurora"
    property real tiempo: 0
    property vector2d res: Qt.vector2d(width, height)
    property vector2d raton: Qt.vector2d(width / 2, height / 2)
    property real cerca: 0
    property color color1: "#4a5c92"
    property color color2: "#745470"
    property color fondo: "#121318"
    property bool interactivo: true
    property bool pausado: false
    fragmentShader: nombre ? Qt.resolvedUrl("shaders/" + nombre + ".frag.qsb") : ""
    FrameAnimation { running: sh.visible && !sh.pausado; onTriggered: sh.tiempo += frameTime }
    Behavior on cerca { NumberAnimation { duration: 400 } }
    MouseArea {
        anchors.fill: parent
        enabled: sh.interactivo
        hoverEnabled: true
        acceptedButtons: Qt.NoButton
        onPositionChanged: m => sh.raton = Qt.vector2d(m.x, m.y)   // y hacia abajo, igual que qt_TexCoord0
        onContainsMouseChanged: sh.cerca = containsMouse ? 1 : 0
    }
}
