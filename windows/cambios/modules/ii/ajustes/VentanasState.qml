pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Windows: tipo de ventanas y juego de atajos. Los archivos los comparten estos botones, el atajo y nucleo/escolta.py.
Singleton {
    id: root

    property string mode: "clasicas"
    property string atajos: "windows"
    readonly property bool scrolling: mode === "desplazables"
    readonly property string base: (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")) + "/lalo-widgets"

    function set(value) {
        if (value === mode) return
        mode = value
        Quickshell.execDetached(["sh", base + "/ventanas.sh", value])
        check.restart()
    }

    function setAtajos(value) {
        if (value === atajos) return
        atajos = value
        Quickshell.execDetached(["sh", base + "/atajos.sh", value])
    }

    FileView {
        id: fileAtajos
        path: root.base + "/atajos"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: root.atajos = text().trim() === "linux" ? "linux" : "windows"
        onLoadFailed: root.atajos = "windows"
    }

    Timer { id: check; interval: 1200; onTriggered: file.reload() }   // confirma lo que quedó guardado

    FileView {
        id: file
        path: root.base + "/ventanas"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: root.mode = ["mosaico", "desplazables"].includes(text().trim()) ? text().trim() : "clasicas"
        onLoadFailed: root.mode = "clasicas"
    }
}
