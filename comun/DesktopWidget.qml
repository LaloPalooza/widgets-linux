pragma ComponentBehavior: Bound

import qs
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland

// Base de TODOS los widgets de escritorio: capa propia (desenfoque), arrastre y posición.
// El contenido debe tener tamaño implícito y la propiedad "shown".
Variants {
    id: root

    required property string name        // "eq", "media", ...
    required property Component content
    property bool wanted: false          // activado por el usuario
    property real defaultX: 60
    property real defaultY: 100
    property int keyboard: WlrKeyboardFocus.None   // la terminal necesita teclado

    model: Quickshell.screens

    PanelWindow {
        id: win
        required property var modelData
        screen: modelData

        readonly property bool covered: GlobalStates.screenLocked
            || (Hyprland.monitorFor(modelData)?.activeWorkspace?.toplevels.values.some(t => t.wayland?.fullscreen) ?? false)
        property bool ready: false

        // Se muestra con retardo para quedar por encima de la capa del fondo
        onCoveredChanged: {
            ready = false
            if (!covered) delay.restart()
        }
        Timer { id: delay; interval: 800; running: true; onTriggered: win.ready = !win.covered }

        visible: ready && root.wanted
        color: "transparent"
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.namespace: "quickshell:lalo-" + root.name + "-desk"
        WlrLayershell.layer: WlrLayer.Bottom
        WlrLayershell.keyboardFocus: root.keyboard
        anchors { top: true; bottom: true; left: true; right: true }
        mask: Region { item: card }   // el resto de la pantalla no captura el mouse

        MouseArea {
            id: card
            width: body.implicitWidth
            height: body.implicitHeight
            drag.target: card
            drag.minimumX: 0
            drag.minimumY: 0
            drag.maximumX: Math.max(0, win.width - width)
            drag.maximumY: Math.max(0, win.height - height)
            cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor

            function place() {
                x = Math.max(0, Math.min(saved.x, win.width - width))
                y = Math.max(0, Math.min(saved.y, win.height - height))
            }
            Connections {
                target: win
                function onWidthChanged() { card.place() }
                function onHeightChanged() { card.place() }
            }
            onWidthChanged: place()
            onHeightChanged: place()
            Component.onCompleted: place()
            onReleased: {
                if (saved.x === x && saved.y === y) return
                saved.x = x
                saved.y = y
                file.writeAdapter()
            }

            // Solo se crea (y consume recursos) si el widget está activado
            Loader {
                id: body
                active: root.wanted
                sourceComponent: root.content
            }
            Binding {
                target: body.item
                when: body.item !== null
                property: "shown"
                value: win.visible
            }
        }

        FileView {
            id: file
            path: (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config"))
                + "/lalo-widgets/" + root.name + "-escritorio.json"
            watchChanges: true
            onFileChanged: reload()
            onLoaded: card.place()
            JsonAdapter {
                id: saved
                property real x: root.defaultX
                property real y: root.defaultY
            }
        }
    }
}
