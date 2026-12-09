pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.fotos
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell.Widgets

// Gestor de fotos: galería (todas las fuentes) y fuentes (carpetas, Google Drive, Google Fotos).
Item {
    id: root

    property bool shown: true
    property int pestana: 0
    property string filtro: "todas"
    property string confirmar: ""          // fuente cuya caché se pide borrar (segundo clic confirma)
    readonly property bool busy: campo.activeFocus
    readonly property var lista: FotosState.fotos.filter(f => filtro === "todas" || f.fuente === filtro)
    implicitWidth: 560
    implicitHeight: 600

    Component.onCompleted: { FotosState.listar(); FotosState.estados() }

    component Boton: RippleButton {
        id: b
        property string simbolo
        property string texto
        implicitHeight: 32
        implicitWidth: fila.implicitWidth + 24
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colSecondaryContainer
        colBackgroundHover: Appearance.colors.colSecondaryContainerHover
        contentItem: RowLayout {
            id: fila
            spacing: 6
            MaterialSymbol { visible: b.simbolo; text: b.simbolo; iconSize: 17; color: b.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer }
            StyledText { text: b.texto; font.pixelSize: Appearance.font.pixelSize.smaller; color: b.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer }
        }
    }
    component Titulo: RowLayout {
        id: t
        property string simbolo
        property string texto
        property string detalle
        spacing: 8
        MaterialSymbol { text: t.simbolo; iconSize: 20; color: Appearance.colors.colPrimary }
        StyledText { text: t.texto; color: Appearance.colors.colOnLayer0; font.pixelSize: Appearance.font.pixelSize.normal }
        StyledText { Layout.fillWidth: true; text: t.detalle; elide: Text.ElideRight; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
    }

    ColumnLayout {
        anchors { fill: parent; margins: 16 }
        spacing: 10

        RowLayout {
            MaterialSymbol { text: "photo_library"; iconSize: 22; color: Appearance.colors.colPrimary }
            StyledText {
                Layout.fillWidth: true
                text: "Fotos"
                font.pixelSize: Appearance.font.pixelSize.large
                color: Appearance.colors.colOnLayer0
            }
            StyledText {
                text: FotosState.cargando ? "buscando…" : FotosState.fotos.length + " fotos"
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: Appearance.colors.colSubtext
            }
            Boton { simbolo: "refresh"; texto: ""; implicitWidth: 32; onClicked: FotosState.listar() }
        }

        // Pestañas
        RowLayout {
            spacing: 6
            Repeater {
                model: ["Galería", "Fuentes"]
                delegate: Boton {
                    required property string modelData
                    required property int index
                    texto: modelData
                    simbolo: index === 0 ? "grid_view" : "cloud_sync"
                    toggled: root.pestana === index
                    onClicked: root.pestana = index
                }
            }
            Item { Layout.fillWidth: true }
            StyledText {
                visible: FotosState.mensaje.length > 0
                Layout.maximumWidth: 260
                elide: Text.ElideRight
                text: FotosState.mensaje
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: Appearance.colors.colSubtext
            }
        }

        // ---------- Galería ----------
        ColumnLayout {
            visible: root.pestana === 0
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 8
            RowLayout {
                spacing: 6
                Repeater {
                    model: [["todas", "Todas"], ["local", "Local"], ["drive", "Drive"], ["googlefotos", "Google Fotos"]]
                    delegate: Boton {
                        required property var modelData
                        texto: modelData[1] + " " + FotosState.fotos.filter(f => modelData[0] === "todas" || f.fuente === modelData[0]).length
                        toggled: root.filtro === modelData[0]
                        onClicked: root.filtro = modelData[0]
                    }
                }
            }
            GridView {
                id: galeria
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                cellWidth: width / 4
                cellHeight: cellWidth * 0.75
                model: root.lista
                ScrollBar.vertical: StyledScrollBar {}
                delegate: Item {
                    id: celda
                    required property var modelData
                    readonly property bool excluida: FotosState.ajustes.excluidas.includes(modelData.ruta)
                    width: galeria.cellWidth
                    height: galeria.cellHeight
                    ClippingRectangle {
                        anchors { fill: parent; margins: 3 }
                        radius: Appearance.rounding.small
                        color: Appearance.colors.colSecondaryContainer
                        border.width: FotosState.actual === celda.modelData.ruta ? 2 : 0
                        border.color: Appearance.colors.colPrimary
                        Image {
                            anchors.fill: parent
                            source: FotosState.url(celda.modelData.ruta)
                            sourceSize.width: 240
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            cache: true
                            opacity: celda.excluida ? 0.3 : 1
                        }
                        MouseArea {
                            id: toque
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            acceptedButtons: Qt.LeftButton | Qt.RightButton
                            onClicked: event => {
                                if (event.button === Qt.RightButton) FotosState.excluir(celda.modelData.ruta, !celda.excluida)
                                else FotosState.mostrar(celda.modelData.ruta)
                            }
                        }
                        MaterialSymbol {
                            anchors { right: parent.right; top: parent.top; margins: 4 }
                            visible: celda.excluida || toque.containsMouse
                            text: celda.excluida ? "visibility_off" : celda.modelData.fuente === "drive" ? "add_to_drive"
                                : celda.modelData.fuente === "googlefotos" ? "photo_library" : "folder"
                            iconSize: 16
                            color: "white"
                            style: Text.Outline
                            styleColor: "#80000000"
                        }
                    }
                }
                StyledText {
                    anchors.centerIn: parent
                    visible: galeria.count === 0
                    text: FotosState.cargando ? "Buscando fotos…" : "No hay fotos aquí. Agrega fuentes en «Fuentes»."
                    color: Appearance.colors.colSubtext
                }
            }
            StyledText {
                text: "Clic: mostrar en el escritorio · Clic derecho: no mostrar / volver a mostrar"
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colSubtext
            }
        }

        // ---------- Fuentes ----------
        Flickable {
            visible: root.pestana === 1
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            contentHeight: fuentes.implicitHeight
            ScrollBar.vertical: StyledScrollBar {}
            ColumnLayout {
                id: fuentes
                width: parent.width
                spacing: 8

                Titulo { simbolo: "folder"; texto: "Carpetas de esta computadora"; detalle: FotosState.fotos.filter(f => f.fuente === "local").length + " fotos" }
                Repeater {
                    model: FotosState.ajustes.carpetas
                    delegate: Rectangle {
                        id: carpeta
                        required property string modelData
                        Layout.fillWidth: true
                        implicitHeight: 36
                        radius: Appearance.rounding.full
                        color: Appearance.colors.colSecondaryContainer
                        RowLayout {
                            anchors { fill: parent; leftMargin: 14; rightMargin: 4 }
                            StyledText { Layout.fillWidth: true; elide: Text.ElideMiddle; text: carpeta.modelData; color: Appearance.colors.colOnSecondaryContainer }
                            Boton { simbolo: "close"; texto: ""; implicitWidth: 28; implicitHeight: 28; onClicked: FotosState.quitarCarpeta(carpeta.modelData) }
                        }
                    }
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    TextField {
                        id: campo
                        Layout.fillWidth: true
                        placeholderText: "/ruta/a/la/carpeta"
                        color: Appearance.colors.colOnLayer0
                        placeholderTextColor: Appearance.colors.colSubtext
                        background: Rectangle { radius: Appearance.rounding.full; color: Appearance.colors.colLayer2; border.width: 1; border.color: Appearance.colors.colOutlineVariant }
                        leftPadding: 14
                        onAccepted: { FotosState.agregarCarpeta(text); text = "" }
                    }
                    Boton { simbolo: "add"; texto: "Agregar"; onClicked: { if (campo.text) { FotosState.agregarCarpeta(campo.text); campo.text = "" } else FotosState.elegirCarpeta() } }
                }

                Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Appearance.colors.colOutlineVariant }
                Titulo {
                    simbolo: "add_to_drive"
                    texto: "Google Drive"
                    detalle: FotosState.drive.drive === "sin-rclone" ? "falta rclone (sudo pacman -S rclone)"
                        : FotosState.drive.drive === "conectado" ? "conectado · " + FotosState.drive.copias + " copias"
                        : FotosState.drive.drive === "desconectado" ? "sin conectar" : "…"
                }
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    StyledText { text: "Carpeta en Drive:"; color: Appearance.colors.colOnLayer0 }
                    TextField {
                        Layout.fillWidth: true
                        text: FotosState.ajustes.driveCarpeta
                        color: Appearance.colors.colOnLayer0
                        background: Rectangle { radius: Appearance.rounding.full; color: Appearance.colors.colLayer2; border.width: 1; border.color: Appearance.colors.colOutlineVariant }
                        leftPadding: 14
                        onEditingFinished: FotosState.poner("driveCarpeta", text.trim() || "Fotos")
                    }
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    Boton {
                        simbolo: "login"; texto: "Conectar"
                        visible: FotosState.drive.drive === "desconectado"
                        enabled: !FotosState.tarea
                        onClicked: FotosState.correr("drive-conectar")
                    }
                    Boton {
                        simbolo: "sync"; texto: FotosState.tarea === "drive-sincronizar" ? "Sincronizando…" : "Sincronizar ahora"
                        visible: FotosState.drive.drive === "conectado"
                        enabled: !FotosState.tarea
                        onClicked: FotosState.correr("drive-sincronizar")
                    }
                    Boton {
                        simbolo: "delete"; texto: root.confirmar === "drive" ? "¿Seguro? clic otra vez" : "Borrar copias"
                        visible: FotosState.drive.copias > 0
                        onClicked: {
                            if (root.confirmar === "drive") { FotosState.correr("borrar-copias", ["drive"]); root.confirmar = "" }
                            else root.confirmar = "drive"
                        }
                    }
                }

                Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Appearance.colors.colOutlineVariant }
                Titulo {
                    simbolo: "photo_library"
                    texto: "Google Fotos"
                    detalle: !FotosState.google.credenciales ? "faltan credenciales" : FotosState.google.copias + " copias"
                }
                StyledText {
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    text: FotosState.google.credenciales
                        ? "Google solo permite usar las fotos que elijas en su selector. Para agregar más, vuelve a elegir."
                        : "Google solo permite usar las fotos que elijas en su selector, y pide credenciales propias: en console.cloud.google.com crea un proyecto, activa «Photos Picker API», crea un ID de cliente OAuth tipo «App de escritorio» (agrégate como usuario de prueba) y guarda el JSON como ~/.config/lalo-widgets/google-cliente.json"
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: Appearance.colors.colSubtext
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 6
                    Boton {
                        simbolo: "add_photo_alternate"
                        texto: FotosState.tarea === "fotos-elegir" ? "Esperando al navegador…" : "Elegir fotos"
                        enabled: FotosState.google.credenciales && !FotosState.tarea
                        onClicked: FotosState.correr("fotos-elegir")
                    }
                    Boton {
                        simbolo: "delete"; texto: root.confirmar === "googlefotos" ? "¿Seguro? clic otra vez" : "Borrar copias"
                        visible: FotosState.google.copias > 0
                        onClicked: {
                            if (root.confirmar === "googlefotos") { FotosState.correr("borrar-copias", ["googlefotos"]); root.confirmar = "" }
                            else root.confirmar = "googlefotos"
                        }
                    }
                }
            }
        }
    }
}
