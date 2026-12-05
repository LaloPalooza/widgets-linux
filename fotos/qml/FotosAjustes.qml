pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.fotos
import QtQuick
import QtQuick.Layouts

// Sección "Fotos" del panel de Ajustes (widget del escritorio).
ColumnLayout {
    id: root

    readonly property var a: FotosState.ajustes
    readonly property bool busy: intervalo.pressed || ancho.pressed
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

    Interruptor { texto: "Widget en el escritorio"; valor: root.a.escritorio; onCambiado: v => FotosState.poner("escritorio", v) }
    Interruptor { texto: "Llenar el marco (recortar)"; valor: root.a.recortar; onCambiado: v => FotosState.poner("recortar", v) }
    Interruptor { texto: "Mostrar el nombre"; valor: root.a.nombre; onCambiado: v => FotosState.poner("nombre", v) }
    Interruptor { texto: "Usar copias de Google Drive"; valor: root.a.driveActivo; onCambiado: v => { FotosState.poner("driveActivo", v); FotosState.listar() } }
    Interruptor { texto: "Usar copias de Google Fotos"; valor: root.a.googleFotosActivo; onCambiado: v => { FotosState.poner("googleFotosActivo", v); FotosState.listar() } }
    Deslizador {
        id: intervalo
        texto: "Cambiar cada"
        muestra: valor < 60 ? Math.round(valor) + " s" : Math.round(valor / 60) + " min"
        desde: 5; hasta: 1800; valor: root.a.intervalo
        onMovido: v => FotosState.poner("intervalo", v < 60 ? Math.round(v / 5) * 5 : Math.round(v / 60) * 60)
    }
    Deslizador {
        id: ancho
        texto: "Tamaño"; muestra: Math.round(valor) + " px"
        desde: 200; hasta: 900; valor: root.a.ancho
        onMovido: v => FotosState.poner("ancho", Math.round(v))
    }
    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        text: "Transparencia del marco: deslizador «Widgets y fotos». Fuentes y galería: icono de fotos en la barra."
        font.pixelSize: Appearance.font.pixelSize.smallest
        color: Appearance.colors.colSubtext
    }
}
