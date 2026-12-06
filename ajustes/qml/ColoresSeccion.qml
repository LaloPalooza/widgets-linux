pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

// Colores de end-4: elegir el color base (muestras o tono + intensidad). Los deslizadores siguen al color
// actual: si cambia el fondo, se mueven solos. "Según el fondo" vuelve a sacar el color del fondo.
// Aplica con switchwall.sh --color (end-4 guarda el color en appearance.palette.accentColor).
ColumnLayout {
    id: root

    readonly property bool busy: tono.pressed || intensidad.pressed
    readonly property color actual: Appearance.m3colors.m3primary
    readonly property bool propio: /^#?[0-9a-fA-F]{6}$/.test(Config.options?.appearance?.palette?.accentColor ?? "")
    readonly property real tonoActual: Math.max(0, actual.hslHue)          // 0-1
    readonly property real intensidadActual: actual.hslSaturation           // 0-1
    readonly property var muestras: ["#f0a6c8", "#c9a3f0", "#f3b6a0", "#ef8f8f", "#9fd8bf", "#9cc3ef", "#e8c97a"]
    property string aplicando: ""
    spacing: 8

    function hex(c) {
        const h = v => Math.round(v * 255).toString(16).padStart(2, "0")
        return "#" + h(c.r) + h(c.g) + h(c.b)
    }
    function aplicar(color) {
        aplicando = color
        proceso.command = [Directories.wallpaperSwitchScriptPath, "--color", color]
        proceso.running = true
    }
    function segunFondo() {
        aplicando = "fondo"
        proceso.command = [Directories.wallpaperSwitchScriptPath, "--color", "clear", "--noswitch"]
        proceso.running = true
    }
    // Color de los deslizadores (tono e intensidad; la luz la decide el esquema de end-4)
    function desdeDeslizadores() {
        return hex(Qt.hsla(tono.value, Math.max(0.15, intensidad.value), 0.62, 1))
    }

    Process {
        id: proceso
        onExited: {           // ya hay colores nuevos: los deslizadores vuelven a seguir al color actual
            root.aplicando = ""
            tono.value = Qt.binding(() => root.tonoActual)
            intensidad.value = Qt.binding(() => root.intensidadActual)
        }
    }

    RowLayout {
        spacing: 8
        MaterialSymbol { text: "palette"; iconSize: 18; color: Appearance.colors.colPrimary }
        StyledText { Layout.fillWidth: true; text: "Colores"; color: Appearance.colors.colOnLayer0 }
        StyledText {
            text: root.aplicando ? "Aplicando…" : root.propio ? "Personalizado" : "Según el fondo"
            font.pixelSize: Appearance.font.pixelSize.smaller
            color: Appearance.colors.colSubtext
        }
    }

    // Muestras + "según el fondo"
    RowLayout {
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: root.muestras
            delegate: MouseArea {
                id: muestra
                required property string modelData
                implicitWidth: 26
                implicitHeight: 26
                cursorShape: Qt.PointingHandCursor
                hoverEnabled: true
                onClicked: root.aplicar(modelData)
                Rectangle {
                    anchors.centerIn: parent
                    width: muestra.containsMouse ? 26 : 22
                    height: width
                    radius: width / 2
                    color: muestra.modelData
                    border.width: 2
                    border.color: Qt.colorEqual(Qt.color(muestra.modelData), Qt.color(Config.options?.appearance?.palette?.accentColor || "#000000"))
                                  ? Appearance.colors.colOnLayer0 : "transparent"
                    Behavior on width { NumberAnimation { duration: 120 } }
                }
            }
        }
        Item { Layout.fillWidth: true }
        RippleButton {
            implicitHeight: 28
            implicitWidth: fila.implicitWidth + 20
            buttonRadius: Appearance.rounding.full
            toggled: !root.propio
            colBackground: Appearance.colors.colSecondaryContainer
            onClicked: root.segunFondo()
            contentItem: RowLayout {
                id: fila
                spacing: 4
                MaterialSymbol { text: "wallpaper"; iconSize: 16; color: Appearance.colors.colOnLayer0 }
                StyledText { text: "Fondo"; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colOnLayer0 }
            }
        }
    }

    // Tono: barra del arcoíris; se mueve sola cuando cambia el color (otro fondo)
    StyledText { text: "Tono"; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
    Item {
        Layout.fillWidth: true
        implicitHeight: 24
        Rectangle {
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 4 }
            height: 8
            radius: 4
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.00; color: Qt.hsla(0.00, 0.7, 0.65, 1) }
                GradientStop { position: 0.17; color: Qt.hsla(0.17, 0.7, 0.65, 1) }
                GradientStop { position: 0.33; color: Qt.hsla(0.33, 0.7, 0.65, 1) }
                GradientStop { position: 0.50; color: Qt.hsla(0.50, 0.7, 0.65, 1) }
                GradientStop { position: 0.67; color: Qt.hsla(0.67, 0.7, 0.65, 1) }
                GradientStop { position: 0.83; color: Qt.hsla(0.83, 0.7, 0.65, 1) }
                GradientStop { position: 1.00; color: Qt.hsla(1.00, 0.7, 0.65, 1) }
            }
        }
        Slider {
            id: tono
            anchors.fill: parent
            from: 0; to: 1
            value: root.tonoActual
            background: Item {}
            handle: Rectangle {
                x: tono.leftPadding + tono.visualPosition * (tono.availableWidth - width)
                y: tono.topPadding + tono.availableHeight / 2 - height / 2
                width: 18; height: 18; radius: 9
                color: Qt.hsla(tono.value, 0.7, 0.65, 1)
                border.width: 2
                border.color: Appearance.colors.colOnLayer0
            }
            onPressedChanged: if (!pressed) root.aplicar(root.desdeDeslizadores())
        }
    }

    StyledText { text: "Intensidad"; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
    StyledSlider {
        id: intensidad
        Layout.fillWidth: true
        configuration: StyledSlider.Configuration.S
        from: 0; to: 1
        value: root.intensidadActual
        usePercentTooltip: false
        tooltipContent: Math.round(value * 100) + "%"
        onPressedChanged: if (!pressed) root.aplicar(root.desdeDeslizadores())
    }
}
