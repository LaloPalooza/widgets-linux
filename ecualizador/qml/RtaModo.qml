import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ecualizador
import QtQuick

// Píldora que cambia el modo del RTA: Básico → Medio → Avanzado.
RippleButton {
    id: root
    implicitWidth: etiqueta.implicitWidth + 20
    implicitHeight: 26
    buttonRadius: Appearance.rounding.full
    colBackground: Appearance.colors.colSecondaryContainer
    colBackgroundHover: Appearance.colors.colSecondaryContainerHover
    onClicked: RtaState.siguienteModo()
    contentItem: StyledText {
        id: etiqueta
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: RtaState.nombresModo[RtaState.modo]
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colOnSecondaryContainer
    }
    StyledToolTip { text: "Modo del analizador (clic para cambiar)" }
}
