import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts

// Tarjetita del tablero: nombre e icono arriba, cifra delgada con su pastilla y la gráfica (hijos) abajo.
Rectangle {
    id: f
    property string nombre
    property string simbolo
    property string valor
    property string unidad
    property string estado
    property bool aviso: false
    default property alias grafica: abajo.data
    readonly property color tono: aviso ? Appearance.colors.colError : Appearance.colors.colPrimary
    implicitHeight: 128
    radius: 20
    border.width: 1
    border.color: Cristal.tono(Cristal.texto, 0.07)
    gradient: Gradient {
        GradientStop { position: 0; color: Cristal.tono(Cristal.texto, 0.035) }
        GradientStop { position: 1; color: Cristal.tono(Cristal.texto, 0.075) }
    }

    ColumnLayout {
        anchors { fill: parent; leftMargin: 14; rightMargin: 12; topMargin: 10; bottomMargin: 10 }
        spacing: 2
        RowLayout {
            StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: f.nombre; font.pixelSize: Appearance.font.pixelSize.smaller; color: Cristal.suave }
            MaterialSymbol { text: f.simbolo; iconSize: 16; color: Cristal.suave }
        }
        RowLayout {
            visible: f.valor !== ""
            spacing: 4
            StyledText { id: cifra; text: f.valor; font.pixelSize: 25; color: Appearance.colors.colOnLayer0 }
            StyledText { Layout.alignment: Qt.AlignBaseline; Layout.fillWidth: true; elide: Text.ElideRight; text: f.unidad; font.pixelSize: Appearance.font.pixelSize.smaller; color: Cristal.suave }
            Rectangle {
                visible: f.estado !== ""
                implicitWidth: pastilla.implicitWidth + 18; implicitHeight: 21; radius: 11
                color: Qt.rgba(f.tono.r, f.tono.g, f.tono.b, 0.17)
                StyledText { id: pastilla; anchors.centerIn: parent; text: f.estado; font.pixelSize: Appearance.font.pixelSize.smallest; color: f.tono }
            }
        }
        Item { id: abajo; Layout.fillWidth: true; Layout.fillHeight: true }
    }
}
