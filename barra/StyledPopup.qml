import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import QtQuick
import Quickshell
import Quickshell.Wayland

// Ventanas de la barra (reloj, batería, CPU/RAM, clima, bandeja): salen como líquido pegado.
// Misma interfaz que la original de end-4.
QtObject {
    id: root

    property Item hoverTarget
    default property Item contentItem
    property real popupBackgroundMargin: 0
    property bool active: hoverTarget?.containsMouse ?? false
    readonly property bool vertical: Config.options.bar.vertical

    property var liquid: LiquidPopup {
        open: !root.vertical && root.active
        anchorItem: root.hoverTarget
        ns: "quickshell:lalo-barra"
        content: Component {
            Item {
                property bool shown: false
                implicitWidth: root.contentItem.implicitWidth + 28
                implicitHeight: root.contentItem.implicitHeight + 28
                children: [root.contentItem]
            }
        }
    }

    // Barra vertical: ventana simple junto a la barra, sin efecto líquido
    property var side: LazyLoader {
        active: root.vertical && root.active
        component: PanelWindow {
            id: window
            color: "transparent"
            anchors { top: true; left: !Config.options.bar.bottom; right: Config.options.bar.bottom }
            implicitWidth: box.implicitWidth
            implicitHeight: box.implicitHeight
            exclusionMode: ExclusionMode.Ignore
            margins {
                left: Appearance.sizes.verticalBarWidth
                right: Appearance.sizes.verticalBarWidth
                top: root.hoverTarget.QsWindow?.mapFromItem(root.hoverTarget, 0, (root.hoverTarget.height - box.implicitHeight) / 2).y ?? 0
            }
            WlrLayershell.namespace: "quickshell:popup"
            WlrLayershell.layer: WlrLayer.Overlay

            Rectangle {
                id: box
                implicitWidth: root.contentItem.implicitWidth + 20
                implicitHeight: root.contentItem.implicitHeight + 20
                color: Appearance.m3colors.m3surfaceContainer
                radius: Appearance.rounding.small
                children: [root.contentItem]
            }
        }
    }
}
