pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.asistente
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Ajustes de Luna (en su panel y en el panel de Ajustes). Se guardan en ~/.config/lalo-widgets/luna.json.
ColumnLayout {
    id: root

    readonly property var a: LunaState.ajustes
    readonly property bool busy: volumen.pressed || nombre.activeFocus || modelo.activeFocus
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

    Interruptor {
        texto: "Luna encendida"
        detalle: "Apagada: se detienen sus servicios (también al reiniciar) y el modelo sale de la GPU."
        valor: !LunaState.apagada
        onCambiado: v => v ? LunaState.encender() : LunaState.apagar()
    }
    Interruptor {
        texto: "Escuchar «Oye Luna»"
        detalle: "Sin conexión. Si apagas el micrófono, también se apaga."
        valor: root.a.escucha ?? true
        onCambiado: v => LunaState.guardarAjuste("escucha", v)
    }
    Interruptor {
        texto: "Bienvenida"
        detalle: "Te saluda la primera vez que entras cada día."
        valor: root.a.bienvenida ?? true
        onCambiado: v => LunaState.guardarAjuste("bienvenida", v)
    }
    Interruptor {
        texto: "Buscar en internet"
        valor: root.a.internet ?? true
        onCambiado: v => LunaState.guardarAjuste("internet", v)
    }

    StyledText { text: "Responder con voz"; color: Appearance.colors.colOnLayer0; Layout.topMargin: 4 }
    RowLayout {
        spacing: 6
        Repeater {
            model: [["siempre", "Siempre"], ["hablado", "Si le hablo"], ["nunca", "Nunca"]]
            delegate: RippleButton {
                required property var modelData
                readonly property bool elegido: (root.a.voz ?? "hablado") === modelData[0]
                implicitHeight: 30
                implicitWidth: etiqueta.implicitWidth + 24
                buttonRadius: Appearance.rounding.full
                colBackground: elegido ? Appearance.colors.colPrimary : Appearance.colors.colSecondaryContainer
                colBackgroundHover: elegido ? Appearance.colors.colPrimaryHover : Appearance.colors.colSecondaryContainerHover
                onClicked: LunaState.guardarAjuste("voz", modelData[0])
                contentItem: StyledText {
                    id: etiqueta
                    text: parent.modelData[1]
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    color: parent.elegido ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                }
            }
        }
    }

    RowLayout {
        Layout.topMargin: 4
        StyledText { text: "Volumen de la voz"; color: Appearance.colors.colOnLayer0; Layout.fillWidth: true }
        StyledText { text: Math.round(volumen.value * 100) + "%"; color: Appearance.colors.colSubtext }
    }
    StyledSlider {
        id: volumen
        Layout.fillWidth: true
        configuration: StyledSlider.Configuration.S
        from: 0.2; to: 1
        value: root.a.volumen ?? 0.9
        onPressedChanged: if (!pressed) LunaState.guardarAjuste("volumen", Math.round(value * 100) / 100)
    }

    StyledText { text: "Cómo te llama"; color: Appearance.colors.colOnLayer0; Layout.topMargin: 4 }
    ToolbarTextField {
        id: nombre
        Layout.fillHeight: false
        Layout.fillWidth: true
        implicitHeight: 36
        text: root.a.nombre ?? "Lalo"
        onEditingFinished: if (text.trim()) LunaState.guardarAjuste("nombre", text.trim())
    }
    StyledText { text: "Modelo de Ollama"; color: Appearance.colors.colOnLayer0; Layout.topMargin: 4 }
    ToolbarTextField {
        id: modelo
        Layout.fillHeight: false
        Layout.fillWidth: true
        implicitHeight: 36
        text: root.a.modelo ?? "qwen3:8b"
        onEditingFinished: if (text.trim()) LunaState.guardarAjuste("modelo", text.trim())
    }
    StyledText {
        Layout.fillWidth: true
        Layout.topMargin: 4
        wrapMode: Text.Wrap
        text: "Voz: " + (LunaState.voz === "luna.onnx" ? "Marlene (entrenada, sin conexión)"
                         : LunaState.voz ? "voz mexicana de Piper (la de Marlene aún no está entrenada)" : "—")
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
    }
}
