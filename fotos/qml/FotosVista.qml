pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.fotos
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Layouts
import Quickshell.Widgets

// Marco del widget del escritorio: foto con fundido y controles al pasar el mouse.
Item {
    id: root

    property bool shown: true
    readonly property var a: FotosState.ajustes
    readonly property string fuente: (FotosState.fotos.find(f => f.ruta === FotosState.actual)?.fuente) ?? ""
    component Capa: Image {
        property bool delante: false
        anchors.fill: parent
        anchors.margins: root.a.recortar ? 0 : 6
        sourceSize.width: root.width * 1.5
        fillMode: root.a.recortar ? Image.PreserveAspectCrop : Image.PreserveAspectFit
        asynchronous: true
        opacity: delante && status === Image.Ready ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 900; easing.type: Easing.InOutQuad } }
    }
    property bool usarB: false
    function cambiar() {
        const siguiente = usarB ? capaA : capaB
        siguiente.source = FotosState.url(FotosState.actual)
        usarB = !usarB
    }
    Connections {
        target: FotosState
        function onActualChanged() { root.cambiar() }
    }
    implicitWidth: a.ancho
    implicitHeight: Math.round(a.ancho * 2 / 3)

    Component.onCompleted: { FotosState.listar(); cambiar() }

    ClippingRectangle {
        id: marco
        anchors.fill: parent
        radius: Appearance.rounding.large
        color: Cristal.fondo
        border.width: 1
        border.color: Cristal.borde

        // Dos imágenes que se alternan para el fundido
        Capa { id: capaA; delante: !root.usarB }
        Capa { id: capaB; delante: root.usarB }

        StyledText {
            anchors.centerIn: parent
            visible: !FotosState.actual
            width: parent.width - 40
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
            text: FotosState.cargando ? "Buscando fotos…" : "Sin fotos. Agrega una carpeta en el gestor de fotos (icono en la barra)."
            color: Appearance.colors.colOnLayer0
        }

        // Controles
        Rectangle {
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 8 }
            height: 40
            radius: height / 2
            color: Cristal.fondo
            opacity: hover.hovered && FotosState.actual ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: 180 } }
            RowLayout {
                anchors { fill: parent; leftMargin: 10; rightMargin: 6 }
                spacing: 4
                MaterialSymbol {
                    text: root.fuente === "drive" ? "add_to_drive" : root.fuente === "googlefotos" ? "photo_library" : "folder"
                    iconSize: 16
                    color: Appearance.colors.colSubtext
                }
                StyledText {
                    Layout.fillWidth: true
                    elide: Text.ElideMiddle
                    text: FotosState.actual.split("/").pop()
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: Appearance.colors.colOnLayer0
                }
                Repeater {
                    model: [["skip_previous", () => FotosState.anterior()],
                            [FotosState.pausa ? "play_arrow" : "pause", () => FotosState.pausa = !FotosState.pausa],
                            ["skip_next", () => FotosState.siguiente()],
                            ["open_in_new", () => Qt.openUrlExternally(FotosState.url(FotosState.actual))],
                            ["hide_image", () => FotosState.excluir(FotosState.actual, true)]]
                    delegate: RippleButton {
                        id: b
                        required property var modelData
                        implicitWidth: 30
                        implicitHeight: 30
                        buttonRadius: Appearance.rounding.full
                        colBackground: "transparent"
                        colBackgroundHover: Appearance.colors.colSecondaryContainerHover
                        onClicked: b.modelData[1]()
                        contentItem: MaterialSymbol {
                            text: b.modelData[0]
                            iconSize: 18
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                            color: Appearance.colors.colOnLayer0
                        }
                    }
                }
            }
        }
        StyledText {
            visible: root.a.nombre && FotosState.actual && !hover.hovered
            anchors { left: parent.left; bottom: parent.bottom; margins: 12 }
            text: FotosState.actual.split("/").pop()
            font.pixelSize: Appearance.font.pixelSize.smaller
            color: "white"
            style: Text.Outline
            styleColor: "#80000000"
        }
    }
    HoverHandler { id: hover }
}
