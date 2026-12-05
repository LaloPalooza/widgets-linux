import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts

// Control horizontal del compresor. "curve" > 1 da más resolución a valores bajos.
RowLayout {
    id: root
    property string label
    property string unit
    property real from: 0
    property real to: 1
    property real value: 0
    property real step: 1
    property real curve: 1
    readonly property bool pressed: area.pressed
    signal moved(real v)

    readonly property real position: Math.pow(Math.max(0, Math.min(1, (value - from) / (to - from))), 1 / curve)
    spacing: 8

    StyledText {
        Layout.preferredWidth: 62
        text: root.label
        font.pixelSize: Appearance.font.pixelSize.smallest
        color: Appearance.colors.colOnLayer1
    }
    Item {
        Layout.fillWidth: true
        implicitHeight: 22
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width; height: 6; radius: 3
            color: Appearance.colors.colSecondaryContainer
        }
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width * root.position; height: 6; radius: 3
            color: Appearance.colors.colPrimary
            opacity: 0.6
        }
        Rectangle {
            anchors.verticalCenter: parent.verticalCenter
            x: parent.width * root.position - width / 2
            width: 12; height: 12; radius: 6
            color: Appearance.colors.colPrimary
        }
        MouseArea {
            id: area
            anchors.fill: parent
            preventStealing: true
            cursorShape: Qt.PointingHandCursor
            function pick(px) {
                const p = Math.pow(Math.max(0, Math.min(1, px / width)), root.curve)
                const raw = root.from + p * (root.to - root.from)
                root.moved(Math.max(root.from, Math.min(root.to, Math.round(raw / root.step) * root.step)))
            }
            onPressed: event => pick(event.x)
            onPositionChanged: event => { if (pressed) pick(event.x) }
        }
    }
    StyledText {
        Layout.preferredWidth: 48
        horizontalAlignment: Text.AlignRight
        text: root.value + root.unit
        font.pixelSize: Appearance.font.pixelSize.smallest
        color: Appearance.colors.colOnLayer0
    }
}
