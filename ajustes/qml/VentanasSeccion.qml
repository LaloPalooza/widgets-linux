pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ajustes
import QtQuick
import QtQuick.Layouts

// Selector Clásicas / Desplazables y ayuda con los atajos nuevos.
ColumnLayout {
    id: root

    property bool help: false
    readonly property var shortcuts: [
        [["Super", "Ctrl", "Alt", "V"], "Cambiar de modo (funciona siempre)"],
        [["Super", "← →"], "Ir a otra columna"],
        [["Super", "Shift", "rueda"], "Deslizar las columnas"],
        [["3 dedos ↔"], "Deslizar las columnas"],
        [["3 dedos ↕"], "Mover la ventana"],
        [["Super", ";"], "Columna más angosta"],
        [["Super", "'"], "Columna más ancha"],
        [["Super", "Alt", "↑ ↓"], "Anchos fijos"],
        [["Super", "Alt", "← →"], "Intercambiar columnas"],
        [["Super", "Alt", "rueda"], "Enviar ventana a otro workspace"]
    ]
    spacing: 8

    component Opcion: RippleButton {
        id: option
        property string value
        property string symbol
        property string label
        readonly property bool current: VentanasState.mode === value
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        implicitHeight: 34
        buttonRadius: Appearance.rounding.full
        toggled: current
        colBackground: Appearance.colors.colSecondaryContainer
        onClicked: VentanasState.set(value)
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
        Opcion { value: "clasicas"; symbol: "grid_view"; label: "Clásicas" }
        Opcion { value: "desplazables"; symbol: "view_column"; label: "Desplazables" }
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
                text: "Atajos del modo Desplazables"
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
