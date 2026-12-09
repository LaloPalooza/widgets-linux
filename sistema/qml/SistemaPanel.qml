pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.sistema
import QtQuick
import QtQuick.Layouts

// Del mismo tamaño que las barras laterales: una columna; si no cabe, se desplaza.
Rectangle {
    id: root

    property bool desktop: false       // true: widget fijo en el escritorio
    property bool shown: false
    property bool counted: false
    readonly property bool busy: SistemaState.ejecting
    readonly property real pad: 12
    readonly property real naturalHeight: rendimiento.implicitHeight + 60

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
            Layout.fillWidth: true          // sin esto el título limita el ancho de toda la sección
            spacing: 6
            MaterialSymbol { text: section.symbol; iconSize: 18; color: Appearance.colors.colPrimary }
            StyledText { text: section.title; color: Appearance.colors.colOnLayer0 }
        }
    }

    // Contenido: lo que antes era Tareas → Rendimiento (batería, CPU con hilos, discos)
    ColumnLayout {
        anchors { fill: parent; margins: root.pad }
        spacing: 10

        StyledText {
            Layout.fillWidth: true
            text: "Sistema"
            font.pixelSize: Appearance.font.pixelSize.larger
            color: Appearance.colors.colOnLayer0
        }
        Flickable {
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentHeight: rendimiento.implicitHeight
            boundsBehavior: Flickable.StopAtBounds
            interactive: !SistemaState.ejecting
            ColumnLayout {
                id: rendimiento
                width: parent.width
                spacing: 14
                Seccion { show: root.shown; order: 0; BateriaView { Layout.fillWidth: true; live: root.shown } }
                Seccion { show: root.shown; order: 1; CpuView { Layout.fillWidth: true } }
                Seccion { show: root.shown; order: 2; DiscosView { Layout.fillWidth: true } }
            }
        }
    }
}
