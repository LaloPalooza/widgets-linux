pragma ComponentBehavior: Bound

import qs.modules.ii.pozolphone
import qs.modules.ii.lalo
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Globo de PozolPhone en la barra (cerca del centro). Al pasar el mouse gotea el desplegable con el celular.
// Clic: lo deja abierto. Arrastrar archivos sobre el globo los manda al celular.
Item {
    id: root

    property bool open: false
    property bool fijo: false            // abierto con clic: no se cierra al quitar el mouse
    onOpenChanged: if (!open) fijo = false
    implicitWidth: 32
    implicitHeight: Appearance.sizes.baseBarHeight
    Component.onCompleted: Secciones.agregar({ id: "pozolphone", titulo: "PozolPhone (celular)", simbolo: "language",
                                               url: Qt.resolvedUrl("PozolAjustes.qml"), orden: 26 })

    Rectangle {
        anchors.centerIn: parent
        width: 28; height: 28; radius: 14
        color: root.open || soltar.containsDrag ? Appearance.colors.colSecondaryContainer : "transparent"
        Behavior on color { ColorAnimation { duration: 200 } }
    }
    Rectangle {      // halo mientras suena el celular
        anchors.centerIn: parent
        width: 28; height: 28; radius: 14
        color: "transparent"
        border.width: 2
        border.color: Appearance.colors.colPrimary
        visible: PozolState.llamada?.evento === "ringing"
        SequentialAnimation on scale {
            running: parent.visible
            loops: Animation.Infinite
            NumberAnimation { to: 1.25; duration: 450; easing.type: Easing.OutSine }
            NumberAnimation { to: 1; duration: 450; easing.type: Easing.InSine }
        }
    }
    MaterialSymbol {
        anchors.centerIn: parent
        text: soltar.containsDrag ? "upload" : PozolState.llamada ? "call" : "language"
        fill: PozolState.enLinea ? 1 : 0
        iconSize: Appearance.font.pixelSize.larger
        opacity: PozolState.enLinea ? 1 : 0.4
        color: root.open ? Appearance.colors.colOnSecondaryContainer : Appearance.colors.colOnLayer0
    }
    Rectangle {      // punto: hay notificaciones del celular
        visible: PozolState.enLinea && PozolState.notificaciones.length > 0 && !root.open
        anchors { right: parent.right; top: parent.top; rightMargin: 4; topMargin: parent.height / 2 - 13 }
        width: 7; height: 7; radius: 4
        color: Appearance.colors.colPrimary
    }

    MouseArea {
        id: trigger
        anchors.fill: parent
        hoverEnabled: true
        onEntered: openDelay.restart()
        onExited: openDelay.stop()
        onClicked: { root.fijo = !root.fijo || !root.open; root.open = root.fijo }
    }
    DropArea {
        id: soltar
        anchors.fill: parent
        keys: ["text/uri-list"]
        onDropped: drop => {
            const rutas = drop.urls.map(u => u.toString()).filter(u => u.startsWith("file://"))
            if (rutas.length) PozolState.enviar({ t: "enviar_archivos", rutas: rutas })
            drop.accept()
        }
    }

    Timer { id: openDelay; interval: 120; onTriggered: root.open = true }
    Timer {
        interval: 350
        running: root.open && !root.fijo && !trigger.containsMouse && !popup.hovered && !popup.busy
        onTriggered: root.open = false
    }

    LiquidPopup {
        id: popup
        open: root.open
        cerrarFuera: root.fijo
        onClicFuera: root.open = false
        anchorItem: root
        ns: "quickshell:lalo-pozolphone"
        teclado: WlrKeyboardFocus.OnDemand
        content: Component { PozolPanel { onCerrar: root.open = false } }
    }

    IpcHandler {                    // qs -c ii ipc call pozolphone portapapeles   (atajo Super+Alt+V)
        target: "pozolphone"
        function toggle(): void { root.fijo = !root.open; root.open = !root.open }
        function portapapeles(): void { PozolState.pestana = "portapapeles"; root.fijo = true; root.open = true }
    }
}
