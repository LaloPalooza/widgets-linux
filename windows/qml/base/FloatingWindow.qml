import QtQuick
import QtQuick.Window
Window {
    property var screen: null
    transientParent: null
    property real implicitWidth: 400
    property real implicitHeight: 300
    property size minimumSize
    property size maximumSize
    property QtObject mask: null
    signal closed()
    width: implicitWidth
    height: implicitHeight
    visible: true
}
