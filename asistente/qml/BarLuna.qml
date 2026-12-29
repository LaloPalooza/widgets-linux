pragma ComponentBehavior: Bound

import qs.modules.ii.asistente
import qs.modules.ii.lalo
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Icono de Luna en la barra. Clic: abre el panel (no se cierra al quitar el mouse, para poder escribir).
// Al oír «Oye Luna» el panel se abre solo y se cierra 8 s después de terminar si no lo tocas.
Item {
    id: root

    property bool open: false
    property bool porVoz: false          // abierto por «Oye Luna»: se cierra solo
    onOpenChanged: if (!open) porVoz = false
    implicitWidth: 32
    implicitHeight: Appearance.sizes.baseBarHeight
    Component.onCompleted: Secciones.agregar({ id: "luna", titulo: "Luna (asistente)", simbolo: "bedtime",
                                               url: Qt.resolvedUrl("LunaAjustes.qml"), orden: 30 })

    Connections {
        target: LunaState
        function onOyoPalabra() { if (!root.open) root.porVoz = true; root.open = true; auto.stop() }
        function onEstadoChanged() {
            if (root.open && root.porVoz && ["escuchando", "sin_microfono", "solo_texto"].includes(LunaState.estado)) auto.restart()
        }
    }
    Timer { id: auto; interval: 8000; onTriggered: if (root.porVoz && !popup.hovered && !LunaState.accion) root.open = false }

    Rectangle {
        anchors.centerIn: parent
        width: 28; height: 28; radius: 14
        color: root.open ? Appearance.colors.colSecondaryContainer : "transparent"
        Behavior on color { ColorAnimation { duration: 200 } }
    }
    Rectangle {      // halo: late mientras te oye, piensa o habla
        anchors.centerIn: parent
        width: 28; height: 28; radius: 14
        color: "transparent"
        border.width: 2
        border.color: Appearance.colors.colPrimary
        visible: ["oyendo", "pensando", "hablando", "esperando"].includes(LunaState.estado)
        SequentialAnimation on opacity {
            running: parent.visible
            loops: Animation.Infinite
            NumberAnimation { to: 0.2; duration: 600; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1; duration: 600; easing.type: Easing.InOutSine }
        }
    }
    MaterialSymbol {
        anchors.centerIn: parent
        text: "bedtime"
        fill: LunaState.estado === "escuchando" || LunaState.estado === "oyendo" ? 1 : 0
        iconSize: Appearance.font.pixelSize.larger
        opacity: LunaState.conectada ? 1 : 0.4
        color: root.open ? Appearance.colors.colOnSecondaryContainer : Appearance.colors.colOnLayer0
    }

    MouseArea {
        anchors.fill: parent
        onClicked: { root.porVoz = false; root.open = !root.open }
    }

    LiquidPopup {
        id: popup
        open: root.open
        cerrarFuera: root.open && !root.porVoz
        onClicFuera: root.open = false
        anchorItem: root
        ns: "quickshell:lalo-luna"
        teclado: WlrKeyboardFocus.OnDemand
        content: Component { LunaPanel { onCerrar: root.open = false } }
    }

    IpcHandler {                    // qs -c ii ipc call luna toggle   (atajo de teclado)
        target: "luna"
        function toggle(): void { root.open = !root.open }
        function abrir(): void { root.open = true }
    }
}
