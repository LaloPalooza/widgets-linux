pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ola
import QtQuick
import QtQuick.Layouts

// Sección "Ola de la barra" del panel de Ajustes.
ColumnLayout {
    id: root

    readonly property var a: OlaState.ajustes
    readonly property bool busy: altura.pressed || sens.pressed || suave.pressed || opac.pressed
    spacing: 4

    component Interruptor: RowLayout {
        id: fila
        property string texto
        property bool valor
        signal cambiado(bool v)
        Layout.fillWidth: true
        StyledText { Layout.fillWidth: true; text: fila.texto; color: Appearance.colors.colOnLayer0 }
        StyledSwitch {
            checked: fila.valor
            onClicked: { fila.cambiado(checked); checked = Qt.binding(() => fila.valor) }
        }
    }
    component Deslizador: ColumnLayout {
        id: d
        property string texto
        property string muestra
        property real valor
        property real desde: 0
        property real hasta: 1
        readonly property bool pressed: s.pressed
        signal movido(real v)
        Layout.fillWidth: true
        spacing: 0
        RowLayout {
            StyledText { Layout.fillWidth: true; text: d.texto; color: Appearance.colors.colOnLayer0 }
            StyledText { text: d.muestra; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
        }
        StyledSlider {
            id: s
            Layout.fillWidth: true
            configuration: StyledSlider.Configuration.S
            from: d.desde
            to: d.hasta
            stopIndicatorValues: [d.hasta]
            value: d.valor
            usePercentTooltip: false
            tooltipContent: d.muestra
            onMoved: d.movido(value)
        }
    }

    Interruptor { texto: "Activa"; valor: root.a.activa; onCambiado: v => OlaState.poner("activa", v) }
    Interruptor { texto: "Solo mientras suena música"; valor: root.a.soloMusica; onCambiado: v => OlaState.poner("soloMusica", v) }
    Interruptor { texto: "Graves al centro (simétrica)"; valor: root.a.simetrica; onCambiado: v => OlaState.poner("simetrica", v) }
    Deslizador {
        id: altura
        texto: "Altura"; muestra: Math.round(valor) + " px"
        desde: 16; hasta: 140; valor: root.a.altura
        onMovido: v => OlaState.poner("altura", Math.round(v))
    }
    Deslizador {
        id: sens
        texto: "Sensibilidad"; muestra: valor.toFixed(1) + "×"
        desde: 0.3; hasta: 3; valor: root.a.sensibilidad
        onMovido: v => OlaState.poner("sensibilidad", v)
    }
    Deslizador {
        id: suave
        texto: "Suavidad del movimiento"; muestra: Math.round(valor * 100) + "%"
        desde: 0; hasta: 0.9; valor: root.a.suavidad
        onMovido: v => OlaState.poner("suavidad", v)
    }
    Deslizador {
        id: opac
        texto: "Opacidad"; muestra: Math.round(valor * 100) + "%"
        desde: 0.1; hasta: 1; valor: root.a.opacidad
        onMovido: v => OlaState.poner("opacidad", v)
    }
    RowLayout {
        Layout.fillWidth: true
        spacing: 6
        StyledText { Layout.fillWidth: true; text: "Color"; color: Appearance.colors.colOnLayer0 }
        Repeater {
            model: [["barra", "Barra"], ["acento", "Acento"], ["blanco", "Blanco"]]
            delegate: RippleButton {
                id: chip
                required property var modelData
                implicitHeight: 28
                implicitWidth: etiqueta.implicitWidth + 20
                buttonRadius: Appearance.rounding.full
                toggled: root.a.color === modelData[0]
                colBackground: Appearance.colors.colSecondaryContainer
                colBackgroundHover: Appearance.colors.colSecondaryContainerHover
                onClicked: OlaState.poner("color", modelData[0])
                contentItem: StyledText {
                    id: etiqueta
                    horizontalAlignment: Text.AlignHCenter
                    text: chip.modelData[1]
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: chip.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                }
            }
        }
    }
}
