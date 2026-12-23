import QtQuick
import LaloNucleo
// Foto de una pantalla o ventana (las miniaturas las hace ventana.py)
Item {
    id: raiz
    property var captureSource: null
    property bool live: false
    property bool paintCursor: false
    property size constraintSize: Qt.size(0, 0)
    readonly property bool hasContent: im.status === Image.Ready
    readonly property size sourceSize: im.implicitWidth ? Qt.size(im.implicitWidth, im.implicitHeight) : Qt.size(0, 0)
    readonly property real _k: constraintSize.width > 0 && im.implicitWidth > 0
        ? Math.min(constraintSize.width / im.implicitWidth, constraintSize.height / im.implicitHeight) : 1
    implicitWidth: im.implicitWidth * _k
    implicitHeight: im.implicitHeight * _k
    signal stopped()
    function captureFrame() { im.source = captureSource ? Capas.foto(captureSource) : "" }
    onCaptureSourceChanged: captureFrame()
    Component.onCompleted: captureFrame()
    Timer { running: raiz.live && raiz.visible && raiz.captureSource; interval: 1000; repeat: true; onTriggered: raiz.captureFrame() }
    Image { id: im; anchors.fill: parent; cache: false }
}
