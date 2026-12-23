pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io

// Fotos de todas las fuentes, la que se muestra y las tareas (Drive, Google Fotos).
Singleton {
    id: root

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property string script: base + "/lalo-widgets/fotos.py"
    readonly property alias ajustes: saved
    property var fotos: []                 // [{ ruta, fuente }]
    readonly property var visibles: fotos.filter(f => !saved.excluidas.includes(f.ruta))
    property string actual: ""
    property var historial: []
    property bool pausa: false
    property bool cargando: false
    property string tarea: ""              // nombre de la tarea en curso
    property string mensaje: ""
    property var drive: ({ drive: "?", copias: 0 })
    property var google: ({ credenciales: false, sesion: false, copias: 0 })
    property var mezcla: []                // orden aleatorio sin repetir hasta agotar

    function url(ruta) { return ruta ? "file://" + ruta.split("/").map(encodeURIComponent).join("/") : "" }
    function poner(clave, valor) { saved[clave] = valor; guardar.restart() }

    function siguiente() {
        const lista = visibles
        if (!lista.length) { actual = ""; return }
        let m = mezcla.filter(r => lista.some(f => f.ruta === r))
        if (!m.length) {
            m = lista.map(f => f.ruta)
            for (let i = m.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [m[i], m[j]] = [m[j], m[i]] }
            if (m.length > 1 && m[0] === actual) m.push(m.shift())
        }
        if (actual) historial = [...historial, actual].slice(-50)
        actual = m.shift()
        mezcla = m
        reloj.restart()
    }
    function anterior() {
        if (!historial.length) return
        mezcla = [actual, ...mezcla]
        actual = historial[historial.length - 1]
        historial = historial.slice(0, -1)
        reloj.restart()
    }
    function mostrar(ruta) {
        if (actual) historial = [...historial, actual].slice(-50)
        actual = ruta
        reloj.restart()
    }
    function excluir(ruta, si) {
        const lista = saved.excluidas.filter(r => r !== ruta)
        if (si) lista.push(ruta)
        poner("excluidas", lista)
        if (si && ruta === actual) siguiente()
    }
    function agregarCarpeta(ruta) {
        ruta = ruta.trim().replace(/\/+$/, "")
        if (!ruta || saved.carpetas.includes(ruta)) return
        poner("carpetas", [...saved.carpetas, ruta])
        recargar.restart()
    }
    function quitarCarpeta(ruta) {
        poner("carpetas", saved.carpetas.filter(r => r !== ruta))
        recargar.restart()
    }
    function listar() { if (!lista.running) lista.running = true }
    function correr(orden, args) {
        if (tareas.running) return
        tarea = orden
        mensaje = ""
        tareas.command = ["python3", script, orden, ...(args ?? [])]
        tareas.running = true
    }
    function estados() {
        if (!estado.running) estado.running = true
    }

    Timer { id: guardar; interval: 300; onTriggered: file.writeAdapter() }
    Timer { id: recargar; interval: 500; onTriggered: root.listar() }
    Timer {                                    // cambio automático
        id: reloj
        interval: Math.max(5, saved.intervalo) * 1000
        running: !root.pausa && root.visibles.length > 1
        repeat: true
        onTriggered: root.siguiente()
    }
    Timer { interval: 15 * 60 * 1000; running: true; repeat: true; onTriggered: root.listar() }

    Process {
        id: lista
        command: ["python3", root.script, "listar"]
        onRunningChanged: root.cargando = running
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.fotos = JSON.parse(text.trim().split("\n").pop()).fotos ?? []
                    if (!root.actual || !root.fotos.some(f => f.ruta === root.actual)) root.siguiente()
                } catch (e) {
                    console.warn("[fotos]", e)
                }
            }
        }
    }
    Process {
        id: tareas
        stdout: SplitParser {
            onRead: data => {
                try {
                    const d = JSON.parse(data)
                    root.mensaje = d.error ?? d.estado ?? (d.ok ? "Listo" : root.mensaje)
                } catch (e) {}
            }
        }
        onExited: { root.tarea = ""; root.listar(); root.estados() }
    }
    Process {
        id: estado
        command: ["sh", "-c", `python3 "${root.script}" drive-estado; python3 "${root.script}" fotos-estado`]
        stdout: SplitParser {
            onRead: data => {
                try {
                    const d = JSON.parse(data)
                    if (d.drive) root.drive = d
                    if (d.credenciales !== undefined) root.google = d
                } catch (e) {}
            }
        }
    }
    Process {                                   // selector de carpeta del sistema
        id: selector
        command: ["python3", root.script, "elegir-carpeta"]
        stdout: SplitParser {
            onRead: data => {
                try {
                    const d = JSON.parse(data)
                    if (d.carpeta) root.agregarCarpeta(d.carpeta)
                    if (d.error) root.mensaje = d.error
                } catch (e) {}
            }
        }
    }
    function elegirCarpeta() { if (!selector.running) selector.running = true }

    FileView {
        id: file
        path: root.base + "/lalo-widgets/fotos.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: root.listar()
        onLoadFailed: error => {
            if (error !== FileViewError.FileNotFound) return
            saved.carpetas = [Quickshell.env("HOME") + "/Imágenes"]
            writeAdapter()
            root.listar()
        }
        JsonAdapter {
            id: saved
            property list<string> carpetas: []
            property list<string> excluidas: []
            property bool driveActivo: true
            property string driveCarpeta: "Fotos"
            property bool googleFotosActivo: true
            property bool escritorio: true        // widget en el escritorio
            property real intervalo: 60           // segundos entre fotos
            property real ancho: 380              // px del widget
            property bool recortar: true          // true: llena el marco; false: foto completa
            property bool nombre: false           // mostrar el nombre de la foto
        }
    }
}
