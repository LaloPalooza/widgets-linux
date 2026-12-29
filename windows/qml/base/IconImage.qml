import QtQuick
Item {
    id: raiz
    property alias source: im.source
    property bool asynchronous: false
    property bool mipmap: false
    property alias backer: im
    property real implicitSize: 0
    readonly property alias status: im.status
    readonly property real actualSize: Math.min(width, height)
    implicitWidth: implicitSize
    implicitHeight: implicitSize
    Image {
        id: im
        anchors.fill: parent
        fillMode: Image.PreserveAspectFit
        asynchronous: raiz.asynchronous
        mipmap: raiz.mipmap
        sourceSize: Qt.size(Math.max(1, raiz.actualSize), Math.max(1, raiz.actualSize))
    }
}
