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
    readonly property string fondo: Config.options?.background?.wallpaperPath ?? ""

    function rehacer(origen) {
        if (!origen) return
        generador.command = [python, cfg + "/lalo-widgets/desenfoque.py", origen.replace(/^file:\/\//, "")]
        generador.running = true
    }
    onFondoChanged: rehacer(fondo)

    Process {
        id: generador
        onExited: (codigo) => { if (codigo === 0) estado.reload() }
    }
    FileView {
        id: estado
        path: root.cache + "/desenfoque.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { try { root.ruta = "file://" + JSON.parse(text()).ruta } catch (e) {} }
        onLoadFailed: root.rehacer(root.fondo)
    }
}
