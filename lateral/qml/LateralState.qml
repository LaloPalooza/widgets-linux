pragma Singleton
pragma ComponentBehavior: Bound

import qs
import qs.services
import qs.modules.common
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Herramientas del dock de la derecha: cuáles van, en qué orden y sus datos. Se guarda en ~/.config/lalo-widgets/lateral.json.
// Mismas claves que Lateral.TODAS en android/…/DockLateral.kt.
Singleton {
    id: root
    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property int maximo: 7
    readonly property bool hayMascota: mascota.loaded
    readonly property var todas: [
        { id: "cpu", nombre: "Procesador", simbolo: "memory" },
        { id: "ram", nombre: "Memoria", simbolo: "memory_alt" },
        { id: "bateria", nombre: "Batería", simbolo: "battery_full", oculta: !Battery.available },
        { id: "disco", nombre: "Espacio", simbolo: "hard_drive" },
        { id: "volumen", nombre: "Volumen", simbolo: "volume_up" },
        { id: "brillo", nombre: "Brillo", simbolo: "light_mode" },
        { id: "foco", nombre: "Foco", simbolo: "timer", oculta: !hayMascota },
        { id: "pendientes", nombre: "Pendientes", simbolo: "checklist", oculta: !hayMascota },
        { id: "musica", nombre: "Música", simbolo: "music_note" },
        { id: "red", nombre: "Red", simbolo: "wifi" },
        { id: "recientes", nombre: "Ventanas", simbolo: "view_carousel" },
        { id: "captura", nombre: "Captura", simbolo: "screenshot_region", directa: true },
        { id: "bloquear", nombre: "Bloquear", simbolo: "lock", directa: true },
        { id: "sesion", nombre: "Apagar o salir", simbolo: "power_settings_new", directa: true }
    ].filter(h => !h.oculta)
    readonly property var puestas: saved.herramientas.map(k => todas.find(h => h.id === k)).filter(h => h)
    readonly property bool ver: saved.ver
    readonly property bool fijo: saved.modo === "fijo"
    readonly property string modo: saved.modo

    function guardar(l) { saved.herramientas = l; file.writeAdapter() }
    // las que no se ven aquí (sin batería, sin mascota) conservan su lugar
    function alternar(id) {
        const l = [...saved.herramientas]
        if (l.includes(id)) guardar(l.filter(k => k !== id))
        else if (puestas.length < maximo) guardar([...l, id])
    }
    function mover(id, pasos) {
        const vis = puestas.map(h => h.id), i = vis.indexOf(id), n = Math.max(0, Math.min(vis.length - 1, i + pasos))
        if (i < 0 || n === i) return
        vis.splice(i, 1); vis.splice(n, 0, id)
        guardar([...vis, ...saved.herramientas.filter(k => !vis.includes(k))])
    }
    function ponerModo(v) { saved.modo = v; file.writeAdapter() }
    function ponerVer(v) { saved.ver = v; file.writeAdapter() }

    // ---------- acciones ----------
    function ipc(destino, orden) { Quickshell.execDetached(["qs", "-p", Quickshell.shellPath(""), "ipc", "call", destino, orden]) }
    function hacer(id) {
        if (id === "recientes") GlobalStates.overviewOpen = !GlobalStates.overviewOpen
        else if (id === "captura") ipc("region", "screenshot")
        else if (id === "bloquear") ipc("lock", "activate")
        else if (id === "sesion") GlobalStates.sessionOpen = true
    }
    readonly property var monitorBrillo: Brightness.getMonitorForScreen(Quickshell.screens[0])
    function gb(bytes) { const g = (Number(bytes) || 0) / 1073741824; return g >= 1000 ? (g / 1024).toFixed(1) + " TB" : g.toFixed(g >= 100 ? 0 : 1) + " GB" }

    // ---------- ventanas abiertas: la última que usaste va primero ----------
    property var orden: []
    readonly property var ventanas: {
        const l = [...ToplevelManager.toplevels.values], n = v => { const i = orden.indexOf(v); return i < 0 ? 999 : i }
        return l.sort((a, b) => n(a) - n(b))
    }
    Connections {
        target: ToplevelManager
        function onActiveToplevelChanged() { const a = ToplevelManager.activeToplevel; if (a) root.orden = [a, ...root.orden.filter(v => v && v !== a)].slice(0, 30) }
    }

    // ---------- espacio (cada 10 min) ----------
    property real discoTotal: 1
    property real discoUsado: 0
    Process {
        id: df
        command: ["df", "-B1", "--output=used,size", Quickshell.env("HOME") || "/"]
        stdout: StdioCollector { onStreamFinished: { const n = text.trim().split("\n").pop().trim().split(/\s+/).map(Number); if (n[1] > 0) { root.discoUsado = n[0]; root.discoTotal = n[1] } } }
    }
    Timer { interval: 600000; repeat: true; running: root.ver; triggeredOnStart: true; onTriggered: df.running = true }

    // ---------- red (solo con su detalle abierto) ----------
    property bool viendoRed: false
    property real bajada: 0
    property real subida: 0
    property var hBajada: []
    property var antes: null
    onViendoRedChanged: { antes = null; if (viendoRed) leerRed() }
    function leerRed() {
        redes.reload()
        let r = 0, t = 0
        for (const l of redes.text().split("\n")) {
            const m = l.match(/^\s*([^:]+):\s*(.+)$/)
            if (!m || m[1] === "lo" || /^(veth|docker|br-|virbr|tun|tap|wg)/.test(m[1])) continue
            const n = m[2].trim().split(/\s+/); r += Number(n[0]); t += Number(n[8])
        }
        const ya = Date.now()
        if (antes && ya > antes[0]) {
            bajada = Math.max(0, (r - antes[1]) * 1000 / (ya - antes[0])); subida = Math.max(0, (t - antes[2]) * 1000 / (ya - antes[0]))
            hBajada = [...hBajada, bajada].slice(-40)
        }
        antes = [ya, r, t]
    }
    function velocidad(b) { return b >= 1048576 ? (b / 1048576).toFixed(1) + " MB/s" : b >= 1024 ? Math.round(b / 1024) + " KB/s" : Math.round(b) + " B/s" }
    FileView { id: redes; path: "/proc/net/dev"; blockLoading: true }
    Timer { interval: 1500; repeat: true; running: root.viendoRed; onTriggered: root.leerRed() }

    // ---------- foco y pendientes: los datos de la mascota, si está instalada ----------
    property var datos: ({})
    readonly property var foco: datos.foco ?? null
    readonly property var pendientes: datos.pendientes ?? []
    property real ahora: Date.now() / 1000
    readonly property int falta: foco ? Math.max(0, Math.round(foco.fin - (foco.pausado || ahora))) : 0
    readonly property string textoFoco: foco ? Math.floor(falta / 60) + ":" + String(falta % 60).padStart(2, "0") : "Foco"
    readonly property int focoHoy: (datos.focos ?? {})[Qt.formatDate(new Date(ahora * 1000), "yyyy-MM-dd")] ?? 0
    Timer { interval: 1000; repeat: true; running: root.ver && root.foco !== null; onTriggered: root.ahora = Date.now() / 1000 }
    function mandar(args) { Quickshell.execDetached(["python3", base + "/lalo-widgets/mascota.py", ...args]) }
    FileView { id: mascota; path: root.base + "/lalo-widgets/mascota.py" }
    FileView {
        id: fDatos
        path: (Quickshell.env("XDG_DATA_HOME") || (Quickshell.env("HOME") + "/.local/share")) + "/lalo-widgets/mascota/datos.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { try { root.datos = JSON.parse(text()); root.ahora = Date.now() / 1000 } catch (e) { } }
    }

    // [anillo 0..1 o -1, lo que dice abajo, aviso]
    function dato(id) {
        const p = v => Math.round(v * 100) + "%"
        switch (id) {
        case "cpu": return [ResourceUsage.cpuUsage, p(ResourceUsage.cpuUsage), false]
        case "ram": return [ResourceUsage.memoryUsedPercentage, p(ResourceUsage.memoryUsedPercentage), ResourceUsage.memoryUsedPercentage > 0.92]
        case "bateria": return [Battery.percentage, p(Battery.percentage), Battery.isLowAndNotCharging]
        case "disco": return [discoUsado / discoTotal, p(discoUsado / discoTotal), discoUsado / discoTotal > 0.92]
        case "volumen": return [Math.min(1, Audio.value), Audio.sink?.audio.muted ? "Mudo" : p(Audio.value), false]
        case "brillo": return [monitorBrillo?.brightness ?? 0, p(monitorBrillo?.brightness ?? 0), false]
        case "foco": return [foco ? 1 - falta / Math.max(1, foco.minutos * 60) : 0, textoFoco, false]
        case "pendientes": { const h = pendientes.filter(x => x.hecho).length; return [pendientes.length ? h / pendientes.length : 0, h + "/" + pendientes.length, false] }
        case "musica": return [-1, MprisController.isPlaying ? "Suena" : "Pausa", false]
        case "red": return [-1, "Red", false]
        case "recientes": return [-1, String(ventanas.length), false]
        }
        return [-1, "", false]
    }

    FileView {
        id: file
        path: root.base + "/lalo-widgets/lateral.json"
        watchChanges: true
        onFileChanged: reload()
        JsonAdapter {
            id: saved
            property bool ver: true
            property string modo: "auto"        // auto: se asoma; fijo: siempre a la vista y con su propio espacio
            property list<string> herramientas: ["cpu", "ram", "bateria", "volumen", "foco", "musica", "recientes"]
        }
    }
}
