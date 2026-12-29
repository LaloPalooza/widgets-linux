import qs.modules.common
import qs.modules.common.widgets
import QtQuick

// Botón de la barra que abre el menú de apps (como el botón Inicio de Windows)
RippleButton {
    id: root
    implicitWidth: 34
    implicitHeight: 34
    buttonRadius: Appearance.rounding.full
    colBackgroundHover: Appearance.colors.colLayer1Hover
    colRipple: Appearance.colors.colLayer1Active
    colBackgroundToggled: Appearance.colors.colSecondaryContainer
    colBackgroundToggledHover: Appearance.colors.colSecondaryContainerHover
    toggled: MenuState.abierto
    onPressed: MenuState.abierto = !MenuState.abierto
    StyledToolTip { text: "Apps (Super+Z)" }

    MaterialSymbol {
        anchors.centerIn: parent
        text: "apps"
        iconSize: 22
        fill: root.toggled ? 1 : 0
        color: root.toggled ? Appearance.colors.colOnSecondaryContainer : Appearance.colors.colOnLayer0
    }
}
