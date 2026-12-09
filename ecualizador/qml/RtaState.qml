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
    property var fine: []                              // 1/12 de octava (modos medio y avanzado)
    property var avg: []                               // promedio (modo avanzado)
    readonly property var fineFreqs: Array.from({ length: 120 }, (_, k) => 20 * Math.pow(2, k / 12))
    readonly property var modos: ["basico", "medio", "avanzado"]
    readonly property var nombresModo: ({ basico: "Básico", medio: "Medio", avanzado: "Avanzado" })
    readonly property string modo: modos.indexOf(saved.modo) >= 0 ? saved.modo : "basico"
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
    function setModo(value) {
        if (value === modo) return
        saved.modo = value
        save()
        bands = []; peaks = []; fine = []; avg = []
        analyzer.running = false                       // reinicia rta.py con el modo nuevo
        Qt.callLater(() => analyzer.running = Qt.binding(() => root.viewers > 0))
    }
    function siguienteModo() { setModo(modos[(modos.indexOf(modo) + 1) % modos.length]) }

    Process {
        id: analyzer
        running: root.viewers > 0
        command: ["sh", "-c", 'p="$ILLOGICAL_IMPULSE_VIRTUAL_ENV/bin/python"; [ -x "$p" ] || p=python3; exec "$p" "$1" "$2"',
                  "rta", root.base + "/lalo-widgets/rta.py", root.modo]
        onRunningChanged: if (!running) { root.bands = []; root.peaks = []; root.fine = []; root.avg = [] }
        stdout: SplitParser {
            onRead: data => {
                try {
                    const d = JSON.parse(data)
                    if (d.error) { root.error = d.error; return }
                    root.error = ""
                    if (d.bands) root.bands = d.bands
                    if (d.peaks) root.peaks = d.peaks
                    if (d.fine) root.fine = d.fine
                    if (d.avg) root.avg = d.avg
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
            property string modo: "basico"
            property real x: 700
            property real y: 400
            property real width: 520
            property real height: 260
        }
    }
}
