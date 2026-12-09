pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Datos de sistema.py. Solo corre mientras hay una vista abierta (o una extracción en curso).
Singleton {
    id: root

    property var cpu: ({ total: 0, threads: [] })
    property var memory: ({ total: 0, used: 0 })
    property var temps: []
    property var info: ({ model: "", maxGhz: null })
    property var load: ({ avg: [0, 0, 0], running: 0, tasks: 0, uptime: null })
    property var procs: ({ top: [], processes: 0, threads: 0 })
    property var batteries: []
    property var drives: []
    property var messages: ({})        // disco -> { state, message }
    property int viewers: 0
    property bool ejecting: false      // hasta que termine TODA la tanda
    readonly property bool desk: saved.desk
    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")

    function size(bytes) {
        const gb = (Number(bytes) || 0) / 1073741824
        return gb >= 1000 ? (gb / 1024).toFixed(1) + " TB" : gb.toFixed(gb >= 100 ? 0 : 1) + " GB"
    }
    function send(message) {
        if (!bridge.running || ejecting) return
        ejecting = true
        bridge.write(JSON.stringify(message) + "\n")
    }
    function eject(name) { send({ op: "eject", drive: name }) }
    function ejectAll() { send({ op: "ejectAll" }) }
    function setDesk(value) {
        saved.desk = value
        file.writeAdapter()
    }

    Process {
        id: bridge
        running: root.viewers > 0 || root.ejecting
        stdinEnabled: true
        command: ["python3", root.base + "/lalo-widgets/sistema.py"]
        onExited: root.ejecting = false
        stdout: SplitParser {
            onRead: data => {
                try {
                    const d = JSON.parse(data)
                    if (d.info) root.info = d.info
                    if (d.cpu) { root.cpu = d.cpu; root.memory = d.memory; root.temps = d.temps; root.batteries = d.batteries }
                    if (d.load) { root.load = d.load; root.procs = d.procs }
                    if (d.drives) root.drives = d.drives
                    if (d.eject) {
                        const next = Object.assign({}, root.messages)
                        next[d.eject.drive] = d.eject
                        root.messages = next
                        forget.restart()
                    }
                    if (d.done) root.ejecting = false
                } catch (e) {
                    console.warn("[sistema]", e)
                }
            }
        }
    }
    Timer { id: forget; interval: 10000; onTriggered: if (!root.ejecting) root.messages = ({}) }

    FileView {
        id: file
        path: root.base + "/lalo-widgets/sistema.json"
        watchChanges: true
        onFileChanged: reload()
        JsonAdapter {
            id: saved
            property bool desk: false
        }
    }
}
