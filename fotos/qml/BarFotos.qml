pragma ComponentBehavior: Bound

import qs.modules.ii.fotos
import qs.modules.ii.lalo
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import Quickshell.Wayland

// Icono del gestor de fotos en la barra. Se abre con clic, líquido y pegado a la barra.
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
        color: root.open ? Appearance.colors.colPrimary : "transparent"
        Behavior on color { ColorAnimation { duration: 200 } }
    }
    MaterialSymbol {
        anchors.centerIn: parent
        text: "photo_library"
        iconSize: Appearance.font.pixelSize.larger
        color: root.open ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer0
    }
    MouseArea {
        id: trigger
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: root.open = !root.open
    }
    Timer {
        interval: 800
        running: root.open && root.visited && !root.inside
        onTriggered: root.open = false
    }
    LiquidPopup {
        id: popup
        open: root.open
        cerrarFuera: root.open
        onClicFuera: root.open = false
        anchorItem: root
        ns: "quickshell:lalo-fotos"
        teclado: WlrKeyboardFocus.OnDemand
        content: Component { FotosPanel {} }
    }
}
