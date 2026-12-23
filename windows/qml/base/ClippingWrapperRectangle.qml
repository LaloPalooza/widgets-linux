import QtQuick
ClippingRectangle {
    property real margin: 0
    implicitWidth: contentItem.childrenRect.width + margin * 2
    implicitHeight: contentItem.childrenRect.height + margin * 2
}
