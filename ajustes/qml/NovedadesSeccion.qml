pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ajustes
import QtQuick
import QtQuick.Layouts
import Quickshell

// Actualizaciones de la colección: a mano (de fábrica), solo avisar o automáticas; buscar, instalar y regresar.
ColumnLayout {
    id: root

    property bool busy: false
    readonly property var d: NovedadesState.datos
    readonly property var notas: (NovedadesState.hay ? d.notas : d.ultimas_notas) ?? []
    spacing: 8

    component Texto: StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
    }

    component Boton: RippleButton {
        id: boton
        property string symbol
        property string label
        Layout.fillWidth: true
        Layout.preferredWidth: 1
        implicitHeight: 34
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colSecondaryContainer
        opacity: enabled ? 1 : 0.5
        contentItem: Item {
            Row {
                anchors.centerIn: parent
                spacing: 5
                MaterialSymbol {
                    visible: boton.symbol !== ""
                    text: boton.symbol
                    iconSize: 17
                    color: boton.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                }
                StyledText {
                    text: boton.label
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: boton.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                }
            }
        }
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: [["apagado", "A mano"], ["avisar", "Avisar"], ["auto", "Automáticas"]]
            Boton {
                required property var modelData
                label: modelData[1]
                toggled: NovedadesState.modo === modelData[0]
                onClicked: NovedadesState.ponerModo(modelData[0])
            }
        }
    }

    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        text: NovedadesState.hay ? "Hay una versión nueva" + (root.d.fecha ? " (" + root.d.fecha + ")" : "")
            : root.d.revisado ? "Estás al día" : "Todavía no se ha buscado"
        color: NovedadesState.hay ? Appearance.colors.colPrimary : Appearance.colors.colOnLayer0
    }
    Texto {
        visible: !!root.d.revisado
        text: "Revisado: " + Qt.formatDateTime(new Date((root.d.revisado ?? 0) * 1000), "d MMM, hh:mm")
    }
    Texto { visible: text !== ""; text: root.d.situacion || root.d.error || ""; color: Appearance.colors.colOnLayer0 }
    Texto {
        visible: root.notas.length > 0
        text: (NovedadesState.hay ? "" : "Lo último que cambió:\n") + root.notas.map(n => "• " + n).join("\n")
    }
    Repeater {                     // paquetes nuevos: los instala Lalo, aquí solo se copia el comando
        model: root.d.sudo ?? []
        ColumnLayout {
            id: pedido
            required property string modelData
            Layout.fillWidth: true
            Texto { text: "Falta un paquete. Ejecuta en la terminal:\n" + pedido.modelData; color: Appearance.colors.colOnLayer0 }
            Boton { symbol: "content_copy"; label: "Copiar comando"; onClicked: Quickshell.clipboardText = pedido.modelData }
        }
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 6
        Boton {
            visible: NovedadesState.hay
            toggled: true
            enabled: !NovedadesState.ocupado
            symbol: "download"
            label: NovedadesState.ocupado ? "Instalando…" : "Instalar"
            onClicked: NovedadesState.correr("aplicar")
        }
        Boton {
            enabled: !NovedadesState.ocupado
            symbol: "refresh"
            label: "Buscar ahora"
            onClicked: NovedadesState.correr("buscar")
        }
    }
    Boton {
        visible: root.d.volver === true
        enabled: !NovedadesState.ocupado
        symbol: "undo"
        label: "Volver a la versión anterior"
        onClicked: NovedadesState.correr("volver")
    }
}
