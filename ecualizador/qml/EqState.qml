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
    // Modo paramétrico: 10 filtros libres (eq.py PARAM tiene los mismos valores iniciales)
    property string modo: "grafico"
    property var param: [
        { tipo: "highpass", freq: 30, q: 0.71, gain: 0, on: false },
        { tipo: "lowshelf", freq: 80, q: 0.71, gain: 0, on: true },
        { tipo: "peaking", freq: 160, q: 1, gain: 0, on: true },
        { tipo: "peaking", freq: 400, q: 1, gain: 0, on: true },
        { tipo: "peaking", freq: 1000, q: 1, gain: 0, on: true },
        { tipo: "peaking", freq: 2500, q: 1, gain: 0, on: true },
        { tipo: "peaking", freq: 5000, q: 1, gain: 0, on: true },
        { tipo: "peaking", freq: 8000, q: 1, gain: 0, on: true },
        { tipo: "highshelf", freq: 10000, q: 0.71, gain: 0, on: true },
        { tipo: "lowpass", freq: 18000, q: 0.71, gain: 0, on: false }
    ]
    readonly property var tipos: ["peaking", "lowshelf", "highshelf", "lowpass", "highpass", "notch", "bandpass"]
    readonly property var nombresTipo: ({ peaking: "Campana", lowshelf: "Shelf graves", highshelf: "Shelf agudos",
        lowpass: "Pasa bajos", highpass: "Pasa altos", notch: "Muesca", bandpass: "Pasa banda" })
    readonly property var conGanancia: ["peaking", "lowshelf", "highshelf"]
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

    function setModo(value) { modo = value; active = true; push() }
    function setBand(index, values) {
        const next = param.slice()
        const b = Object.assign({}, next[index], values)
        b.freq = Math.round(Math.max(20, Math.min(20000, b.freq)))
        b.q = Math.round(Math.max(0.1, Math.min(10, b.q)) * 100) / 100
        b.gain = Math.round(Math.max(-18, Math.min(18, b.gain)) * 2) / 2
        next[index] = b
        param = next
        active = true
        push()
    }
    function resetParam() {
        param = param.map((b, i) => Object.assign({}, b, { gain: 0 }))
        push()
    }

    // Respuesta en dB de los filtros RBJ (igual que eq.py) para dibujar la curva
    function biquad(t, f0, q, g) {
        const a = Math.pow(10, g / 40), w = 2 * Math.PI * f0 / 48000, cw = Math.cos(w), al = Math.sin(w) / (2 * q)
        if (t === "peaking") return [1 + al * a, -2 * cw, 1 - al * a, 1 + al / a, -2 * cw, 1 - al / a]
        if (t === "lowpass") return [(1 - cw) / 2, 1 - cw, (1 - cw) / 2, 1 + al, -2 * cw, 1 - al]
        if (t === "highpass") return [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2, 1 + al, -2 * cw, 1 - al]
        if (t === "notch") return [1, -2 * cw, 1, 1 + al, -2 * cw, 1 - al]
        if (t === "bandpass") return [al, 0, -al, 1 + al, -2 * cw, 1 - al]
        const s = 2 * Math.sqrt(a) * al
        if (t === "lowshelf") return [a * ((a + 1) - (a - 1) * cw + s), 2 * a * ((a - 1) - (a + 1) * cw),
            a * ((a + 1) - (a - 1) * cw - s), (a + 1) + (a - 1) * cw + s, -2 * ((a - 1) + (a + 1) * cw),
            (a + 1) + (a - 1) * cw - s]
        return [a * ((a + 1) + (a - 1) * cw + s), -2 * a * ((a - 1) + (a + 1) * cw), a * ((a + 1) + (a - 1) * cw - s),
            (a + 1) - (a - 1) * cw + s, 2 * ((a - 1) - (a + 1) * cw), (a + 1) - (a - 1) * cw - s]
    }
    function bandDb(b, f) {
        if (!b.on) return 0
        const c = biquad(b.tipo, b.freq, b.q, b.gain), w = 2 * Math.PI * f / 48000
        const cr = Math.cos(w), ci = -Math.sin(w), c2r = Math.cos(2 * w), c2i = -Math.sin(2 * w)
        const nr = c[0] + c[1] * cr + c[2] * c2r, ni = c[1] * ci + c[2] * c2i
        const dr = c[3] + c[4] * cr + c[5] * c2r, di = c[4] * ci + c[5] * c2i
        return 10 * Math.log10(Math.max(1e-18, (nr * nr + ni * ni) / (dr * dr + di * di)))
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
                preset: root.preset, gains: root.gains, comp: root.comp, modo: root.modo, param: root.param })]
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
                if (s.modo) root.modo = s.modo
                if (s.param && s.param.length === 10) root.param = s.param
            } catch (e) {
                console.warn("[eq] estado ilegible:", e)
            }
        }
    }
}
