pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts

// Dock de apps de end-4 (abajo): siempre a la vista, que se asome al acercar el ratón, u oculto.
ColumnLayout {
    id: root

    readonly property string modo: !Config.options.dock.enable ? "oculto" : Config.options.dock.pinnedOnStartup ? "fijo" : "asoma"
    spacing: 8

    function poner(m) {
        if (m === modo) return
        // Se vuelve a crear: así toma el modo nuevo aunque se haya usado la tachuela del dock
        Config.options.dock.enable = false
        if (m === "oculto") return
        Config.options.dock.pinnedOnStartup = m === "fijo"
        if (m === "asoma") Config.options.dock.hoverToReveal = true
        Qt.callLater(() => { Config.options.dock.enable = true })
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: [["fijo", "Fijo"], ["asoma", "Se asoma"], ["oculto", "Oculto"]]
            RippleButton {
                id: boton
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                implicitHeight: 34
                buttonRadius: Appearance.rounding.full
                colBackground: Appearance.colors.colSecondaryContainer
                toggled: root.modo === modelData[0]
                onClicked: root.poner(modelData[0])
                contentItem: StyledText {
                    text: boton.modelData[1]
                    horizontalAlignment: Text.AlignHCenter
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: boton.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                }
            }
        }
    }
    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
        text: "Clic derecho en una app del dock: fijarla o quitarla."
    }
}
