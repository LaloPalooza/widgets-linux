pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ajustes
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import Quickshell
import Quickshell.Io

// Ajustes de la colección. Cada opción nueva se añade como otra sección de esta columna.
Rectangle {
    id: root

    property bool framed: true        // false: el fondo lo dibuja la forma líquida
    property bool shown: true
    property bool ocupados: false      // un deslizador de una sección extra está presionado
    property int abierta: -1           // sección extra abierta (solo una a la vez)
    readonly property bool busy: ocupados || todo.pressed || barra.pressed || widgets.pressed || izquierda.pressed || derecha.pressed || inferior.pressed
                                || desenfoque.pressed || colores.busy

    implicitWidth: 360
    implicitHeight: Math.min(column.implicitHeight + 32, Screen.height - 120)   // si no cabe, se desplaza
    radius: Appearance.rounding.large
    color: framed ? Cristal.fondo : "transparent"
    border.width: framed ? 1 : 0
    border.color: Cristal.borde

    component Zona: ColumnLayout {
        id: zona
        property string symbol
        property string label
        property real value
        property real tope: Cristal.maximo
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
            to: zona.tope
            stopIndicatorValues: [zona.tope]   // end-4 lo pone en 1: con to < 1 quedaba fuera
            value: zona.value
            usePercentTooltip: false
            tooltipContent: Math.round(value * 100) + "%"
            onMoved: zona.moved(value)
        }
    }

    Flickable {
        id: desplazable
        anchors { fill: parent; margins: 16 }
        contentHeight: column.implicitHeight
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        interactive: !root.busy

        ColumnLayout {
            id: column
            width: desplazable.width
            spacing: 10

            RowLayout {
                MaterialSymbol { text: "tune"; iconSize: 20; color: Appearance.colors.colPrimary }
                StyledText {
                    Layout.fillWidth: true
                    text: "Ajustes"
                    font.pixelSize: Appearance.font.pixelSize.large
                    color: Appearance.colors.colOnLayer0
                }
            }

            // Modo rendimiento. Encendido: como la ASUS (modo optimizado: vidrio prerenderizado en lugar del desenfoque
            // en vivo de Hyprland, refrescos y cuadros por segundo más bajos). Apagado: como la ZBook (modo normal).
            // Solo cambia lo que genera carga; rendimiento.py escribe el modo y las reglas de desenfoque de Hyprland.
            RowLayout {
                Layout.fillWidth: true
                spacing: 8
                MaterialSymbol { text: "speed"; iconSize: 18; color: Appearance.colors.colPrimary }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0
                    StyledText { text: "Modo rendimiento"; color: Appearance.colors.colOnLayer0 }
                    StyledText {
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        text: cambiaModo.running ? "Cambiando…"
                            : Modo.optimizado ? "Vidrio prerenderizado y refrescos más lentos"
                            : "Desenfoque en vivo y refrescos rápidos"
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: Appearance.colors.colSubtext
                    }
                }
                StyledSwitch {
                    id: interruptorModo
                    checked: Modo.optimizado
                    enabled: !cambiaModo.running
                    onClicked: {
                        cambiaModo.command = ["python3", (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config"))
                                              + "/lalo-widgets/rendimiento.py", checked ? "on" : "off"]
                        cambiaModo.running = true
                    }
                }
                Process {
                    id: cambiaModo
                    // El clic rompe el enlace de «checked»: volver a seguir al modo real (si falló, regresa solo)
                    onExited: interruptorModo.checked = Qt.binding(() => Modo.optimizado)
                }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Appearance.colors.colOutlineVariant }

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
                symbol: "widgets"; label: "Widgets y fotos"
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
            Zona {
                id: desenfoque
                symbol: "blur_on"; label: "Desenfoque"
                tope: 1
                value: Cristal.desenfoque
                onMoved: t => Cristal.ponerDesenfoque(t)
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Appearance.colors.colOutlineVariant }
            ColoresSeccion { id: colores; Layout.fillWidth: true }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Appearance.colors.colOutlineVariant }
            VentanasSeccion { Layout.fillWidth: true }

            // Ajustes de otros módulos instalados (fotos, ola…), plegables
            Repeater {
                model: Secciones.lista
                delegate: ColumnLayout {
                    id: seccion
                    required property var modelData
                    required property int index
                    readonly property bool abierta: root.abierta === index
                    Layout.fillWidth: true
                    spacing: 6
                    Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Appearance.colors.colOutlineVariant }
                    MouseArea {
                        Layout.fillWidth: true
                        implicitHeight: 26
                        cursorShape: Qt.PointingHandCursor
                        onClicked: root.abierta = seccion.abierta ? -1 : seccion.index
                        RowLayout {
                            anchors.fill: parent
                            spacing: 8
                            MaterialSymbol { text: seccion.modelData.simbolo; iconSize: 18; color: Appearance.colors.colPrimary }
                            StyledText { Layout.fillWidth: true; text: seccion.modelData.titulo; color: Appearance.colors.colOnLayer0 }
                            MaterialSymbol {
                                text: "expand_more"
                                iconSize: 18
                                rotation: seccion.abierta ? 180 : 0
                                color: Appearance.colors.colSubtext
                                Behavior on rotation { NumberAnimation { duration: 180 } }
                            }
                        }
                    }
                    Loader {
                        Layout.fillWidth: true
                        active: seccion.abierta
                        visible: active
                        source: seccion.modelData.url
                        onLoaded: root.ocupados = Qt.binding(() => item?.busy ?? false)
                    }
                }
            }
        }
    }
}
