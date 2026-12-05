pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    property Item anchor              // la canción en la barra
    property bool anchorHovered: false
    readonly property bool desk: saved.desk   // widget en el escritorio

    function setDesk(value) {
        saved.desk = value
        file.writeAdapter()
    }

    FileView {
        id: file
        path: (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")) + "/lalo-widgets/media.json"
        watchChanges: true
        onFileChanged: reload()
        JsonAdapter {
            id: saved
            property bool desk: false
        }
    }
}
