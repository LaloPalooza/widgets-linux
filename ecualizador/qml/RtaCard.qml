pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ecualizador
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Layouts

// Contenido de la ventana del RTA. movable: se arrastra desde la cabecera y se redimensiona desde la esquina
// (en modo siempre al frente; como ventana normal lo mueve el compositor).
Rectangle {
    id: root

    property bool movable: false
    property bool live: true
    signal moveBy(real dx, real dy)
    signal resizeBy(real dx, real dy)
    signal released()

    radius: Appearance.rounding.large
    color: Cristal.fondo
    border.width: 1
    border.color: Cristal.borde

    component Boton: RippleButton {
        id: b
        property string simbolo
        implicitWidth: 28
        implicitHeight: 28
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colSecondaryContainer
        colBackgroundHover: Appearance.colors.colSecondaryContainerHover
        contentItem: MaterialSymbol {
            text: b.simbolo
            iconSize: 17
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: b.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
        }
    }

    ColumnLayout {
        anchors { fill: parent; margins: 12 }
        spacing: 8

        Item {
            Layout.fillWidth: true
            implicitHeight: 28
            MouseArea {
                anchors.fill: parent
                enabled: root.movable
                cursorShape: root.movable ? (pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor) : Qt.ArrowCursor
                property point start
                onPressed: event => start = Qt.point(event.x, event.y)
                onPositionChanged: event => { if (pressed) root.moveBy(event.x - start.x, event.y - start.y) }
                onReleased: root.released()
            }
            RowLayout {
                anchors.fill: parent
                spacing: 6
                MaterialSymbol { text: "graphic_eq"; iconSize: 18; color: Appearance.colors.colPrimary }
                StyledText {
                    Layout.fillWidth: true
                    text: "Analizador (RTA)"
                    color: Appearance.colors.colOnLayer0
                }
                RtaModo {}
                Boton {
                    simbolo: "push_pin"
                    toggled: RtaState.onTop
                    onClicked: RtaState.setOnTop(!RtaState.onTop)
                    StyledToolTip { text: RtaState.onTop ? "Quitar de siempre al frente" : "Siempre al frente" }
                }
                Boton {
                    simbolo: "close"
                    onClicked: RtaState.setFloating(false)
                    StyledToolTip { text: "Volver al ecualizador" }
                }
            }
        }

        RtaView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            live: root.live
        }
    }

    // Esquina para cambiar el tamaño
    MouseArea {
        visible: root.movable
        anchors { right: parent.right; bottom: parent.bottom }
        width: 18
        height: 18
        cursorShape: Qt.SizeFDiagCursor
        property point start
        onPressed: event => start = Qt.point(event.x, event.y)
        onPositionChanged: event => { if (pressed) root.resizeBy(event.x - start.x, event.y - start.y) }
        onReleased: root.released()
        MaterialSymbol {
            anchors.centerIn: parent
            text: "drag_handle"
            rotation: -45
            iconSize: 14
            color: Appearance.colors.colSubtext
        }
    }
}
