pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io

// Analizador de espectro (RTA). rta.py solo corre mientras alguna vista lo muestra.
Singleton {
    id: root

    readonly property var labels: ["20", "", "", "40", "", "", "80", "", "", "160", "", "", "315", "", "", "630", "", "",
                                   "1.2k", "", "", "2.5k", "", "", "5k", "", "", "10k", "", "", "20k"]
    property var bands: []
    property var peaks: []
    property string error: ""
    property int viewers: 0
    readonly property bool show: saved.show            // visible dentro del panel del ecualizador
    readonly property bool floating: saved.floating    // en su propia ventana
    readonly property bool onTop: saved.onTop          // ventana siempre al frente
    readonly property alias win: saved
    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")

    function setShow(value) { saved.show = value; save() }
    function setFloating(value) { saved.floating = value; if (!value) saved.onTop = false; save() }
    function setOnTop(value) { saved.onTop = value; if (value) saved.floating = true; save() }
    function save() { file.writeAdapter() }

    Process {
        id: analyzer
        running: root.viewers > 0
        command: ["sh", "-c", 'p="$ILLOGICAL_IMPULSE_VIRTUAL_ENV/bin/python"; [ -x "$p" ] || p=python3; exec "$p" "$1"',
                  "rta", root.base + "/lalo-widgets/rta.py"]
        onRunningChanged: if (!running) { root.bands = []; root.peaks = [] }
        stdout: SplitParser {
            onRead: data => {
                try {
                    const d = JSON.parse(data)
                    if (d.error) { root.error = d.error; return }
                    root.error = ""
                    root.bands = d.bands
                    root.peaks = d.peaks
                } catch (e) {
                    console.warn("[rta]", e)
                }
            }
        }
    }

    FileView {
        id: file
        path: root.base + "/lalo-widgets/rta.json"
        onLoadFailed: error => { if (error === FileViewError.FileNotFound) root.save() }
        JsonAdapter {
            id: saved
            property bool show: true
            property bool floating: false
            property bool onTop: false
            property real x: 700
            property real y: 400
            property real width: 520
            property real height: 260
        }
    }
}
