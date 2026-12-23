import QtQuick
import Quickshell
// Kirigami.Icon
Item {
    id: raiz
    property var source
    property string fallback: "application-x-executable"
    property bool roundToIconSize: false
    property bool animated: false
    property bool isMask: false
    property color color: "transparent"
    readonly property bool valid: im.status === Image.Ready
    implicitWidth: 32
    implicitHeight: 32
    Image {
        id: im
        anchors.fill: parent
        fillMode: Image.PreserveAspectFit
        sourceSize: Qt.size(Math.max(1, Math.round(raiz.width * 2)), Math.max(1, Math.round(raiz.height * 2)))
        mipmap: true
        source: {
            const s = String(raiz.source ?? "")
            if (!s) return ""
            return /^(file|image|qrc|https?):/.test(s) ? s : s.startsWith("/") || /^[A-Z]:/.test(s) ? "file:///" + s.replace(/^\//, "") : Quickshell.iconPath(s, raiz.fallback)
        }
    }
}
