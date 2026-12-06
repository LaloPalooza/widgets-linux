import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts

RippleButton {
    id: chip
    property string label
    Layout.fillWidth: true
    implicitHeight: 30
    buttonRadius: Appearance.rounding.small
    colBackground: Appearance.colors.colSecondaryContainer
    colBackgroundHover: Appearance.colors.colSecondaryContainerHover
    contentItem: StyledText {
        text: chip.label
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: chip.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
    }
}
