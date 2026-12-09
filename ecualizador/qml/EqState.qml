pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io

// Estado compartido por la ventana de la barra y el widget del escritorio.
Singleton {
    id: root

    readonly property var freqLabels: ["31", "63", "125", "250", "500", "1k", "2k", "4k", "8k", "16k"]
    readonly property var presets: [
        { name: "Flat",    gains: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0] },
        { name: "Bass",    gains: [6, 5, 4, 2, 0, 0, 0, 0, 0, 0] },
        { name: "Treble",  gains: [0, 0, 0, 0, 0, 1, 2, 4, 5, 6] },
        { name: "Vocal",   gains: [-4, -3, -1, 1, 3, 4, 3, 2, 0, -1] },
        { name: "Pop",     gains: [-1, 1, 3, 4, 3, 0, -1, -1, 1, 2] },
        { name: "Rock",    gains: [5, 4, 2, 0, -2, -1, 2, 3, 4, 4] },
        { name: "Jazz",    gains: [3, 2, 1, 2, -1, -1, 0, 1, 2, 3] },
        { name: "Classic", gains: [4, 3, 2, 1, -1, -1, 0, 2, 3, 3] }
    ]
    readonly property var compPresets: [
        { name: "Suave", threshold: -18, ratio: 2, attack: 20,  release: 200, knee: 6, makeup: 2 },
        { name: "Voz",   threshold: -20, ratio: 3, attack: 8,   release: 150, knee: 4, makeup: 4 },
        { name: "Noche", threshold: -26, ratio: 5, attack: 10,  release: 400, knee: 8, makeup: 7 },
        { name: "Punch", threshold: -16, ratio: 4, attack: 40,  release: 100, knee: 2, makeup: 3 }
    ]
    property bool power: true        // false: se detiene todo el procesamiento
    property bool desk: true         // widget del escritorio visible
    property bool active: false
    property string preset: "Flat"
    property var gains: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    property var comp: ({ on: false, preset: "Suave", threshold: -18, ratio: 2, attack: 20, release: 200, knee: 6, makeup: 2 })
    property bool compAvailable: true
    property bool failed: false
    property bool pending: false

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")

    function setPower(value) { power = value; push() }
    function setDesk(value) { desk = value; push() }
    function setOn(value) { active = value; push() }

    function setGain(index, value) {
        const next = gains.slice()
        next[index] = Math.round(Math.max(-18, Math.min(18, value)) * 2) / 2
        gains = next
        preset = "Manual"
        active = true
        push()
    }

    function usePreset(item) {
        gains = item.gains.slice()
        preset = item.name
        active = true
        push()
    }

    function changeComp(values) {
        comp = Object.assign({}, comp, values)
        push()
    }
    function setCompParam(key, value) {
        const values = { on: true, preset: "Manual" }
        values[key] = value
        changeComp(values)
    }
    function useCompPreset(item) {
        const values = Object.assign({}, item, { on: true, preset: item.name })
        delete values.name
        changeComp(values)
    }

    // Máximo un cambio cada 80 ms, sin perder el último
    function push() { pending = true; if (!throttle.running) throttle.start() }

    function readStatus(output) {
        try { compAvailable = JSON.parse(output).comp } catch (e) {}
    }

    Timer {
        id: throttle
        interval: 80
        onTriggered: {
            if (backend.running) { restart(); return }
            root.pending = false
            backend.command = ["python3", root.base + "/lalo-widgets/eq.py", "set", "--json", JSON.stringify({
                power: root.power, desk: root.desk, on: root.active,
                preset: root.preset, gains: root.gains, comp: root.comp })]
            backend.running = true
        }
    }

    Process {
        id: backend
        stdout: StdioCollector { onStreamFinished: root.readStatus(text) }
        onExited: (code, status) => root.failed = code !== 0
    }

    Process {
        running: true
        command: ["python3", root.base + "/lalo-widgets/eq.py", "status"]
        stdout: StdioCollector { onStreamFinished: root.readStatus(text) }
    }

    FileView {
        path: root.base + "/lalo-widgets/eq.json"
        onLoaded: {
            try {
                const s = JSON.parse(text())
                root.power = s.power ?? true
                root.desk = s.desk ?? true
                root.active = s.on
                root.preset = s.preset
                root.gains = s.gains
                if (s.comp) root.comp = s.comp
            } catch (e) {
                console.warn("[eq] estado ilegible:", e)
            }
        }
    }
}
