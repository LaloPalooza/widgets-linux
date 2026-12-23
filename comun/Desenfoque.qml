pragma Singleton
pragma ComponentBehavior: Bound

import qs.modules.common
import QtQuick
import Quickshell
import Quickshell.Io

// Imagen desenfocada del fondo actual (desenfoque.py). Se rehace solo cuando cambia el fondo de end-4 (la app de
// fondos animados pone ahí un cuadro del video) y la app la rehace con el cuadro visible cuando las ventanas tapan el fondo.
Singleton {
    id: root

    readonly property string cfg: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property string cache: (Quickshell.env("XDG_CACHE_HOME") || (Quickshell.env("HOME") + "/.cache")) + "/lalo-widgets"
    readonly property string python: (Quickshell.env("ILLOGICAL_IMPULSE_VIRTUAL_ENV") || (Quickshell.env("HOME") + "/.local/state/quickshell/.venv")) + "/bin/python"
    property string ruta: ""                    // imagen lista para usar ("" = aún no hay)
    property string origen: ""                  // imagen de la que salió (fondo o cuadro del fondo animado)
    property real hecho: -1                     // nivel con el que se hizo
    readonly property string fondo: Config.options?.background?.wallpaperPath ?? ""

    function rehacer(desde) {
        if (!desde || !Modo.optimizado) return
        if (generador.running) { pendiente = desde; return }       // se rehace al terminar el actual
        generador.command = [python, cfg + "/lalo-widgets/desenfoque.py", desde.replace(/^file:\/\//, ""),
                             String(Cristal.desenfoque)]
        generador.running = true
    }
    property string pendiente: ""
    onFondoChanged: if (Modo.optimizado) rehacer(fondo)
    // Interruptor «Modo rendimiento»: al encenderlo, el vidrio se rehace con el fondo actual (pudo cambiar mientras
    // estaba apagado)
    Connections {
        target: Modo
        function onOptimizadoChanged() { if (Modo.optimizado) root.rehacer(root.fondo) }
    }
    // Deslizador de Ajustes: rehacer con el nivel nuevo cuando se deja de mover
    Connections {
        target: Cristal
        function onDesenfoqueChanged() { cambioNivel.restart() }
    }
    Timer {
        id: cambioNivel
        interval: 300
        onTriggered: if (Math.abs(Cristal.desenfoque - root.hecho) > 0.004) root.rehacer(root.origen || root.fondo)
    }

    Process {
        id: generador
        onExited: (codigo) => {
            if (codigo === 0) estado.reload()
            if (root.pendiente) { const p = root.pendiente; root.pendiente = ""; root.rehacer(p) }
        }
    }
    FileView {
        id: estado
        path: root.cache + "/desenfoque.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try {
                const d = JSON.parse(text())
                root.ruta = "file://" + d.ruta
                root.origen = d.origen ?? ""
                root.hecho = d.nivel ?? 0.4
            } catch (e) {}
        }
        onLoadFailed: root.rehacer(root.fondo)
    }
}
