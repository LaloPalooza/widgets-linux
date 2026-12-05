pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Un solo puente con tmux, compartido por la barra lateral y el widget de escritorio.
Singleton {
    id: root

    property var tabs: []
    property var lines: []
    property int scroll: 0
    property string error
    property int viewers: 0            // vistas visibles
    property int cols: 60
    property int rows: 24
    property bool sideShowing: false   // la barra manda sobre el tamaño
    readonly property bool desk: saved.desk
    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")

    function send(message) {
        if (bridge.running) bridge.write(JSON.stringify(message) + "\n")
    }
    function resize(c, r) {
        cols = Math.max(20, c)
        rows = Math.max(5, r)
        send({ op: "resize", cols: cols, rows: rows })
    }
    function setDesk(value) {
        saved.desk = value
        file.writeAdapter()
    }

    Process {
        id: bridge
        running: root.viewers > 0     // sin vistas no gasta CPU; tmux conserva todo
        stdinEnabled: true
        command: ["python3", root.base + "/lalo-widgets/term.py"]
        onStarted: root.resize(root.cols, root.rows)
        stdout: SplitParser {
            onRead: data => {
                try {
                    const frame = JSON.parse(data)
                    if (frame.error) { root.error = frame.error; return }
                    root.error = ""
                    root.lines = frame.lines
                    root.scroll = frame.scroll
                    root.tabs = frame.tabs
                } catch (e) {
                    console.warn("[terminal]", e)
                }
            }
        }
    }

    FileView {
        id: file
        path: root.base + "/lalo-widgets/terminal.json"
        watchChanges: true
        onFileChanged: reload()
        JsonAdapter {
            id: saved
            property bool desk: false
        }
    }
}
