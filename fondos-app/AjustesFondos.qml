pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts

// Ajustes de la app Fondos (los dos tipos de interfaz los comparten). Se guardan en ~/.config/lalo-widgets/fondos-app.json.
Rectangle {
    id: p
    required property var app
    property real u: 1
    readonly property var aj: app.ajustes

    implicitWidth: 330 * u
    implicitHeight: col.implicitHeight + 32 * u
    radius: 16 * u
    color: app.alfa(app.fondo, 0.96)
    border.width: 1
    border.color: app.alfa(app.texto, 0.10)

    component Opcion: Rectangle {
        id: o
        property string simbolo
        property string texto
        property bool activo: false
        signal elegida
        Layout.fillWidth: true
        implicitHeight: 38 * p.u
        radius: height / 2
        color: activo ? p.app.primario : (zona.containsMouse ? p.app.alfa(p.app.texto, 0.10) : p.app.alfa(p.app.texto, 0.05))
        Behavior on color { ColorAnimation { duration: 180 } }
        RowLayout {
            anchors.centerIn: parent
            spacing: 6 * p.u
            Text { text: o.simbolo; font.family: p.app.iconos; font.pixelSize: 18 * p.u; color: o.activo ? p.app.sobrePrimario : p.app.texto }
            Text { text: o.texto; font.pixelSize: 13 * p.u; color: o.activo ? p.app.sobrePrimario : p.app.texto }
        }
        MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: o.elegida() }
    }

    component Interruptor: Item {
        id: s
        property bool activo
        signal cambiado(bool valor)
        implicitWidth: 44 * p.u
        implicitHeight: 24 * p.u
        Rectangle {
            anchors.fill: parent
            radius: height / 2
            color: s.activo ? p.app.primario : p.app.alfa(p.app.texto, 0.16)
            Behavior on color { ColorAnimation { duration: 180 } }
            Rectangle {
                width: parent.height - 6 * p.u
                height: width
                radius: width / 2
                y: 3 * p.u
                x: s.activo ? parent.width - width - 3 * p.u : 3 * p.u
                color: s.activo ? p.app.sobrePrimario : p.app.texto
                Behavior on x { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
            }
        }
        MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: s.cambiado(!s.activo) }
    }

    component Fila: RowLayout {
        id: f
        property string texto
        property string detalle
        property bool activo
        signal cambiado(bool valor)
        Layout.fillWidth: true
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 1
            Text { text: f.texto; font.pixelSize: 13 * p.u; color: p.app.texto }
            Text { visible: f.detalle.length > 0; text: f.detalle; font.pixelSize: 11 * p.u; color: p.app.sutil; wrapMode: Text.Wrap; Layout.fillWidth: true }
        }
        Interruptor { activo: f.activo; onCambiado: v => f.cambiado(v) }
    }

    ColumnLayout {
        id: col
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 * p.u }
        spacing: 12 * p.u

        RowLayout {
            spacing: 8 * p.u
            Text { text: "tune"; font.family: p.app.iconos; font.pixelSize: 20 * p.u; color: p.app.primario }
            Text { text: "Ajustes de Fondos"; font.pixelSize: 15 * p.u; font.weight: Font.DemiBold; color: p.app.texto }
        }

        Text { text: "Interfaz"; font.pixelSize: 11 * p.u; color: p.app.sutil }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8 * p.u
            Opcion { simbolo: "view_carousel"; texto: "Abanico"; activo: p.aj.interfaz === "abanico"; onElegida: p.app.ponerInterfaz("abanico") }
            Opcion { simbolo: "grid_view"; texto: "Clásica"; activo: p.aj.interfaz !== "abanico"; onElegida: p.app.ponerInterfaz("clasica") }
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6 * p.u
            RowLayout {
                Layout.fillWidth: true
                Text { text: "Desenfoque del fondo (abanico)"; font.pixelSize: 13 * p.u; color: p.app.texto; Layout.fillWidth: true }
                Text { text: Math.round(p.aj.desenfoque * 100) + " %"; font.pixelSize: 11 * p.u; color: p.app.sutil }
            }
            Item {         // deslizador propio (colores del tema)
                id: barra
                Layout.fillWidth: true
                implicitHeight: 22 * p.u
                property real valor: p.aj.desenfoque
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width
                    height: 6 * p.u
                    radius: height / 2
                    color: p.app.alfa(p.app.texto, 0.14)
                    Rectangle { width: parent.width * barra.valor; height: parent.height; radius: parent.radius; color: p.app.primario }
                }
                Rectangle {
                    width: 18 * p.u
                    height: width
                    radius: width / 2
                    anchors.verticalCenter: parent.verticalCenter
                    x: barra.valor * (barra.width - width)
                    color: p.app.primario
                    border.width: 3 * p.u
                    border.color: p.app.fondo
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    function poner(x) { barra.valor = Math.max(0, Math.min(1, x / width)) }
                    onPressed: m => poner(m.x)
                    onPositionChanged: m => { if (pressed) poner(m.x) }
                    onReleased: p.app.ponerAjuste("desenfoque", Math.round(barra.valor * 100) / 100)
                }
                Connections { target: p.aj; function onDesenfoqueChanged() { barra.valor = p.aj.desenfoque } }
            }
        }

        Fila {
            texto: "Paleta en las tarjetas"
            detalle: "Los colores que tendría el tema con cada fondo"
            activo: p.aj.paletas
            onCambiado: v => p.app.ponerAjuste("paletas", v)
        }
        Fila {
            texto: "Animaciones completas"
            detalle: "Apagadas: más cortas y sin escalonar (equipos modestos)"
            activo: p.aj.animaciones
            onCambiado: v => p.app.ponerAjuste("animaciones", v)
        }

        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: p.app.alfa(p.app.texto, 0.10) }
        Text { text: "Atajos"; font.pixelSize: 11 * p.u; color: p.app.sutil }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 4 * p.u
            Repeater {
                model: p.app.atajos
                delegate: RowLayout {
                    id: atajo
                    required property var modelData
                    spacing: 8 * p.u
                    Rectangle {
                        implicitWidth: tecla.implicitWidth + 12 * p.u
                        implicitHeight: 20 * p.u
                        radius: 6 * p.u
                        color: p.app.alfa(p.app.texto, 0.08)
                        Text { id: tecla; anchors.centerIn: parent; text: atajo.modelData[0]; font.pixelSize: 11 * p.u; color: p.app.texto }
                    }
                    Text { text: atajo.modelData[1]; font.pixelSize: 11 * p.u; color: p.app.sutil }
                }
            }
        }
    }
}
