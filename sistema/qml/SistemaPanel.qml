pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.sistema
import QtQuick
import QtQuick.Layouts

// Del mismo tamaño que las barras laterales: una sola columna, sin pestañas ni scroll.
Rectangle {
    id: root

    property bool desktop: false       // true: widget fijo en el escritorio
    property bool shown: false
    property bool counted: false
    readonly property bool busy: SistemaState.ejecting
    readonly property real pad: 12
    // Si no cabe a lo alto, el contenido se encoge; el ancho de la barra no cambia
    readonly property real fit: height > 0 ? Math.min(1, (height - 2 * pad) / Math.max(1, main.implicitHeight)) : 1
    readonly property real naturalHeight: main.implicitHeight + 2 * pad

    implicitWidth: Appearance.sizes.sidebarWidth - Appearance.sizes.hyprlandGapsOut - Appearance.sizes.elevationMargin
    implicitHeight: naturalHeight
    radius: Appearance.rounding.screenRounding - Appearance.sizes.hyprlandGapsOut + 1
    color: desktop ? Cristal.fondo : Cristal.fondoInferior
    border.width: 1
    border.color: Cristal.borde

    function count(value) {
        if (value === counted) return
        counted = value
        SistemaState.viewers += value ? 1 : -1
    }
    onShownChanged: count(shown)
    Component.onCompleted: count(shown)
    Component.onDestruction: count(false)

    // Cada sección entra con un pequeño retraso
    component Seccion: ColumnLayout {
        id: section
        property bool show: false
        property int order: 0
        property string symbol
        property string title
        Layout.fillWidth: true
        spacing: 6
        opacity: 0
        transform: Translate { id: slide; y: 16 }
        function play() {
            entrance.stop()
            opacity = 0
            slide.y = 16
            if (show) entrance.start()
        }
        onShowChanged: play()
        Component.onCompleted: play()
        SequentialAnimation {
            id: entrance
            PauseAnimation { duration: section.order * 60 }
            ParallelAnimation {
                NumberAnimation { target: section; property: "opacity"; to: 1; duration: 240 }
                NumberAnimation { target: slide; property: "y"; to: 0; duration: 320; easing.type: Easing.OutCubic }
            }
        }
        RowLayout {
            visible: section.title.length > 0
            spacing: 6
            MaterialSymbol { text: section.symbol; iconSize: 18; color: Appearance.colors.colPrimary }
            StyledText { text: section.title; color: Appearance.colors.colOnLayer0 }
        }
    }
    component Hueco: Item { Layout.fillHeight: true; implicitHeight: 6 }   // reparte el espacio sobrante

    ColumnLayout {
        id: main
        x: root.pad
        y: root.pad
        width: (root.width - 2 * root.pad) / root.fit
        height: (root.height - 2 * root.pad) / root.fit
        scale: root.fit
        transformOrigin: Item.TopLeft
        spacing: 2

        RowLayout {
            StyledText {
                Layout.fillWidth: true
                text: "Sistema"
                font.pixelSize: Appearance.font.pixelSize.larger
                color: Appearance.colors.colOnLayer0
            }
            RippleButton {
                implicitWidth: 28
                implicitHeight: 28
                buttonRadius: Appearance.rounding.full
                toggled: SistemaState.desk
                colBackground: Appearance.colors.colSecondaryContainer
                onClicked: SistemaState.setDesk(!SistemaState.desk)
                contentItem: MaterialSymbol {
                    text: "desktop_windows"
                    iconSize: 16
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    color: SistemaState.desk ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                }
            }
        }
        Hueco {}
        Seccion {
            show: root.shown
            order: 0
            BateriaView { Layout.fillWidth: true; live: root.shown }
        }
        Hueco {}
        Seccion {
            show: root.shown
            order: 1
            symbol: "memory"
            title: "CPU y temperaturas"
            CpuView { Layout.fillWidth: true }
        }
        Hueco {}
        Seccion {
            show: root.shown
            order: 2
            DiscosView { Layout.fillWidth: true }
        }
        Hueco {}
        Seccion {
            show: root.shown
            order: 3
            AppsView { Layout.fillWidth: true }
        }
    }
}
