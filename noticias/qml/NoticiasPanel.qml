pragma ComponentBehavior: Bound

import qs
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.noticias
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell

// Noticias de espectáculos y belleza. Sustituye a la pestaña de IA de la barra lateral izquierda.
Item {
    id: root

    property bool shown: GlobalStates.sidebarLeftOpen && SwipeView.isCurrentItem
    property string filtro: ""              // "", "espectaculos", "belleza"
    readonly property var lista: NoticiasState.noticias.filter(n => !filtro || n.categoria === filtro)
    onShownChanged: if (shown) NoticiasState.abrir()
    Component.onCompleted: if (shown) NoticiasState.abrir()     // primera pestaña: ya nace visible

    function hace(t) {
        if (!t) return ""
        const m = Math.max(0, Math.round((Date.now() / 1000 - t) / 60))
        return m < 60 ? `hace ${m} min` : m < 1440 ? `hace ${Math.round(m / 60)} h` : `hace ${Math.round(m / 1440)} d`
    }

    component Chip: RippleButton {
        id: c
        property string simbolo
        property string texto
        implicitHeight: 30
        implicitWidth: fila.implicitWidth + 22
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colSecondaryContainer
        colBackgroundHover: Appearance.colors.colSecondaryContainerHover
        contentItem: RowLayout {
            id: fila
            spacing: 5
            MaterialSymbol {
                text: c.simbolo
                iconSize: 16
                fill: c.toggled ? 1 : 0
                color: c.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
            }
            StyledText {
                text: c.texto
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: c.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
            }
        }
    }

    ColumnLayout {
        anchors { fill: parent; margins: 10 }
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            Repeater {
                model: [["favorite", "Todo", ""], ["star", "Espectáculos", "espectaculos"], ["brush", "Belleza", "belleza"]]
                delegate: Chip {
                    required property var modelData
                    simbolo: modelData[0]
                    texto: modelData[1]
                    toggled: root.filtro === modelData[2]
                    onClicked: root.filtro = modelData[2]
                }
            }
            Item { Layout.fillWidth: true }
            RippleButton {
                implicitWidth: 30
                implicitHeight: 30
                buttonRadius: Appearance.rounding.full
                enabled: !NoticiasState.cargando
                onClicked: NoticiasState.forzar()
                contentItem: MaterialSymbol {
                    horizontalAlignment: Text.AlignHCenter
                    text: "refresh"
                    iconSize: 18
                    color: Appearance.colors.colOnLayer1
                    RotationAnimation on rotation { running: NoticiasState.cargando; from: 0; to: 360; duration: 900; loops: Animation.Infinite }
                }
            }
        }

        ListView {
            id: vista
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 8
            model: root.lista
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {}
            cacheBuffer: 400                         // pocas tarjetas fuera de la vista: menos memoria y CPU
            delegate: RippleButton {
                id: tarjeta
                required property var modelData
                width: vista.width
                implicitHeight: 92
                buttonRadius: Appearance.rounding.normal
                colBackground: Cristal.recuadroIzquierda(Appearance.colors.colLayer1)
                colBackgroundHover: Appearance.colors.colLayer1Hover
                onClicked: Qt.openUrlExternally(modelData.enlace)
                contentItem: RowLayout {
                    spacing: 10
                    Rectangle {
                        Layout.preferredWidth: 104
                        Layout.preferredHeight: 76
                        Layout.leftMargin: 8
                        radius: Appearance.rounding.small
                        color: Appearance.colors.colSecondaryContainer
                        clip: true
                        MaterialSymbol {
                            anchors.centerIn: parent
                            visible: foto.status !== Image.Ready
                            text: tarjeta.modelData.categoria === "belleza" ? "brush" : "star"
                            iconSize: 26
                            color: Appearance.colors.colOnSecondaryContainer
                        }
                        Image {
                            id: foto
                            anchors.fill: parent
                            source: tarjeta.modelData.imagen ?? ""
                            sourceSize.width: 208                // miniatura pequeña: poca memoria
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            cache: true
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.rightMargin: 8
                        spacing: 3
                        StyledText {
                            Layout.fillWidth: true
                            text: tarjeta.modelData.titulo
                            wrapMode: Text.Wrap
                            maximumLineCount: 2
                            elide: Text.ElideRight
                            font.weight: Font.Medium
                            color: Appearance.colors.colOnLayer1
                        }
                        RowLayout {
                            spacing: 4
                            MaterialSymbol {
                                text: "favorite"
                                fill: 1
                                iconSize: 12
                                color: Appearance.colors.colPrimary
                            }
                            StyledText {
                                text: tarjeta.modelData.fuente + " · " + root.hace(tarjeta.modelData.fecha)
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: Appearance.colors.colSubtext
                            }
                        }
                    }
                }
            }
            StyledText {
                anchors.centerIn: parent
                width: parent.width - 40
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.Wrap
                visible: vista.count === 0
                text: NoticiasState.cargando ? "Buscando noticias…" : "Sin noticias por ahora ♡\nRevisa la conexión y toca actualizar."
                color: Appearance.colors.colSubtext
            }
        }

        StyledText {
            Layout.fillWidth: true
            visible: NoticiasState.errores.length > 0
            text: "Sin respuesta de: " + NoticiasState.errores.join(", ")
            elide: Text.ElideRight
            font.pixelSize: Appearance.font.pixelSize.smallest
            color: Appearance.colors.colSubtext
        }
    }
}
