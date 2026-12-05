pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.sistema
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets

// Primero las recientes, después las más usadas.
ColumnLayout {
    id: root
    spacing: 4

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

    StyledText { text: "Recientes"; color: Appearance.colors.colSubtext }
    Row {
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
    StyledText { text: "Más usadas"; color: Appearance.colors.colSubtext }
    Row {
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
        visible: AppsState.top.length === 0
        text: "Se irá llenando conforme uses tus apps."
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
    }
}
