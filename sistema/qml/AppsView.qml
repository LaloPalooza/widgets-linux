pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.sistema
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets

// Primero las recientes, después las más usadas (tiempo en primer plano) y las que más CPU usan ahora.
ColumnLayout {
    id: root
    spacing: 4

    property bool compacto: false      // barra de sistema: una hilera, 2 recientes + 2 más usadas
    readonly property var cuatro: {
        const recientes = AppsState.recent.slice(0, 2)
        return recientes.concat(AppsState.top.filter(a => !recientes.includes(a)).slice(0, 2))
    }

    function spent(seconds) {
        const m = Math.round((seconds ?? 0) / 60)
        return m < 60 ? m + " min" : Math.floor(m / 60) + " h " + (m % 60) + " min"
    }

    component App: RippleButton {
        id: app
        property string appId
        property string note
        readonly property var entry: DesktopEntries.heuristicLookup(appId)
        implicitHeight: 62
        padding: 2
        buttonRadius: Appearance.rounding.small
        colBackground: Appearance.colors.colSecondaryContainer
        colBackgroundHover: Appearance.colors.colSecondaryContainerHover
        onClicked: app.entry?.execute()

        contentItem: Item {
            Column {
                anchors.centerIn: parent
                width: parent.width
                IconImage {
                    anchors.horizontalCenter: parent.horizontalCenter
                    implicitSize: 26
                    source: Quickshell.iconPath(app.entry?.icon || app.appId, "application-x-executable")
                }
                StyledText {
                    width: parent.width
                    horizontalAlignment: Text.AlignHCenter
                    elide: Text.ElideRight
                    text: app.entry?.name ?? app.appId
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colOnSecondaryContainer
                }
                StyledText {
                    visible: app.note.length > 0
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: app.note
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colSubtext
                }
            }
        }
    }

    StyledText { visible: root.compacto; text: "Recientes y más usadas"; color: Appearance.colors.colSubtext }
    Row {
        visible: root.compacto
        spacing: 6
        Repeater {
            model: root.cuatro.length
            delegate: App {
                required property int index
                width: (root.width - 18) / 4
                appId: root.cuatro[index] ?? ""
                note: index >= Math.min(2, AppsState.recent.length) ? root.spent(AppsState.usage[appId]) : ""
            }
        }
    }
    StyledText { visible: !root.compacto; text: "Recientes"; color: Appearance.colors.colSubtext }
    Row {
        visible: !root.compacto
        spacing: 6
        Repeater {
            model: AppsState.recent.length
            delegate: App {
                required property int index
                width: (root.width - 18) / 4
                appId: AppsState.recent[index] ?? ""
            }
        }
    }
    StyledText { visible: !root.compacto; text: "Más usadas"; color: Appearance.colors.colSubtext }
    Row {
        visible: !root.compacto
        spacing: 5
        Repeater {
            model: AppsState.top.length
            delegate: App {
                required property int index
                width: (root.width - 25) / 6
                appId: AppsState.top[index] ?? ""
                note: root.spent(AppsState.usage[appId])
            }
        }
    }
    StyledText {
        visible: AppsState.top.length === 0 && AppsState.recent.length === 0
        text: "Se irá llenando conforme uses tus apps."
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
    }

    StyledText { text: "Más CPU ahora"; color: Appearance.colors.colSubtext }
    Repeater {
        model: SistemaState.procs.top?.length ?? 0
        delegate: RowLayout {
            id: proc
            required property int index
            readonly property var info: SistemaState.procs.top[index] ?? ({})
            readonly property var entry: DesktopEntries.heuristicLookup(info.name ?? "")
            Layout.fillWidth: true
            spacing: 6
            readonly property string icono: Quickshell.iconPath(proc.entry?.icon || proc.info.name || "", true)
            IconImage {
                visible: proc.icono.length > 0
                implicitSize: 18
                source: proc.icono
            }
            MaterialSymbol {      // sin icono: proceso del sistema
                visible: proc.icono.length === 0
                text: "settings"
                iconSize: 18
                color: Appearance.colors.colSubtext
            }
            StyledText {
                Layout.preferredWidth: 104
                elide: Text.ElideRight
                text: proc.entry?.name ?? proc.info.name ?? ""
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: Appearance.colors.colOnLayer0
            }
            Rectangle {     // parte del total de la CPU
                Layout.fillWidth: true
                implicitHeight: 4
                radius: 2
                color: Appearance.colors.colSecondaryContainer
                Rectangle {
                    height: parent.height
                    radius: 2
                    width: parent.width * Math.min(1, (proc.info.cpu ?? 0) / 100)
                    color: Appearance.colors.colPrimary
                    Behavior on width { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
                }
            }
            StyledText {
                Layout.preferredWidth: 40
                horizontalAlignment: Text.AlignRight
                text: (proc.info.cpu ?? 0).toFixed(1) + "%"
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: Appearance.colors.colOnLayer0
            }
            StyledText {
                Layout.preferredWidth: 58
                horizontalAlignment: Text.AlignRight
                text: (proc.info.threads ?? 0) + " hilos"
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colSubtext
            }
            StyledText {
                Layout.preferredWidth: 52
                horizontalAlignment: Text.AlignRight
                text: (proc.info.ram ?? 0) < 1073741824 ? Math.round((proc.info.ram ?? 0) / 1048576) + " MB" : SistemaState.size(proc.info.ram)
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colSubtext
            }
        }
    }
}
