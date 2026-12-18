pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io

// Estado del actualizador (lo escribe el servicio del sistema en /var/lib/lalo-actualizador/estado.json).
// Los botones lanzan el servicio con systemctl; la regla de polkit permite hacerlo sin contraseña.
Singleton {
    id: root

    property var datos: ({})
    property bool instalado: false
    property string aviso: ""                     // error al lanzar el servicio
    readonly property string estado: datos.estado ?? ""
    readonly property bool ocupado: estado === "revisando" || estado === "actualizando" || lanzador.running
    readonly property bool atencion: estado === "atencion" || estado === "error"
    readonly property var pendientes: datos.pendientes ?? []
    property string anterior: ""

    function lanzar(modo) {
        aviso = ""
        lanzador.command = ["systemctl", "start", "--no-block", "lalo-actualizador@" + modo + ".service"]
        lanzador.running = true
    }
    function fecha(iso, conHora) {
        if (!iso) return "—"
        const d = new Date(iso)
        return Qt.locale("es_MX").toString(d, conHora ? "d 'de' MMMM, HH:mm" : "d 'de' MMMM")
    }

    FileView {
        id: archivo
        path: "/var/lib/lalo-actualizador/estado.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            try { root.datos = JSON.parse(text()) } catch (e) { return }
            root.instalado = true
        }
        onLoadFailed: root.instalado = false
    }
    // Avisos del sistema al cambiar de estado (la IA o las reglas frenaron, o terminó una actualización)
    onEstadoChanged: {
        const antes = anterior
        anterior = estado
        if (!antes || antes === estado) return
        if (estado === "atencion" || estado === "error")
            Quickshell.execDetached(["notify-send", "-a", "Actualizador", "-i", "system-software-update",
                                     "Actualización en pausa", datos.mensaje ?? ""])
        else if (estado === "al_dia" && antes === "actualizando")
            Quickshell.execDetached(["notify-send", "-a", "Actualizador", "-i", "system-software-update",
                                     "Sistema actualizado", datos.mensaje ?? ""])
    }
    // Si el servicio aún no escribió el estado, FileView no vigila el archivo: se vuelve a intentar
    Timer {
        running: !root.instalado
        interval: 30000
        repeat: true
        onTriggered: archivo.reload()
    }
    function refrescar() { archivo.reload() }
    Process {
        id: lanzador
        stderr: StdioCollector { id: err }
        onExited: code => {
            if (code !== 0)
                root.aviso = root.instalado ? (err.text.trim().split("\n").pop() || "No se pudo lanzar el servicio")
                                            : "Falta el servicio: ejecuta el comando con sudo del instalador"
        }
    }
}
