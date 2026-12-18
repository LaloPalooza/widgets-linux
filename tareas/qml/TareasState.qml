pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io

// Datos de tareas.py. El muestreo de procesos solo corre mientras la pestaña Procesos está a la vista.
Singleton {
    id: root

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property string script: base + "/lalo-widgets/tareas.py"
    property var procesos: []
    property int nucleos: 1
    property var inicio: []
    property bool cargandoInicio: false
    property int viewers: 0            // vistas de la pestaña Procesos
    property string mensaje: ""
    property bool error: false
    property var pendientes: []        // órdenes en cola (una a la vez)

    function avisar(texto, esError) {
        mensaje = texto
        error = esError
        olvidar.restart()
    }
    function orden(args) {
        pendientes = pendientes.concat([args])
        if (!ejecutor.running) siguiente()
    }
    function siguiente() {
        if (!pendientes.length) return
        ejecutor.args = pendientes[0]
        pendientes = pendientes.slice(1)
        ejecutor.running = true
    }
    function finalizar(pid) { orden(["senal", String(pid), "TERM"]) }
    function forzar(pid) { orden(["senal", String(pid), "KILL"]) }
    function bajarPrioridad(pid) { orden(["prioridad", String(pid)]) }
    function ubicacion(pid) { orden(["ubicacion", String(pid)]) }
    function cargarInicio() { cargandoInicio = true; orden(["inicio"]) }
    function ponerInicio(id, activo) { orden(["inicio-poner", id, activo ? "1" : "0"]); cargarInicio() }
    function nuevaTarea(cmd) {
        if (!cmd.trim()) return
        Quickshell.execDetached(["sh", "-c", cmd])
        avisar("Iniciado: " + cmd, false)
    }

    Process {
        id: muestreo
        running: root.viewers > 0
        command: ["python3", root.script, "procesos"]
        onRunningChanged: if (!running) root.procesos = []
        stdout: SplitParser {
            onRead: data => {
                try {
                    const d = JSON.parse(data)
                    if (d.error) { root.avisar(d.error, true); return }
                    root.nucleos = d.nucleos
                    root.procesos = d.procesos
                } catch (e) {
                    console.warn("[tareas]", e)
                }
            }
        }
    }

    Process {
        id: ejecutor
        property var args: []
        command: ["python3", root.script].concat(args)
        onExited: root.siguiente()
        stdout: SplitParser {
            onRead: data => {
                try {
                    const d = JSON.parse(data)
                    if (d.inicio) { root.inicio = d.inicio; root.cargandoInicio = false }
                    else if (d.carpeta) Quickshell.execDetached(["xdg-open", d.carpeta])
                    else if (d.error) root.avisar(d.error, true)
                    else if (d.mensaje) root.avisar(d.mensaje, false)
                } catch (e) {
                    console.warn("[tareas]", e)
                }
            }
        }
    }
    Timer { id: olvidar; interval: 6000; onTriggered: root.mensaje = "" }
}
