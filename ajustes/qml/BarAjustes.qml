pragma ComponentBehavior: Bound

import qs.modules.ii.ajustes
import qs.modules.ii.lalo
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import Quickshell.Wayland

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
    Rectangle {                       // hay una actualización
        visible: NovedadesState.hay
        anchors { right: parent.right; top: parent.top; rightMargin: 2; topMargin: 6 }
        width: 8; height: 8; radius: 4
        color: Appearance.colors.colTertiary ?? Appearance.m3colors.m3tertiary
    }
    Component.onCompleted: {
        Secciones.agregar({ id: "novedades", titulo: "Actualizaciones", simbolo: "update",
                            url: Qt.resolvedUrl("NovedadesSeccion.qml"), orden: 5 })
        Secciones.agregar({ id: "dock", titulo: "Dock de abajo", simbolo: "dock_to_bottom",
                            url: Qt.resolvedUrl("DockSeccion.qml"), orden: 6 })
        Secciones.agregar({ id: "seguridad", titulo: "Seguridad", simbolo: "security",
                            url: Qt.resolvedUrl("SeguridadSeccion.qml"), orden: 90 })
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
        teclado: WlrKeyboardFocus.OnDemand        // campos de texto (Client ID de Spotify, fuentes de noticias…)
        cerrarFuera: root.open
        onClicFuera: root.open = false
        content: Component { AjustesPanel { framed: false } }
    }
}
