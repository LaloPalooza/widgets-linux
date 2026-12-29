pragma ComponentBehavior: Bound

import qs.modules.ii.ajustes
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

// Herramientas de seguridad de Kali instaladas directo en el sistema (seguridad.py): por categoría, todas o una por una.
ColumnLayout {
    id: root
    property var d: ({ categorias: [] })
    property var elegidas: ({})                 // nombre -> true
    property string abierta: ""
    readonly property int cuantas: Object.keys(elegidas).length
    spacing: 6

    function correr(que, lista) { Quickshell.execDetached(["python3", NovedadesState.base + "/seguridad.py", que, ...(lista ? [lista] : [])]) }
    function marcar(hs, si) {
        const e = Object.assign({}, elegidas)
        for (const h of hs) { if (si && !h.hay) e[h.n] = true; else delete e[h.n] }
        elegidas = e
    }

    Process {
        id: lee
        command: ["python3", NovedadesState.base + "/seguridad.py", "estado"]
        running: true
        stdout: StdioCollector { onStreamFinished: { try { if (text !== root.crudo) { root.crudo = text; root.d = JSON.parse(text) } } catch (e) {} } }
    }
    property string crudo: ""
    Timer { interval: 15000; running: root.visible; repeat: true; onTriggered: lee.running = true }

    component Boton: RippleButton {
        id: b
        property string simbolo
        property string texto
        Layout.fillWidth: true
        implicitHeight: 34
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colSecondaryContainer
        contentItem: RowLayout {
            spacing: 6
            Item { Layout.fillWidth: true }
            MaterialSymbol { text: b.simbolo; iconSize: 17; color: b.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer }
            StyledText { text: b.texto; font.pixelSize: Appearance.font.pixelSize.smaller; color: b.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer }
            Item { Layout.fillWidth: true }
        }
    }
    component Nota: StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
    }

    Nota { text: "Las herramientas que trae Kali, instaladas directo en tu sistema. Toca una categoría para elegir una por una." }

    Repeater {
        model: root.d.categorias
        ColumnLayout {
            id: cat
            required property var modelData
            readonly property var hs: modelData.h
            readonly property int hay: hs.filter(h => h.hay).length
            readonly property int marcadas: hs.filter(h => root.elegidas[h.n]).length
            readonly property bool todas: hay + marcadas === hs.length
            readonly property bool ver: root.abierta === modelData.id
            Layout.fillWidth: true
            spacing: 6

            RowLayout {
                Layout.fillWidth: true
                spacing: 6
                RippleButton {
                    Layout.fillWidth: true
                    implicitHeight: 34
                    buttonRadius: Appearance.rounding.small
                    colBackground: "transparent"
                    onClicked: root.abierta = cat.ver ? "" : cat.modelData.id
                    contentItem: RowLayout {
                        spacing: 8
                        MaterialSymbol { text: cat.modelData.simbolo; iconSize: 18; color: Appearance.colors.colPrimary }
                        StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: cat.modelData.nombre; font.pixelSize: Appearance.font.pixelSize.small; color: Appearance.colors.colOnLayer0 }
                        StyledText { text: cat.hay + "/" + cat.hs.length; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.colors.colSubtext }
                    }
                }
                RippleButton {
                    implicitWidth: 34
                    implicitHeight: 34
                    enabled: cat.hay < cat.hs.length
                    buttonRadius: Appearance.rounding.full
                    colBackground: "transparent"
                    onClicked: root.marcar(cat.hs, !cat.todas)
                    contentItem: MaterialSymbol {
                        horizontalAlignment: Text.AlignHCenter
                        text: cat.todas ? "check_box" : cat.marcadas ? "indeterminate_check_box" : "check_box_outline_blank"
                        iconSize: 20
                        color: cat.marcadas || cat.todas ? Appearance.colors.colPrimary : Appearance.colors.colSubtext
                    }
                }
            }
            Loader {
                Layout.fillWidth: true
                active: cat.ver
                visible: active
                sourceComponent: Flow {
                    spacing: 5
                    Repeater {
                        model: cat.hs
                        RippleButton {
                            id: ficha
                            required property var modelData
                            implicitHeight: 26
                            implicitWidth: nombre.implicitWidth + 20
                            enabled: !modelData.hay
                            buttonRadius: Appearance.rounding.full
                            colBackground: Appearance.colors.colSecondaryContainer
                            toggled: root.elegidas[modelData.n] === true
                            onClicked: root.marcar([modelData], !toggled)
                            contentItem: StyledText {
                                id: nombre
                                horizontalAlignment: Text.AlignHCenter
                                verticalAlignment: Text.AlignVCenter
                                text: (ficha.modelData.hay ? "✓ " : "") + ficha.modelData.n
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: ficha.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                            }
                        }
                    }
                }
            }
        }
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 6
        Boton {
            simbolo: "select_all"
            texto: root.cuantas ? "Ninguna" : "Elegir todas"
            onClicked: root.cuantas ? root.elegidas = ({}) : root.d.categorias.forEach(c => root.marcar(c.h, true))
        }
        Boton {
            toggled: root.cuantas > 0
            enabled: root.cuantas > 0
            simbolo: "download"
            texto: root.cuantas ? "Instalar " + root.cuantas : "Instalar"
            onClicked: { root.correr("instalar", Object.keys(root.elegidas).join(",")); root.elegidas = ({}) }
        }
    }
    Boton { visible: root.d.propias > 0; simbolo: "delete"; texto: "Quitar las " + root.d.propias + " que instalé aquí"; onClicked: root.correr("quitar") }
    Boton { visible: root.d.kali_viejo === true; simbolo: "delete"; texto: "Quitar el Kali aparte"; onClicked: root.correr("quitar-kali") }
    Nota { text: "Úsalas solo en equipos y redes tuyos o con permiso." }
}
