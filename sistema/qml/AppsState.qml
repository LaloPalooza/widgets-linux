pragma Singleton

import qs
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Cuenta el tiempo en primer plano de cada app (se guarda solo en esta computadora).
Singleton {
    id: root

    property var usage: ({})           // appId -> segundos
    property var recent: []            // appId, la última primero
    property bool ready: false
    property int pending: 0
    readonly property string current: ToplevelManager.activeToplevel?.appId ?? ""
    readonly property var top: Object.keys(usage).sort((a, b) => usage[b] - usage[a]).slice(0, 6)

    function start() {}                // basta llamarla para que el contador exista
    function save() {
        pending = 0
        if (ready) file.setText(JSON.stringify({ usage: usage, recent: recent }))
    }

    onCurrentChanged: {
        if (!ready || !current) return
        recent = [current, ...recent.filter(a => a !== current)].slice(0, 4)
        save()
    }

    Timer {
        interval: 5000
        running: root.ready
        repeat: true
        onTriggered: {
            if (!root.current || GlobalStates.screenLocked) return
            const next = Object.assign({}, root.usage)
            next[root.current] = (next[root.current] ?? 0) + 5
            root.usage = next
            if (++root.pending >= 12) root.save()
        }
    }

    FileView {
        id: file
        path: (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")) + "/lalo-widgets/apps.json"
        onLoaded: {
            try {
                const d = JSON.parse(text())
                root.usage = d.usage ?? ({})
                root.recent = d.recent ?? []
            } catch (e) {
                console.warn("[apps]", e)
            }
            root.ready = true
        }
        onLoadFailed: root.ready = true
    }
}
