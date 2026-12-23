pragma ComponentBehavior: Bound

import qs.modules.ii.actualizador
import qs.modules.ii.lalo
import qs.modules.common
import qs.modules.common.widgets
import QtQuick

// Icono en la barra: un punto avisa si hay actualizaciones o si algo necesita revisión. Al pasar el mouse, gotea el panel.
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
        id: icono
        anchors.centerIn: parent
        text: ActualizadorState.ocupado ? "sync" : ActualizadorState.atencion ? "update_disabled" : "update"
        iconSize: Appearance.font.pixelSize.larger
        color: root.open ? Appearance.colors.colOnSecondaryContainer : Appearance.colors.colOnLayer0
        RotationAnimation on rotation {
            running: ActualizadorState.ocupado
            from: 360; to: 0; duration: 1400; loops: Animation.Infinite
            onRunningChanged: if (!running) icono.rotation = 0
        }
    }
    Rectangle {          // punto: rosa = hay actualizaciones; color de error = necesita revisión
        visible: ActualizadorState.atencion || ActualizadorState.estado === "pendiente" || (ActualizadorState.datos.reiniciar ?? false)
        anchors { right: parent.right; top: parent.top; rightMargin: 4; topMargin: parent.height / 2 - 12 }
        width: 8; height: 8; radius: 4
        color: ActualizadorState.atencion ? Appearance.m3colors.m3error : Appearance.colors.colPrimary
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
        ns: "quickshell:lalo-actualizador"
        content: Component { ActualizadorPanel {} }
    }
}
