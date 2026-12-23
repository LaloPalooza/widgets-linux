pragma ComponentBehavior: Bound

import qs
import qs.services
import qs.modules.ii.lalo
import qs.modules.ii.multimedia
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland

// Sustituye a MediaControls de end-4. Conserva sus atajos (Super+M) e IPC.
Scope {
    id: root

    property bool visited: false
    readonly property bool inside: popup.hovered || popup.busy || MediaState.anchorHovered
    onInsideChanged: if (inside) visited = true

    Connections {
        target: GlobalStates
        function onMediaControlsOpenChanged() { root.visited = root.inside }
    }
    // Se cierra solo después de que el mouse estuvo encima y salió
    Timer {
        interval: 400
        running: GlobalStates.mediaControlsOpen && root.visited && !root.inside
        onTriggered: GlobalStates.mediaControlsOpen = false
    }

    LiquidPopup {
        id: popup
        open: GlobalStates.mediaControlsOpen
        cerrarFuera: GlobalStates.mediaControlsOpen
        onClicFuera: root.show(false)
        anchorItem: MediaState.anchor
        ns: "quickshell:lalo-media"
        content: Component { MediaView {} }
    }

    function show(value) {
        GlobalStates.mediaControlsOpen = value
        if (value) Notifications.timeoutAll()
    }

    IpcHandler {
        target: "mediaControls"
        function toggle(): void { root.show(!GlobalStates.mediaControlsOpen) }
        function open(): void { root.show(true) }
        function close(): void { root.show(false) }
    }
    GlobalShortcut {
        name: "mediaControlsToggle"
        description: "Toggles media controls on press"
        onPressed: root.show(!GlobalStates.mediaControlsOpen)
    }
    GlobalShortcut {
        name: "mediaControlsOpen"
        description: "Opens media controls on press"
        onPressed: root.show(true)
    }
    GlobalShortcut {
        name: "mediaControlsClose"
        description: "Closes media controls on press"
        onPressed: root.show(false)
    }
}
