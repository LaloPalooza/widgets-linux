pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io

// Noticias de noticias.py. No hay sondeo continuo: se lee la copia guardada al abrir la pestaña y se descarga
// solo si tiene más de 30 minutos (o con el botón de actualizar).
Singleton {
    id: root

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property string script: base + "/lalo-widgets/noticias.py"
    property var noticias: []
    property int actualizado: 0
    property var errores: []
    property bool cargando: false
    property bool leida: false

    property var pendiente: null                // una orden en espera mientras corre otra
    function abrir() {                          // al mostrar la pestaña
        if (!leida) { leida = true; correr(["leer"]) }
        correr(["actualizar"])
    }
    function forzar() { correr(["actualizar", "--ya"]) }
    function correr(args) {
        if (proceso.running) { pendiente = args; return }
        cargando = args[0] === "actualizar"
        proceso.command = ["python3", script].concat(args)
        proceso.running = true
    }

    Process {
        id: proceso
        stdout: StdioCollector {
            onStreamFinished: {
                root.cargando = false
                try {
                    const d = JSON.parse(text)
                    if (d.noticias) {
                        root.noticias = d.noticias
                        root.actualizado = d.actualizado ?? 0
                        root.errores = d.errores ?? []
                    }
                } catch (e) {}
            }
        }
        onExited: {
            root.cargando = false
            if (root.pendiente) { const a = root.pendiente; root.pendiente = null; Qt.callLater(() => root.correr(a)) }
        }
    }
}
