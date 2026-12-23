pragma ComponentBehavior: Bound

import qs.modules.ii.asistente
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Panel de Luna: conversación, permiso para comandos, campo para escribir y ajustes.
Item {
    id: root

    property bool shown: true
    readonly property bool busy: entrada.activeFocus || ajustesVista.busy
    property bool verAjustes: false
    signal cerrar()

    implicitWidth: 420
    implicitHeight: 560
    width: implicitWidth
    height: implicitHeight

    onShownChanged: if (shown && !verAjustes) entrada.forceActiveFocus()

    component Boton: RippleButton {
        id: b
        property string simbolo
        property bool activo: false
        implicitWidth: 32; implicitHeight: 32
        buttonRadius: Appearance.rounding.full
        colBackground: activo ? Appearance.colors.colPrimary : Appearance.colors.colSecondaryContainer
        colBackgroundHover: activo ? Appearance.colors.colPrimaryHover : Appearance.colors.colSecondaryContainerHover
        contentItem: MaterialSymbol {
            text: b.simbolo; iconSize: 18
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            color: b.activo ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
        }
    }

    ColumnLayout {
        anchors { fill: parent; margins: 16 }
        spacing: 10

        // Encabezado: esfera que respira según el estado
        RowLayout {
            spacing: 12
            Item {
                implicitWidth: 44; implicitHeight: 44
                Rectangle {
                    id: esfera
                    anchors.centerIn: parent
                    width: 40; height: 40; radius: 20
                    gradient: Gradient {
                        GradientStop { position: 0; color: Appearance.colors.colPrimary }
                        GradientStop { position: 1; color: Appearance.colors.colTertiary ?? Appearance.colors.colPrimaryContainer }
                    }
                    readonly property bool viva: ["oyendo", "pensando", "hablando", "esperando"].includes(LunaState.estado)
                    SequentialAnimation on scale {
                        running: esfera.viva
                        loops: Animation.Infinite
                        NumberAnimation { to: LunaState.estado === "hablando" ? 1.12 : 1.06; duration: 420; easing.type: Easing.InOutSine }
                        NumberAnimation { to: 0.94; duration: 420; easing.type: Easing.InOutSine }
                        onRunningChanged: if (!running) esfera.scale = 1
                    }
                    MaterialSymbol {
                        anchors.centerIn: parent
                        text: LunaState.mic ? "bedtime" : "mic_off"
                        fill: 1; iconSize: 22
                        color: Appearance.m3colors.m3onPrimary
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                StyledText { text: "Luna"; font.pixelSize: Appearance.font.pixelSize.large; color: Appearance.colors.colOnLayer0 }
                StyledText {
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    text: LunaState.apagada ? "Apagada por completo"
                        : !LunaState.conectada ? "El servicio no está corriendo" : LunaState.textosEstado[LunaState.estado] ?? ""
                    color: Appearance.colors.colSubtext
                    font.pixelSize: Appearance.font.pixelSize.small
                }
            }
            Boton {
                simbolo: "power_settings_new"
                activo: !LunaState.apagada
                onClicked: LunaState.apagada ? LunaState.encender() : LunaState.apagar()
                StyledToolTip { text: LunaState.apagada ? "Encender Luna" : "Apagar Luna por completo (también al reiniciar)" }
            }
            Boton {
                visible: !LunaState.apagada
                simbolo: LunaState.mic ? "mic" : "mic_off"
                activo: LunaState.mic
                onClicked: LunaState.alternarMicrofono()
                StyledToolTip { text: LunaState.mic ? "Apagar micrófono (también la voz)" : "Encender micrófono" }
            }
            Boton {
                visible: !LunaState.apagada
                simbolo: "add_comment"
                onClicked: LunaState.nueva()
                StyledToolTip { text: "Conversación nueva" }
            }
            Boton {
                simbolo: "settings"
                activo: root.verAjustes
                onClicked: root.verAjustes = !root.verAjustes
                StyledToolTip { text: "Ajustes de Luna" }
            }
        }

        // Ajustes
        StyledFlickable {
            visible: root.verAjustes
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentHeight: ajustesVista.implicitHeight
            clip: true
            LunaAjustes { id: ajustesVista; width: parent.width }
        }

        // Conversación
        ListView {
            id: lista
            visible: !root.verAjustes
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 8
            model: LunaState.mensajes
            onCountChanged: Qt.callLater(() => positionViewAtEnd())
            footer: Column {
                width: lista.width
                spacing: 8
                topPadding: 8
                // respuesta mientras se escribe
                Rectangle {
                    visible: LunaState.parcial !== ""
                    width: Math.min(parcialTexto.implicitWidth + 24, lista.width * 0.85)
                    height: parcialTexto.implicitHeight + 16
                    radius: Appearance.rounding.normal
                    color: Appearance.colors.colLayer1
                    StyledText {
                        id: parcialTexto
                        anchors { fill: parent; margins: 8; leftMargin: 12; rightMargin: 12 }
                        wrapMode: Text.Wrap
                        text: LunaState.parcial
                        color: Appearance.colors.colOnLayer1
                    }
                }
                RowLayout {
                    visible: LunaState.herramienta !== ""
                    width: lista.width
                    spacing: 6
                    MaterialSymbol { text: "travel_explore"; iconSize: 16; color: Appearance.colors.colPrimary }
                    StyledText {
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                        text: LunaState.herramienta
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: Appearance.colors.colSubtext
                    }
                }
                // Resultado del último comando
                Rectangle {
                    visible: LunaState.resultado !== null && !LunaState.accion
                    width: lista.width
                    height: salida.implicitHeight + 16
                    radius: Appearance.rounding.small
                    color: Appearance.colors.colLayer1
                    border.width: 1
                    border.color: (LunaState.resultado?.codigo ?? 0) === 0 ? "transparent" : Appearance.m3colors.m3error
                    StyledText {
                        id: salida
                        anchors { fill: parent; margins: 8 }
                        wrapMode: Text.Wrap
                        maximumLineCount: 6
                        elide: Text.ElideRight
                        text: LunaState.resultado?.salida ?? ""
                        font.family: Appearance.font.family.monospace
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: Appearance.colors.colOnLayer1
                    }
                }
            }
            delegate: Item {
                id: burbuja
                required property string rol
                required property string texto
                readonly property bool mio: rol === "usuario"
                width: lista.width
                height: fondo.height
                Rectangle {
                    id: fondo
                    anchors.right: burbuja.mio ? parent.right : undefined
                    width: Math.min(contenido.implicitWidth + 24, lista.width * 0.85)
                    height: contenido.implicitHeight + 16
                    radius: Appearance.rounding.normal
                    color: burbuja.mio ? Appearance.colors.colPrimaryContainer : Appearance.colors.colLayer1
                    TextEdit {
                        id: contenido
                        anchors { fill: parent; margins: 8; leftMargin: 12; rightMargin: 12 }
                        readOnly: true
                        selectByMouse: true
                        wrapMode: Text.Wrap
                        textFormat: TextEdit.MarkdownText
                        text: burbuja.texto
                        color: burbuja.mio ? Appearance.colors.colOnPrimaryContainer : Appearance.colors.colOnLayer1
                        font.family: Appearance.font.family.main
                        font.pixelSize: Appearance.font.pixelSize.normal
                        onLinkActivated: link => Qt.openUrlExternally(link)
                    }
                }
            }
            StyledText {
                anchors.centerIn: parent
                visible: lista.count === 0 && LunaState.parcial === ""
                horizontalAlignment: Text.AlignHCenter
                text: "Di «Oye Luna» o escríbeme.\nPuedo buscar en internet, abrir apps\ny hacer cosas en tu laptop (siempre te pido permiso)."
                color: Appearance.colors.colSubtext
                font.pixelSize: Appearance.font.pixelSize.small
            }
        }

        // Permiso para ejecutar
        Rectangle {
            visible: LunaState.accion !== null
            Layout.fillWidth: true
            implicitHeight: permiso.implicitHeight + 24
            radius: Appearance.rounding.normal
            color: Appearance.colors.colSecondaryContainer
            ColumnLayout {
                id: permiso
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
                spacing: 8
                RowLayout {
                    spacing: 8
                    MaterialSymbol { text: LunaState.accion?.root ? "admin_panel_settings" : "terminal"; iconSize: 20
                                     color: Appearance.colors.colOnSecondaryContainer }
                    StyledText {
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        text: (LunaState.accion?.motivo || "Quiero ejecutar un comando")
                              + (LunaState.accion?.root ? " (pedirá tu contraseña)" : "")
                        color: Appearance.colors.colOnSecondaryContainer
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: cmd.implicitHeight + 12
                    radius: Appearance.rounding.small
                    color: Appearance.colors.colLayer0
                    StyledText {
                        id: cmd
                        anchors { fill: parent; margins: 6 }
                        wrapMode: Text.WrapAnywhere
                        text: LunaState.accion?.comando ?? ""
                        font.family: Appearance.font.family.monospace
                        font.pixelSize: Appearance.font.pixelSize.small
                        color: Appearance.colors.colOnLayer0
                    }
                }
                RowLayout {
                    spacing: 8
                    Item { Layout.fillWidth: true }
                    RippleButton {
                        implicitHeight: 34; implicitWidth: 110
                        buttonRadius: Appearance.rounding.full
                        colBackground: Appearance.colors.colLayer1
                        onClicked: LunaState.confirmar(false)
                        contentItem: StyledText { text: "Cancelar"; horizontalAlignment: Text.AlignHCenter
                                                  verticalAlignment: Text.AlignVCenter; color: Appearance.colors.colOnLayer1 }
                    }
                    RippleButton {
                        implicitHeight: 34; implicitWidth: 110
                        buttonRadius: Appearance.rounding.full
                        colBackground: Appearance.colors.colPrimary
                        colBackgroundHover: Appearance.colors.colPrimaryHover
                        onClicked: LunaState.confirmar(true)
                        contentItem: StyledText { text: "Permitir"; horizontalAlignment: Text.AlignHCenter
                                                  verticalAlignment: Text.AlignVCenter; color: Appearance.m3colors.m3onPrimary }
                    }
                }
            }
        }

        // Escribir
        RowLayout {
            visible: !root.verAjustes
            spacing: 8
            ToolbarTextField {
                id: entrada
                Layout.fillHeight: false
                Layout.fillWidth: true
                implicitHeight: 40
                placeholderText: "Escríbele a Luna…"
                onAccepted: { LunaState.preguntar(text); text = "" }
                Keys.onEscapePressed: root.cerrar()
            }
            Boton {
                implicitWidth: 40; implicitHeight: 40
                simbolo: LunaState.estado === "hablando" ? "stop" : entrada.text ? "send" : "mic"
                activo: true
                enabled: entrada.text !== "" || LunaState.mic || LunaState.estado === "hablando"
                onClicked: {
                    if (LunaState.estado === "hablando") LunaState.callar()
                    else if (entrada.text) { LunaState.preguntar(entrada.text); entrada.text = "" }
                    else LunaState.escuchar()
                }
            }
        }
    }
}
