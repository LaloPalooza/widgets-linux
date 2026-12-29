pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.pozolphone
import QtQuick
import QtQuick.Layouts

// Sección «PozolPhone» del panel de Ajustes. Se guarda en ~/.config/lalo-widgets/pozolphone.json.
ColumnLayout {
    id: root

    readonly property var a: PozolState.ajustes
    readonly property bool busy: cuantos.pressed || dias.pressed
    spacing: 6

    component Interruptor: RowLayout {
        id: fila
        property string texto
        property string detalle
        property bool valor
        signal cambiado(bool v)
        Layout.fillWidth: true
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            StyledText { text: fila.texto; color: Appearance.colors.colOnLayer0 }
            StyledText {
                visible: fila.detalle !== ""
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: fila.detalle
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: Appearance.colors.colSubtext
            }
        }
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
            value: d.valor
            usePercentTooltip: false
            tooltipContent: d.muestra
            onMoved: d.movido(value)
        }
    }

    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        text: PozolState.dispositivo
              ? (PozolState.dispositivo.nombre + (PozolState.enLinea ? " · conectado" : " · desconectado"))
              : "Sin celular emparejado: abre KDE Connect en el celular y emparéjalo con la laptop (misma Wi-Fi)."
        color: Appearance.colors.colSubtext
    }
    Deslizador {
        id: cuantos
        texto: "Elementos del portapapeles"
        muestra: Math.round(valor) + ""
        desde: 20; hasta: 500; valor: root.a.clip_max ?? 200
        onMovido: v => PozolState.guardarAjuste("clip_max", Math.round(v / 10) * 10)
    }
    Deslizador {
        id: dias
        texto: "Borrar lo copiado después de"
        muestra: Math.round(valor) === 0 ? "nunca" : Math.round(valor) + " días"
        desde: 0; hasta: 90; valor: root.a.clip_dias ?? 30
        onMovido: v => PozolState.guardarAjuste("clip_dias", Math.round(v))
    }
    Interruptor {
        texto: "Guardar imágenes copiadas"
        valor: root.a.clip_imagenes ?? true
        onCambiado: v => PozolState.guardarAjuste("clip_imagenes", v)
    }
    Interruptor {
        texto: "Página «Panel» para el celular"
        detalle: "Monitor de la laptop y portapapeles en el navegador del celular. Solo red local y con el código QR."
        valor: root.a.panel ?? true
        onCambiado: v => PozolState.guardarAjuste("panel", v)
    }
    Interruptor {
        texto: "Pausar la música al sonar el celular"
        valor: root.a.pausar_en_llamada ?? true
        onCambiado: v => PozolState.guardarAjuste("pausar_en_llamada", v)
    }
    Interruptor {
        texto: "Luna dice quién llama"
        valor: root.a.luna_llamadas ?? true
        onCambiado: v => PozolState.guardarAjuste("luna_llamadas", v)
    }
    Interruptor {
        texto: "Audio del celular con su pantalla"
        detalle: "scrcpy manda el sonido del celular a la laptop."
        valor: root.a.audio_pantalla ?? false
        onCambiado: v => PozolState.guardarAjuste("audio_pantalla", v)
    }
    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        text: "Mensajes, fotos, archivos, pantalla del celular y el código QR del Panel: botón «Abrir PozolPhone» del globo."
        font.pixelSize: Appearance.font.pixelSize.smallest
        color: Appearance.colors.colSubtext
    }
}
