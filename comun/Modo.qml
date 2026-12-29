pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

// Modo de la colección (lo elige el instalador en ~/.config/lalo-widgets/modo):
//   optimizado: vidrio prerenderizado (sin desenfoque en vivo) y refrescos más bajos (laptops modestas)
//   normal:     desenfoque en vivo de Hyprland y refrescos más rápidos
Singleton {
    id: root
    property string modo: "optimizado"
    readonly property bool optimizado: modo !== "normal"

    FileView {
        path: (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")) + "/lalo-widgets/modo"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: root.modo = text().trim() || "optimizado"
        onLoadFailed: root.modo = "optimizado"
    }
}
