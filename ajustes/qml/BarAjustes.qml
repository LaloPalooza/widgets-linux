pragma ComponentBehavior: Bound

import qs.modules.ii.ajustes
import qs.modules.ii.lalo
import qs.modules.common
import qs.modules.common.widgets
import QtQuick

// Globo de ajustes en la barra. Se abre con clic.
Item {
    id: root

    property bool open: false
    property bool visited: false
    readonly property bool inside: trigger.containsMouse || popup.hovered || popup.busy

    implicitWidth: 32
    implicitHeight: Appearance.sizes.baseBarHeight
    onInsideChanged: if (open && popup.hovered) visited = true
    onOpenChanged: visited = false

    Rectangle {
        anchors.centerIn: parent
        width: 28; height: 28; radius: 14
        color: root.open ? Appearance.colors.colPrimary : Appearance.colors.colSecondaryContainer
        Behavior on color { ColorAnimation { duration: 200 } }
    }
    MaterialSymbol {
        anchors.centerIn: parent
        text: "tune"
        iconSize: Appearance.font.pixelSize.larger
        color: root.open ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
    }
    MouseArea {
        id: trigger
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.open = !root.open
    }

    // Se cierra con otro clic, o al salir después de haber entrado al panel
    Timer {
        interval: 800
        running: root.open && root.visited && !root.inside
        onTriggered: root.open = false
    }

    LiquidPopup {
        id: popup
        open: root.open
        anchorItem: root
        ns: "quickshell:lalo-ajustes"
        content: Component { AjustesPanel { framed: false } }
    }
}
