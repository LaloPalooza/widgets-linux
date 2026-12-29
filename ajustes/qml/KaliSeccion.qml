pragma ComponentBehavior: Bound

import qs.modules.ii.ajustes
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

// Kali Linux aparte del sistema (kali.py): contenedor en Linux, WSL en Windows.
ColumnLayout {
    id: root
    property var d: ({})
    readonly property bool listo: d.instalado === true
    readonly property var nombres: ({ todo: "todas las herramientas", grande: "la selección grande", base: "las de fábrica" })
    spacing: 8

    function correr(que) { Quickshell.execDetached(["python3", NovedadesState.base + "/kali.py", que]) }

    Process {
        id: lee
        command: ["python3", NovedadesState.base + "/kali.py", "estado"]
        running: true
        stdout: StdioCollector { onStreamFinished: { try { root.d = JSON.parse(text) } catch (e) {} } }
    }
    Timer { interval: 8000; running: root.visible; repeat: true; onTriggered: lee.running = true }

    component Boton: RippleButton {
        id: b
        property string simbolo
        property string texto
        Layout.fillWidth: true
        Layout.preferredWidth: 1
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

    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        color: Appearance.colors.colOnLayer0
        text: root.listo ? "Instalado: " + (root.nombres[root.d.tamano] ?? "Kali") : root.d.a_medias ? "La instalación quedó a medias."
              : "Las herramientas de seguridad de Kali, aparte de tu sistema." + (root.d.libre !== undefined ? "\nEspacio libre: " + root.d.libre + " GB. Todas ocupan unos 35 GB." : "")
    }
    RowLayout {
        Layout.fillWidth: true
        spacing: 6
        Boton { visible: root.listo; toggled: true; simbolo: "terminal"; texto: "Abrir Kali"; onClicked: root.correr("abrir") }
        Boton { toggled: !root.listo; simbolo: "download"; texto: root.listo ? "Cambiar o actualizar" : root.d.a_medias ? "Continuar" : "Instalar"; onClicked: root.correr("instalar") }
    }
    Boton { visible: root.listo || root.d.a_medias === true; simbolo: "delete"; texto: "Quitar Kali"; onClicked: root.correr("quitar") }
    StyledText {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
        text: "Úsalas solo en equipos y redes tuyos o con permiso."
    }
}
