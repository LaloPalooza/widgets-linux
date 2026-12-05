pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Modo de ventanas. El archivo lo comparten este botón, el atajo de teclado y Hyprland.
Singleton {
    id: root

    property string mode: "clasicas"
    readonly property bool scrolling: mode === "desplazables"
    readonly property string base: (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")) + "/lalo-widgets"

    function set(value) {
        if (value === mode) return
        mode = value
        Quickshell.execDetached(["sh", base + "/ventanas.sh", value])
        check.restart()
    }

    Timer { id: check; interval: 1200; onTriggered: file.reload() }   // confirma lo que quedó guardado

    FileView {
        id: file
        path: root.base + "/ventanas"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: root.mode = text().trim() === "desplazables" ? "desplazables" : "clasicas"
        onLoadFailed: root.mode = "clasicas"
    }
}
