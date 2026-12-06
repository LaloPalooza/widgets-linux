pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.fondos
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

// Selector de fondos (versión sencilla): buscar en Wallhaven o ver los descargados, previsualizar, descargar y aplicar.
// Se abre con: qs -c ii ipc call fondos toggle (o el lanzador "Fondos de pantalla").
Scope {
    id: root

    // Aquí y no en FondosState: un singleton se crea al usarse y su IpcHandler podía no registrarse
    IpcHandler {
        target: "fondos"
        function toggle(): void { FondosState.abierta = !FondosState.abierta }
        function open(): void { FondosState.abierta = true }
        function close(): void { FondosState.abierta = false }
    }

    Loader {
        active: FondosState.abierta
        sourceComponent: FloatingWindow {
            id: ventana
            title: "Fondos de pantalla"         // regla de Hyprland: flotante y centrada
            implicitWidth: 1100
            implicitHeight: 680
            color: Appearance.colors.colLayer0
            onVisibleChanged: if (!visible) FondosState.abierta = false
            Component.onCompleted: {
                FondosState.cargarLocales()
                if (!FondosState.resultados.length) FondosState.buscar("")
            }

            property int fuente: 0                 // 0 internet, 1 mis fondos
            property var elegido: null             // {id?, miniatura?, ruta?, res?, peso}
            readonly property var modelo: fuente === 0 ? FondosState.resultados : FondosState.locales
            function local(id) {
                return FondosState.locales.find(l => l.nombre === "wallhaven-" + id)
            }
            function mb(b) { return ((b ?? 0) / 1048576).toFixed(1) + " MB" }

            component Boton: RippleButton {
                id: b
                property string simbolo
                property string texto
                implicitHeight: 34
                implicitWidth: fila.implicitWidth + 24
                buttonRadius: Appearance.rounding.full
                colBackground: Appearance.colors.colSecondaryContainer
                colBackgroundHover: Appearance.colors.colSecondaryContainerHover
                opacity: enabled ? 1 : 0.45
                contentItem: RowLayout {
                    id: fila
                    spacing: 6
                    MaterialSymbol {
                        visible: b.simbolo.length > 0
                        text: b.simbolo
                        iconSize: 18
                        color: b.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                    }
                    StyledText {
                        visible: b.texto.length > 0
                        text: b.texto
                        color: b.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                    }
                }
            }

            RowLayout {
                anchors { fill: parent; margins: 14 }
                spacing: 14

                // ---------------------------------------------------- Selector
                ColumnLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 10

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Boton { simbolo: "public"; texto: "Internet"; toggled: ventana.fuente === 0; onClicked: ventana.fuente = 0 }
                        Boton {
                            simbolo: "folder"; texto: "Mis fondos (" + FondosState.locales.length + ")"
                            toggled: ventana.fuente === 1
                            onClicked: { ventana.fuente = 1; FondosState.cargarLocales() }
                        }
                        TextField {
                            id: campo
                            visible: ventana.fuente === 0
                            Layout.fillWidth: true
                            placeholderText: "Buscar en Wallhaven (en inglés: mountain, city night, forest…). Vacío: los más populares"
                            color: Appearance.colors.colOnLayer1
                            placeholderTextColor: Appearance.colors.colSubtext
                            background: Rectangle { radius: Appearance.rounding.full; color: Appearance.colors.colLayer2 }
                            leftPadding: 14
                            onAccepted: FondosState.buscar(text)
                        }
                        Item { visible: ventana.fuente === 1; Layout.fillWidth: true }
                        Boton { visible: ventana.fuente === 0; simbolo: "search"; texto: "Buscar"; onClicked: FondosState.buscar(campo.text) }
                    }

                    GridView {
                        id: rejilla
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        cellWidth: width / Math.max(1, Math.floor(width / 200))
                        cellHeight: cellWidth * 9 / 16
                        model: ventana.modelo
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical: ScrollBar {}
                        // Al llegar al final de los resultados de internet, cargar la página siguiente
                        onAtYEndChanged: if (atYEnd && ventana.fuente === 0 && count > 0 && FondosState.pagina < FondosState.ultima) FondosState.mas()
                        delegate: Item {
                            id: celda
                            required property var modelData
                            width: rejilla.cellWidth
                            height: rejilla.cellHeight
                            readonly property bool elegida: ventana.elegido === modelData
                            Rectangle {
                                anchors { fill: parent; margins: 4 }
                                radius: Appearance.rounding.small
                                color: Appearance.colors.colLayer2
                                border.width: celda.elegida ? 3 : 0
                                border.color: Appearance.colors.colPrimary
                                clip: true
                                Image {
                                    anchors { fill: parent; margins: celda.elegida ? 3 : 0 }
                                    source: celda.modelData.miniatura ?? ("file://" + celda.modelData.ruta)
                                    sourceSize.width: 400
                                    fillMode: Image.PreserveAspectCrop
                                    asynchronous: true
                                    cache: true
                                }
                                MaterialSymbol {
                                    visible: ventana.fuente === 0 && !!ventana.local(celda.modelData.id)
                                    anchors { right: parent.right; top: parent.top; margins: 6 }
                                    text: "download_done"
                                    iconSize: 18
                                    color: "white"
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: ventana.elegido = celda.modelData
                                    onDoubleClicked: aplicar.clicked()
                                }
                            }
                        }
                    }

                    StyledText {
                        Layout.fillWidth: true
                        text: FondosState.buscando ? "Buscando…"
                            : ventana.fuente === 0 ? `${FondosState.resultados.length} resultados · página ${FondosState.pagina} de ${FondosState.ultima}`
                            : FondosState.locales.length ? "En ~/Imágenes/Wallpapers (los mismos que ve el selector de end-4)"
                            : "Aún no has descargado fondos"
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: Appearance.colors.colSubtext
                    }
                }

                // ---------------------------------------------------- Vista previa
                ColumnLayout {
                    Layout.preferredWidth: 420
                    Layout.fillHeight: true
                    spacing: 10

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.preferredHeight: width * 9 / 16
                        radius: Appearance.rounding.normal
                        color: Appearance.colors.colLayer2
                        clip: true
                        Image {
                            anchors.fill: parent
                            source: !ventana.elegido ? "" : (ventana.elegido.miniatura ?? ("file://" + ventana.elegido.ruta))
                            sourceSize.width: 840
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                        }
                        StyledText {
                            visible: !ventana.elegido
                            anchors.centerIn: parent
                            text: "Elige un fondo para verlo aquí"
                            color: Appearance.colors.colSubtext
                        }
                    }

                    StyledText {
                        Layout.fillWidth: true
                        visible: !!ventana.elegido
                        wrapMode: Text.Wrap
                        text: !ventana.elegido ? "" : ventana.elegido.ruta
                            ? `${ventana.elegido.nombre}\n${ventana.mb(ventana.elegido.peso)}`
                            : `Wallhaven ${ventana.elegido.id} · ${ventana.elegido.res} · ${ventana.mb(ventana.elegido.peso)}`
                              + (ventana.local(ventana.elegido.id) ? "\nYa descargado" : "")
                        color: Appearance.colors.colOnLayer0
                    }

                    // Colores principales de la imagen (Wallhaven)
                    Row {
                        visible: !!ventana.elegido?.colores?.length
                        spacing: 6
                        Repeater {
                            model: ventana.elegido?.colores ?? []
                            delegate: Rectangle {
                                required property string modelData
                                width: 22; height: 22; radius: 11
                                color: modelData
                                border.width: 1
                                border.color: Appearance.colors.colOutlineVariant
                            }
                        }
                    }

                    Item { Layout.fillHeight: true }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 8
                        Boton {
                            visible: ventana.fuente === 0
                            enabled: !!ventana.elegido && !ventana.local(ventana.elegido.id) && !FondosState.descargando
                            simbolo: "download"
                            texto: FondosState.descargando && !FondosState.aplicarAlTerminar ? "Descargando…" : "Descargar"
                            onClicked: FondosState.descargar(ventana.elegido.id, false)
                        }
                        Item { Layout.fillWidth: true }
                        Boton {
                            id: aplicar
                            enabled: !!ventana.elegido && !FondosState.descargando
                            toggled: true
                            simbolo: "wallpaper"
                            texto: FondosState.descargando && FondosState.aplicarAlTerminar ? "Descargando…" : "Aplicar"
                            onClicked: {
                                const e = ventana.elegido
                                if (!e) return
                                if (e.ruta) FondosState.aplicar(e.ruta)
                                else if (ventana.local(e.id)) FondosState.aplicar(ventana.local(e.id).ruta)
                                else FondosState.descargar(e.id, true)
                            }
                        }
                    }

                    StyledText {
                        Layout.fillWidth: true
                        visible: FondosState.mensaje.length > 0
                        wrapMode: Text.Wrap
                        text: FondosState.mensaje
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: FondosState.error ? Appearance.colors.colError : Appearance.colors.colSubtext
                    }
                }
            }
        }
    }
}
