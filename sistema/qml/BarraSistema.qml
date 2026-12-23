pragma ComponentBehavior: Bound

import qs
import qs.modules.common
import qs.modules.ii.lalo
import qs.modules.ii.sistema
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland

// Tercera barra flotante: lleva el mouse a la esquina inferior izquierda.
Scope {
    id: root

    property bool open: false
    property bool visited: false
    property bool inCorner: false
    property var screen: Quickshell.screens[0]

    onOpenChanged: if (!open) visited = false
    Connections {
        target: GlobalStates
        function onScreenLockedChanged() { if (GlobalStates.screenLocked) root.open = false }
    }
    Component.onCompleted: AppsState.start()

    IpcHandler {
        target: "barraSistema"
        function toggle(): void { root.open = !root.open }
    }

    // Zona sensible de 6 px en la esquina
    Variants {
        model: Quickshell.screens
        PanelWindow {
            id: corner
            required property var modelData
            screen: modelData
            visible: !GlobalStates.screenLocked
                && !(Hyprland.monitorFor(modelData)?.activeWorkspace?.toplevels.values.some(t => t.wayland?.fullscreen) ?? false)
            anchors { left: true; bottom: true }
            implicitWidth: 6
            implicitHeight: 6
            color: "transparent"
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.namespace: "quickshell:lalo-esquina"

            MouseArea {
                anchors.fill: parent
                hoverEnabled: true
                onEntered: { root.inCorner = true; if (!root.open) { root.screen = corner.modelData; delay.restart() } }
                onExited: { root.inCorner = false; delay.stop() }
            }
            Timer { id: delay; interval: 150; onTriggered: root.open = true }
        }
    }

    LazyLoader {
        id: loader
        property bool wanted: root.open
        onWantedChanged: if (wanted) active = true

        component: PanelWindow {
            id: window
            readonly property bool inside: hover.hovered || panel.busy
            property real progress: 0
            Component.onCompleted: progress = Qt.binding(() => root.open ? 1 : 0)
            Behavior on progress {
                NumberAnimation { duration: 380; easing.type: Easing.BezierSpline; easing.bezierCurve: [0.3, 1.1, 0.35, 1, 1, 1] }
            }
            onInsideChanged: if (hover.hovered) root.visited = true

            screen: root.screen
            visible: root.open || progress > 0.001
            anchors { left: true; top: true; bottom: true }    // misma geometría que las barras laterales
            implicitWidth: Appearance.sizes.sidebarWidth
            color: "transparent"
            exclusiveZone: 0                                   // respeta la barra de tareas
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.namespace: "quickshell:lalo-sistema"
            mask: Region { item: area }

            Item {
                id: area
                x: Appearance.sizes.hyprlandGapsOut
                y: Appearance.sizes.hyprlandGapsOut
                width: panel.implicitWidth
                height: window.height - 2 * Appearance.sizes.hyprlandGapsOut
            }

            // Se cierra solo al sacar el mouse
            Timer {
                interval: root.visited ? 500 : 1500
                running: root.open && !window.inside && !root.inCorner
                onTriggered: root.open = false
            }

            Vidrio {                                           // modo optimizado: lo de atrás, desenfocado
                anchors.fill: area
                radius: panel.radius; bajoBarra: true
                opacity: panel.opacity; scale: panel.scale; transformOrigin: Item.BottomLeft
                onScaleChanged: medir()
            }
            SistemaPanel {
                id: panel
                anchors.fill: area
                shown: root.open
                opacity: Math.min(1, window.progress)
                transformOrigin: Item.BottomLeft
                scale: 0.7 + 0.3 * window.progress
                HoverHandler { id: hover }
            }
        }
    }
}
