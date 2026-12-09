pragma ComponentBehavior: Bound

import qs.modules.ii.spotify
import qs.modules.ii.lalo
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import Quickshell.Io
import Quickshell.Services.Mpris
import Quickshell.Wayland

// Icono redondo de Spotify junto al de música. Al pasar el mouse gotea el desplegable (fila, playlists o buscar).
// Clic: lo deja abierto. Atajo: Super+Alt+P.
Item {
    id: root

    property bool open: false
    property bool fijo: false
    onOpenChanged: if (!open) fijo = false
    implicitWidth: 32
    implicitHeight: Appearance.sizes.baseBarHeight
    Component.onCompleted: Secciones.agregar({ id: "spotify", titulo: "Spotify (fila y playlists)", simbolo: "queue_music",
                                               url: Qt.resolvedUrl("SpotifyAjustes.qml"), orden: 22 })

    Rectangle {
        anchors.centerIn: parent
        width: 28; height: 28; radius: 14
        color: root.open ? Appearance.colors.colSecondaryContainer : "transparent"
        Behavior on color { ColorAnimation { duration: 200 } }
    }
    MaterialSymbol {
        anchors.centerIn: parent
        text: "queue_music"
        fill: SpotifyState.jugador?.playbackState === MprisPlaybackState.Playing ? 1 : 0
        iconSize: Appearance.font.pixelSize.larger
        opacity: SpotifyState.abierto ? 1 : 0.45
        color: root.open ? Appearance.colors.colOnSecondaryContainer : Appearance.colors.colOnLayer0
    }

    MouseArea {
        id: trigger
        anchors.fill: parent
        hoverEnabled: true
        onEntered: openDelay.restart()
        onExited: openDelay.stop()
        onClicked: { root.fijo = !root.fijo || !root.open; root.open = root.fijo }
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
        ns: "quickshell:lalo-spotify"
        teclado: WlrKeyboardFocus.OnDemand
        content: Component { SpotifyPanel {} }
    }

    IpcHandler {                    // qs -c ii ipc call spotify toggle
        target: "spotify"
        function toggle(): void { root.fijo = !root.open; root.open = !root.open }
        function vista(nombre: string): void { SpotifyState.vista = nombre; root.fijo = true; root.open = true }
    }
}
