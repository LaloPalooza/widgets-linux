pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ajustes
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Layouts

// Ajustes de la colección. Cada opción nueva se añade como otra sección de esta columna.
Rectangle {
    id: root

    property bool framed: true        // false: el fondo lo dibuja la forma líquida
    property bool shown: true
    readonly property bool busy: todo.pressed || barra.pressed || widgets.pressed || izquierda.pressed || derecha.pressed || inferior.pressed

    implicitWidth: 360
    implicitHeight: column.implicitHeight + 32
    radius: Appearance.rounding.large
    color: framed ? Cristal.fondo : "transparent"
    border.width: framed ? 1 : 0
    border.color: Cristal.borde

    component Zona: ColumnLayout {
        id: zona
        property string symbol
        property string label
        property real value
        readonly property bool pressed: slider.pressed
        signal moved(real t)
        spacing: 0

        RowLayout {
            spacing: 8
            MaterialSymbol { text: zona.symbol; iconSize: 18; color: Appearance.colors.colPrimary }
            StyledText { Layout.fillWidth: true; text: zona.label; color: Appearance.colors.colOnLayer0 }
            StyledText {
                text: Math.round(zona.value * 100) + "%"
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: Appearance.colors.colSubtext
            }
        }
        StyledSlider {
            id: slider
            configuration: StyledSlider.Configuration.S
            from: 0
            to: Cristal.maximo
            stopIndicatorValues: [Cristal.maximo]   // end-4 lo pone en 1: con to < 1 quedaba fuera
            value: zona.value
            usePercentTooltip: false
            tooltipContent: Math.round(value * 100) + "%"
            onMoved: zona.moved(value)
        }
    }

    ColumnLayout {
        id: column
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
        spacing: 10

        RowLayout {
            MaterialSymbol { text: "tune"; iconSize: 20; color: Appearance.colors.colPrimary }
            StyledText {
                Layout.fillWidth: true
                text: "Ajustes"
                font.pixelSize: Appearance.font.pixelSize.large
                color: Appearance.colors.colOnLayer0
            }
            RippleButton {
                implicitWidth: 28
                implicitHeight: 28
                buttonRadius: Appearance.rounding.full
                toggled: Cristal.escritorio
                colBackground: Appearance.colors.colSecondaryContainer
                onClicked: Cristal.ponerEscritorio(!Cristal.escritorio)
                contentItem: MaterialSymbol {
                    text: "desktop_windows"
                    iconSize: 17
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    color: Cristal.escritorio ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                }
            }
        }

        StyledText {
            text: "Transparencia"
            font.pixelSize: Appearance.font.pixelSize.smaller
            color: Appearance.colors.colSubtext
        }

        Zona {
            id: todo
            symbol: "select_all"; label: "Todo"
            value: (Cristal.tBarra + Cristal.tWidgets + Cristal.tIzquierda + Cristal.tDerecha + Cristal.tInferior) / 5
            onMoved: t => { for (const z of ["barra", "widgets", "izquierda", "derecha", "inferior"]) Cristal.poner(z, t) }
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Appearance.colors.colOutlineVariant }
        Zona {
            id: barra
            symbol: "toolbar"; label: "Barra de tareas"
            value: Cristal.tBarra
            onMoved: t => Cristal.poner("barra", t)
        }
        Zona {
            id: widgets
            symbol: "widgets"; label: "Widgets"
            value: Cristal.tWidgets
            onMoved: t => Cristal.poner("widgets", t)
        }
        Zona {
            id: izquierda
            symbol: "left_panel_open"; label: "Barra izquierda"
            value: Cristal.tIzquierda
            onMoved: t => Cristal.poner("izquierda", t)
        }
        Zona {
            id: derecha
            symbol: "right_panel_open"; label: "Barra derecha"
            value: Cristal.tDerecha
            onMoved: t => Cristal.poner("derecha", t)
        }
        Zona {
            id: inferior
            symbol: "bottom_panel_open"; label: "Barra de sistema"
            value: Cristal.tInferior
            onMoved: t => Cristal.poner("inferior", t)
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Appearance.colors.colOutlineVariant }
        VentanasSeccion { Layout.fillWidth: true }
    }
}
