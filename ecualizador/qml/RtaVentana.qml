pragma ComponentBehavior: Bound

import qs.modules.ii.ecualizador
import QtQuick
import Quickshell
import Quickshell.Wayland

// El RTA fuera del panel: ventana flotante normal, o capa siempre al frente (encima de todo, también de
// pantalla completa) que se arrastra desde su cabecera.
Scope {
    id: root

    Loader {
        active: RtaState.floating && !RtaState.onTop
        sourceComponent: FloatingWindow {
            id: ventana
            title: "Analizador RTA"      // regla de Hyprland: flotante
            color: "transparent"
            implicitWidth: RtaState.win.width
            implicitHeight: RtaState.win.height
            onVisibleChanged: if (!visible && RtaState.floating && !RtaState.onTop) RtaState.setFloating(false)
            onWidthChanged: guardar.restart()
            onHeightChanged: guardar.restart()
            Timer {
                id: guardar
                interval: 600
                onTriggered: {
                    if (ventana.width < 200 || ventana.height < 120) return
                    RtaState.win.width = ventana.width
                    RtaState.win.height = ventana.height
                    RtaState.save()
                }
            }
            RtaCard { anchors.fill: parent }
        }
    }

    Loader {
        active: RtaState.floating && RtaState.onTop
        sourceComponent: PanelWindow {
            id: capa
            // Capa transparente a pantalla completa; solo la tarjeta recibe el mouse (arrastre exacto)
            WlrLayershell.namespace: "quickshell:lalo-rta"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            exclusionMode: ExclusionMode.Ignore
            color: "transparent"
            anchors { top: true; bottom: true; left: true; right: true }
            mask: Region { item: tarjeta }

            RtaCard {
                id: tarjeta
                x: Math.max(0, Math.min(capa.width - width, RtaState.win.x))
                y: Math.max(0, Math.min(capa.height - height, RtaState.win.y))
                width: RtaState.win.width
                height: RtaState.win.height
                movable: true
                onMoveBy: (dx, dy) => {
                    RtaState.win.x = Math.max(0, Math.min(capa.width - width, x + dx))
                    RtaState.win.y = Math.max(0, Math.min(capa.height - height, y + dy))
                }
                onResizeBy: (dx, dy) => {
                    RtaState.win.width = Math.max(320, Math.min(capa.width - x, RtaState.win.width + dx))
                    RtaState.win.height = Math.max(180, Math.min(capa.height - y, RtaState.win.height + dy))
                }
                onReleased: RtaState.save()
            }
        }
    }
}
