pragma ComponentBehavior: Bound

import qs.modules.ii.ecualizador
import qs.modules.ii.lalo
import qs.modules.common
import qs.modules.common.widgets
import QtQuick

// Icono en la barra. Al pasar el mouse, el panel gotea desde la barra.
Item {
    id: root

    property bool open: false
    implicitWidth: 32
    implicitHeight: Appearance.sizes.baseBarHeight

    Rectangle {
        anchors.centerIn: parent
        width: 28; height: 28; radius: 14
        color: root.open ? Appearance.colors.colSecondaryContainer : "transparent"
        Behavior on color { ColorAnimation { duration: 200 } }
    }
    MaterialSymbol {
        anchors.centerIn: parent
        text: "equalizer"
        opacity: EqState.power ? 1 : 0.4
        iconSize: Appearance.font.pixelSize.larger
        color: root.open ? Appearance.colors.colOnSecondaryContainer : Appearance.colors.colOnLayer0
    }

    MouseArea {
        id: trigger
        anchors.fill: parent
        hoverEnabled: true
        onEntered: openDelay.restart()
        onExited: openDelay.stop()
        onClicked: root.open = !root.open
    }

    Timer { id: openDelay; interval: 120; onTriggered: root.open = true }
    Timer {
        interval: 350
        running: root.open && !trigger.containsMouse && !popup.hovered && !popup.busy
        onTriggered: root.open = false
    }

    LiquidPopup {
        id: popup
        open: root.open
        anchorItem: root
        ns: "quickshell:lalo-eq"
        content: Component { EqPanel { framed: false } }
    }
}
