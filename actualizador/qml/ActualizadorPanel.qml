pragma ComponentBehavior: Bound

import qs.modules.ii.actualizador
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts

// Panel del actualizador: estado, veredicto de la IA, paquetes pendientes, noticias y botones.
Item {
    id: root

    property bool shown: true
    onShownChanged: if (shown) ActualizadorState.refrescar()
    readonly property bool busy: false
    readonly property var d: ActualizadorState.datos
    readonly property var ia: d.ia ?? null
    readonly property var lista: ActualizadorState.pendientes
    readonly property var noticias: d.noticias ?? []

    implicitWidth: 380
    implicitHeight: columna.implicitHeight + 32
    width: implicitWidth           // el Loader del popup no le da tamaño
    height: implicitHeight

    readonly property var textos: ({
        "al_dia": "Al día", "pendiente": "Listo para actualizar", "atencion": "Necesita revisión",
        "error": "Error", "revisando": "Revisando…", "actualizando": "Actualizando…"
    })

    component Fila: RowLayout {
        id: fila
        property string simbolo
        property string titulo
        property string valor
        property color tinte: Appearance.colors.colOnLayer1
        Layout.fillWidth: true
        spacing: 10
        MaterialSymbol { text: fila.simbolo; iconSize: 18; color: fila.tinte }
        StyledText { text: fila.titulo; color: Appearance.colors.colSubtext; font.pixelSize: Appearance.font.pixelSize.small }
        StyledText {
            Layout.fillWidth: true
            Layout.preferredWidth: 10      // sin esto, el texto largo ensancha la fila fuera del panel
            Layout.minimumWidth: 0
            horizontalAlignment: Text.AlignRight
            elide: Text.ElideRight
            text: fila.valor
            color: Appearance.colors.colOnLayer1
            font.pixelSize: Appearance.font.pixelSize.small
        }
    }

    component Boton: RippleButton {
        id: b
        property string simbolo
        property string texto
        property bool primario: false
        Layout.fillWidth: true
        implicitHeight: 38
        buttonRadius: Appearance.rounding.full
        colBackground: primario ? Appearance.colors.colPrimary : Appearance.colors.colSecondaryContainer
        colBackgroundHover: primario ? Appearance.colors.colPrimaryHover : Appearance.colors.colSecondaryContainerHover
        opacity: enabled ? 1 : 0.45
        contentItem: RowLayout {
            spacing: 6
            Item { Layout.fillWidth: true }
            MaterialSymbol {
                text: b.simbolo; iconSize: 18
                color: b.primario ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
            }
            StyledText {
                text: b.texto
                color: b.primario ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
            }
            Item { Layout.fillWidth: true }
        }
    }

    ColumnLayout {
        id: columna
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
        spacing: 12

        // Encabezado
        RowLayout {
            spacing: 12
            Rectangle {
                implicitWidth: 42; implicitHeight: 42; radius: 21
                color: ActualizadorState.atencion ? Appearance.m3colors.m3errorContainer : Appearance.colors.colPrimaryContainer
                MaterialSymbol {
                    anchors.centerIn: parent
                    text: ActualizadorState.atencion ? "update_disabled" : ActualizadorState.estado === "al_dia" ? "verified" : "update"
                    fill: 1
                    iconSize: 22
                    color: ActualizadorState.atencion ? Appearance.m3colors.m3onErrorContainer : Appearance.colors.colOnPrimaryContainer
                }
            }
            ColumnLayout {
                spacing: 0
                Layout.fillWidth: true
                StyledText { text: "Actualizaciones"; font.pixelSize: Appearance.font.pixelSize.large; color: Appearance.colors.colOnLayer0 }
                StyledText {
                    text: ActualizadorState.instalado ? (root.textos[ActualizadorState.estado] ?? "Sin revisar") : "Servicio sin instalar"
                    color: ActualizadorState.atencion ? Appearance.m3colors.m3error : Appearance.colors.colSubtext
                    font.pixelSize: Appearance.font.pixelSize.small
                }
            }
        }

        // Mensaje
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: mensaje.implicitHeight + 20
            radius: Appearance.rounding.normal
            color: Appearance.colors.colLayer1
            StyledText {
                id: mensaje
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 12 }
                wrapMode: Text.Wrap
                text: ActualizadorState.aviso || (ActualizadorState.instalado ? (root.d.mensaje ?? "")
                      : "Ejecuta el comando con sudo que muestra el instalador (módulo actualizador).")
                color: Appearance.colors.colOnLayer1
            }
        }

        // Fechas
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6
            Fila { simbolo: "history"; titulo: "Última actualización"; valor: ActualizadorState.fecha(root.d.ultima, false) }
            Fila { simbolo: "event"; titulo: "Próxima"; valor: root.d.proxima && new Date(root.d.proxima) < new Date() ? "ya toca" : ActualizadorState.fecha(root.d.proxima, false) }
            Fila { simbolo: "search"; titulo: "Última revisión"; valor: ActualizadorState.fecha(root.d.revision, true) }
            Fila {
                simbolo: "psychology"
                titulo: "IA"
                tinte: root.ia?.conflicto ? Appearance.m3colors.m3error : Appearance.colors.colPrimary
                valor: !root.d.revision ? "—"
                     : !root.ia ? (root.noticias.length && root.lista.length ? "no disponible (decidieron las reglas)" : "sin noticias que revisar")
                     : root.ia.conflicto ? "pide pasos a mano" : root.ia.revisadas + " noticia(s), sin pasos a mano"
            }
        }
        StyledText {
            visible: !!root.ia?.motivo && !(root.d.mensaje ?? "").includes(root.ia.motivo)
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: "«" + (root.ia?.motivo ?? "") + "»"
            font.pixelSize: Appearance.font.pixelSize.smaller
            font.italic: true
            color: Appearance.colors.colSubtext
        }

        // Paquetes pendientes
        ColumnLayout {
            visible: root.lista.length > 0
            Layout.fillWidth: true
            spacing: 6
            StyledText {
                Layout.fillWidth: true
                Layout.preferredWidth: 10
                wrapMode: Text.Wrap
                text: root.lista.length + " paquetes por actualizar"
                    + ((root.d.retenidos ?? []).length ? " · " + root.d.retenidos.length + " de la interfaz quedan fijos" : "")
                font.pixelSize: Appearance.font.pixelSize.small
                color: Appearance.colors.colSubtext
            }
            Flow {
                Layout.fillWidth: true
                spacing: 4
                Repeater {
                    model: root.lista.slice(0, 10)
                    delegate: Rectangle {
                        required property var modelData
                        implicitWidth: nombre.implicitWidth + 16
                        implicitHeight: 22
                        radius: 11
                        color: Appearance.colors.colSecondaryContainer
                        StyledText {
                            id: nombre
                            anchors.centerIn: parent
                            text: parent.modelData.n
                            font.pixelSize: Appearance.font.pixelSize.smaller
                            color: Appearance.colors.colOnSecondaryContainer
                        }
                    }
                }
                StyledText {
                    visible: root.lista.length > 10
                    height: 22
                    verticalAlignment: Text.AlignVCenter
                    text: "+" + (root.lista.length - 10)
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: Appearance.colors.colSubtext
                }
            }
        }

        // Noticias de Arch desde la última actualización
        Repeater {
            model: root.noticias.slice(0, 3)
            delegate: RippleButton {
                id: noticia
                required property var modelData
                Layout.fillWidth: true
                implicitHeight: 32
                buttonRadius: Appearance.rounding.small
                colBackground: "transparent"
                onClicked: Qt.openUrlExternally(modelData.url)
                contentItem: RowLayout {
                    spacing: 8
                    MaterialSymbol { text: "newspaper"; iconSize: 16; color: Appearance.colors.colPrimary }
                    StyledText {
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                        text: noticia.modelData.titulo
                        font.pixelSize: Appearance.font.pixelSize.small
                        color: Appearance.colors.colOnLayer1
                    }
                }
            }
        }

        // Botones
        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Boton {
                simbolo: "search"; texto: "Revisar"
                enabled: !ActualizadorState.ocupado
                onClicked: ActualizadorState.lanzar("revisar")
            }
            Boton {
                primario: true
                simbolo: "download"; texto: "Actualizar ahora"
                enabled: !ActualizadorState.ocupado && ActualizadorState.estado === "pendiente"
                onClicked: ActualizadorState.lanzar("ahora")
            }
        }
    }
}
