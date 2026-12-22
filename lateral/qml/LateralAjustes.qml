pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.lateral
import QtQuick
import QtQuick.Layouts

// Elegir y ordenar las herramientas. Sale del engrane del dock y también está en el panel de Ajustes.
ColumnLayout {
    id: root
    readonly property bool busy: llevo !== ""
    property string llevo: ""
    readonly property real alto: 38
    spacing: 2

    RowLayout {
        spacing: 4
        Repeater {
            model: [["auto", "Se asoma"], ["fijo", "Fijo"], ["no", "Oculto"]]
            delegate: RippleButton {
                id: bo
                required property var modelData
                readonly property bool puesto: !LateralState.ver ? modelData[0] === "no" : modelData[0] === LateralState.modo
                Layout.fillWidth: true
                implicitHeight: 30
                buttonRadius: Appearance.rounding.full
                toggled: puesto
                colBackground: Cristal.tono(Cristal.texto, 0.08)
                onClicked: { LateralState.ponerVer(modelData[0] !== "no"); if (modelData[0] !== "no") LateralState.ponerModo(modelData[0]) }
                contentItem: StyledText {
                    horizontalAlignment: Text.AlignHCenter
                    text: bo.modelData[1]
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: bo.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer0
                }
            }
        }
    }
    StyledText { Layout.topMargin: 8; text: LateralState.puestas.length + " de " + LateralState.maximo + " en el dock"; font.pixelSize: Appearance.font.pixelSize.smaller; color: Cristal.suave }

    Repeater {
        model: LateralState.puestas.map(h => h.id)
        delegate: Item {
            id: fila
            required property string modelData
            readonly property var h: LateralState.todas.find(t => t.id === modelData) ?? ({})
            property real corre: 0
            Layout.fillWidth: true
            implicitHeight: root.alto
            z: asa.pressed ? 1 : 0
            Rectangle {
                y: fila.corre
                width: parent.width; height: parent.height
                radius: 14
                color: asa.pressed ? Appearance.m3colors.m3surfaceContainerHigh : "transparent"
                RowLayout {
                    anchors { fill: parent; leftMargin: 6; rightMargin: 4 }
                    spacing: 10
                    MaterialSymbol {
                        text: "drag_handle"; iconSize: 18; color: Cristal.suave
                        MouseArea {                          // arrastra para cambiar el orden
                            id: asa
                            property real desde: 0
                            anchors { fill: parent; margins: -8 }
                            cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                            preventStealing: true
                            onPressed: mouse => { desde = mapToItem(root, 0, mouse.y).y; root.llevo = fila.modelData }
                            onPositionChanged: mouse => fila.corre = mapToItem(root, 0, mouse.y).y - desde
                            onReleased: { const n = Math.round(fila.corre / (root.alto + root.spacing)); fila.corre = 0; root.llevo = ""; LateralState.mover(fila.modelData, n) }
                            onCanceled: { fila.corre = 0; root.llevo = "" }
                        }
                    }
                    MaterialSymbol { text: fila.h.simbolo ?? ""; iconSize: 18; color: Appearance.colors.colPrimary }
                    StyledText { Layout.fillWidth: true; text: fila.h.nombre ?? ""; color: Appearance.colors.colOnLayer0 }
                    RippleButton {
                        implicitWidth: 30; implicitHeight: 30; buttonRadius: 15
                        colBackground: "transparent"
                        onClicked: LateralState.alternar(fila.modelData)
                        contentItem: MaterialSymbol { horizontalAlignment: Text.AlignHCenter; text: "remove"; iconSize: 18; color: Appearance.colors.colOnLayer0 }
                    }
                }
            }
        }
    }
    StyledText { Layout.topMargin: 6; text: "Para agregar"; font.pixelSize: Appearance.font.pixelSize.smaller; color: Cristal.suave }
    Flow {
        Layout.fillWidth: true
        spacing: 6
        Repeater {
            model: LateralState.todas.filter(h => !LateralState.puestas.includes(h))
            delegate: RippleButton {
                id: mas
                required property var modelData
                implicitHeight: 32
                implicitWidth: dentro.implicitWidth + 24
                buttonRadius: Appearance.rounding.full
                enabled: LateralState.puestas.length < LateralState.maximo
                colBackground: Cristal.tono(Cristal.texto, 0.08)
                onClicked: LateralState.alternar(modelData.id)
                contentItem: Item {
                    Row {
                        id: dentro
                        anchors.centerIn: parent
                        spacing: 6
                        MaterialSymbol { text: mas.modelData.simbolo; iconSize: 16; color: Appearance.colors.colPrimary }
                        StyledText { text: mas.modelData.nombre; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colOnLayer0 }
                    }
                }
            }
        }
    }
}
