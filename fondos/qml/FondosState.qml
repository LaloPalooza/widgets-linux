pragma Singleton
pragma ComponentBehavior: Bound

import qs.services
import QtQuick
import Quickshell
import Quickshell.Io

// Datos del selector de fondos (fondos.py). Aplicar usa el servicio Wallpapers de end-4: cambia también los colores.
Singleton {
    id: root

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property string script: base + "/lalo-widgets/fondos.py"
    property bool abierta: false
    property var resultados: []
    property var locales: []
    property string consulta: ""
    property int pagina: 0
    property int ultima: 0
    property bool buscando: false
    property string descargando: ""      // id en descarga
    property bool aplicarAlTerminar: false
    property string mensaje: ""
    property bool error: false

    function avisar(texto, esError) { mensaje = texto; error = esError; olvidar.restart() }
    function buscar(texto) {
        consulta = texto
        resultados = []
        pagina = 0
        mas()
    }
    function mas() {
        if (busqueda.running) return
        buscando = true
        busqueda.command = ["python3", script, "buscar", consulta, String(pagina + 1)]
        busqueda.running = true
    }
    function cargarLocales() { lista.running = true }
    function descargar(id, aplicar) {
        if (descarga.running) return
        descargando = id
        aplicarAlTerminar = aplicar
        descarga.command = ["python3", script, "instalar", id]
        descarga.running = true
    }
    function aplicar(ruta) {
        Wallpapers.apply(ruta)
        avisar("Fondo aplicado", false)
    }

    Process {
        id: busqueda
        stdout: StdioCollector {
            onStreamFinished: {
                root.buscando = false
                try {
                    const d = JSON.parse(text)
                    if (d.error) { root.avisar(d.error, true); return }
                    root.resultados = root.resultados.concat(d.resultados)
                    root.pagina = d.pagina
                    root.ultima = d.ultima
                } catch (e) { root.avisar("Respuesta ilegible", true) }
            }
        }
    }
    Process {
        id: descarga
        stdout: StdioCollector {
            onStreamFinished: {
                root.descargando = ""
                try {
                    const d = JSON.parse(text)
                    if (d.error) { root.avisar(d.error, true); return }
                    root.cargarLocales()
                    if (root.aplicarAlTerminar) root.aplicar(d.ruta)
                    else root.avisar("Descargado en " + d.ruta, false)
                } catch (e) { root.avisar("Respuesta ilegible", true) }
            }
        }
    }
    Process {
        id: lista
        command: ["python3", root.script, "locales"]
        stdout: StdioCollector {
            onStreamFinished: {
                try { root.locales = JSON.parse(text).locales ?? [] } catch (e) {}
            }
        }
    }
    Timer { id: olvidar; interval: 6000; onTriggered: root.mensaje = "" }

    IpcHandler {
        target: "fondos"
        function toggle(): void { root.abierta = !root.abierta }
        function open(): void { root.abierta = true }
        function close(): void { root.abierta = false }
    }
}
