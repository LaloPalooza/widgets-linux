pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ajustes
import QtQuick
import QtQuick.Layouts

// Windows: tipo de ventanas, juego de atajos y ayuda.
ColumnLayout {
    id: root

    property bool help: false
    readonly property bool linux: VentanasState.atajos === "linux"
    readonly property var shortcuts: [
        [["Win", "Ctrl", "Alt", "V"], "Cambiar el tipo de ventanas (siempre)"],
        ...(linux ? [
            [["Win"], "Buscar"],
            [["Win", "Z"], "Menú de apps"],
            [["Win", "Q"], "Cerrar ventana"],
            [["Win", "Enter"], "Terminal"],
            [["Win", "flechas"], "Ir a otra ventana"],
            [["Win", "Shift", "flechas"], "Mover la ventana"],
            [["Win", "1…0"], "Ir a un escritorio"],
            [["Win", "Alt", "1…0"], "Enviar ventana a un escritorio"],
            [["Win", "; '"], "Más angosta / más ancha"],
            [["Win", "Alt", "↑ ↓"], "Anchos fijos (desplazables)"],
            [["Win", "Alt", "Espacio"], "Soltar del acomodo"],
            [["Win", "D"], "Maximizar"],
            [["Win", "F"], "Pantalla completa"],
            [["Win", "clic"], "Arrastrar la ventana"],
            [["Win", "/"], "Todos los atajos"]
        ] : [
            [["Win"], "Menú Inicio de Windows"],
            [["Win", "flechas"], "Acomodar a los lados"],
            [["Alt", "Tab"], "Cambiar de ventana"]
        ])
    ]
    spacing: 8

    component Opcion: RippleButton {
        id: option
        property string value
        property string symbol
        property string label
        property bool deAtajos: false
        readonly property bool current: (deAtajos ? VentanasState.atajos : VentanasState.mode) === value
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        implicitHeight: 34
        buttonRadius: Appearance.rounding.full
        toggled: current
        colBackground: Appearance.colors.colSecondaryContainer
        onClicked: deAtajos ? VentanasState.setAtajos(value) : VentanasState.set(value)
        contentItem: Item {
            Row {
                anchors.centerIn: parent
                spacing: 5
                MaterialSymbol {
                    text: option.symbol
                    iconSize: 17
                    color: option.current ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                }
                StyledText {
                    text: option.label
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: option.current ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                }
            }
        }
    }

    StyledText {
        text: "Ventanas"
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
    }

    RowLayout {
        spacing: 6
        Opcion { value: "clasicas"; symbol: "select_window"; label: "Normales" }
        Opcion { value: "mosaico"; symbol: "grid_view"; label: "Mosaico" }
        Opcion { value: "desplazables"; symbol: "view_column"; label: "Columnas" }
    }

    StyledText {
        text: "Atajos de teclado"
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
    }

    RowLayout {
        spacing: 6
        Opcion { deAtajos: true; value: "windows"; symbol: "window"; label: "Windows" }
        Opcion { deAtajos: true; value: "linux"; symbol: "terminal"; label: "Linux" }
        RippleButton {
            implicitWidth: 34
            implicitHeight: 34
            buttonRadius: Appearance.rounding.full
            toggled: root.help
            colBackground: Appearance.colors.colSecondaryContainer
            onClicked: root.help = !root.help
            contentItem: MaterialSymbol {
                text: "question_mark"
                iconSize: 18
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                color: root.help ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
            }
        }
    }

    // La ayuda se despliega con suavidad
    Item {
        Layout.fillWidth: true
        implicitHeight: root.help ? list.implicitHeight : 0
        clip: true
        visible: implicitHeight > 0
        opacity: root.help ? 1 : 0
        Behavior on implicitHeight { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: 220 } }

        ColumnLayout {
            id: list
            width: parent.width
            spacing: 4
            StyledText {
                text: root.linux ? "Atajos como en Linux" : "Atajos de Windows"
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: Appearance.colors.colPrimary
            }
            Repeater {
                model: root.shortcuts
                delegate: RowLayout {
                    id: line
                    required property var modelData
                    spacing: 3
                    Repeater {
                        model: line.modelData[0]
                        delegate: Rectangle {
                            required property string modelData
                            implicitWidth: key.implicitWidth + 10
                            implicitHeight: 20
                            radius: 6
                            color: Appearance.colors.colSecondaryContainer
                            StyledText {
                                id: key
                                anchors.centerIn: parent
                                text: parent.modelData
                                font.pixelSize: Appearance.font.pixelSize.smallest
                                color: Appearance.colors.colOnSecondaryContainer
                            }
                        }
                    }
                    StyledText {
                        Layout.fillWidth: true
                        horizontalAlignment: Text.AlignRight
                        elide: Text.ElideRight
                        text: line.modelData[1]
                        font.pixelSize: Appearance.font.pixelSize.smallest
                        color: Appearance.colors.colSubtext
                    }
                }
            }
        }
    }
}
