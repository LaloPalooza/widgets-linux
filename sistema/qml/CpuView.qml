pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.sistema
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: root

    readonly property var threads: SistemaState.cpu.threads ?? []
    readonly property real ghz: {
        const known = threads.filter(t => t.ghz)
        return known.length ? known.reduce((sum, t) => sum + t.ghz, 0) / known.length : 0
    }
    function heat(c) {
        return c >= 85 ? Appearance.colors.colError : c >= 70 ? Appearance.m3colors.m3tertiary : Appearance.colors.colPrimary
    }
    spacing: 8

    function sensorName(t) {
        if (!t.group) return ""
        if (t.group === "CPU") return t.label.startsWith("Package") ? "CPU total" : t.label.replace("Core", "Núcleo")
        if (t.label === "en reposo") return "GPU en reposo"
        return SistemaState.temps.filter(s => s.group === t.group).length > 1 ? t.group + " " + t.label : t.group
    }

    component Medidor: Item {
        id: gauge
        property real value
        property string title
        property string detail
        implicitWidth: 88
        implicitHeight: 88
        Anillo { anchors.fill: parent; thickness: 7; value: gauge.value }
        Column {
            anchors.centerIn: parent
            StyledText {
                anchors.horizontalCenter: parent.horizontalCenter
                text: Math.round(gauge.value * 100) + "%"
                font.pixelSize: 17
                color: Appearance.colors.colOnLayer0
            }
            StyledText {
                anchors.horizontalCenter: parent.horizontalCenter
                text: gauge.title
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colSubtext
            }
            StyledText {
                anchors.horizontalCenter: parent.horizontalCenter
                text: gauge.detail
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colSubtext
            }
        }
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 8
        Medidor { value: (SistemaState.cpu.total ?? 0) / 100; title: "CPU"; detail: root.ghz ? root.ghz.toFixed(1) + " GHz" : "" }
        Medidor {
            value: SistemaState.memory.total ? SistemaState.memory.used / SistemaState.memory.total : 0
            title: "RAM"
            detail: SistemaState.size(SistemaState.memory.used)
        }
        // Un hilo por barra
        RowLayout {
            Layout.fillWidth: true
            spacing: 2
            Repeater {
                model: root.threads.length
                delegate: ColumnLayout {
                    id: thread
                    required property int index
                    readonly property real use: root.threads[index]?.use ?? 0
                    Layout.fillWidth: true
                    spacing: 2
                    StyledText {
                        Layout.alignment: Qt.AlignHCenter
                        text: Math.round(thread.use)
                        font.pixelSize: Appearance.font.pixelSize.smallest
                        color: Appearance.colors.colSubtext
                    }
                    Rectangle {
                        Layout.alignment: Qt.AlignHCenter
                        implicitWidth: Math.min(11, 190 / Math.max(1, root.threads.length))
                        implicitHeight: 54
                        radius: width / 2
                        color: Appearance.colors.colSecondaryContainer
                        Rectangle {
                            anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
                            height: Math.max(width, parent.height * thread.use / 100)
                            radius: width / 2
                            color: Appearance.colors.colPrimary
                            Behavior on height { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
                        }
                    }
                    StyledText {
                        Layout.alignment: Qt.AlignHCenter
                        text: thread.index
                        font.pixelSize: Appearance.font.pixelSize.smallest
                        color: Appearance.colors.colSubtext
                    }
                }
            }
        }
    }

    GridLayout {
        Layout.fillWidth: true
        columns: 3
        columnSpacing: 10
        rowSpacing: 4
        uniformCellWidths: true
        Repeater {
            model: SistemaState.temps.length
            delegate: ColumnLayout {
                id: sensor
                required property int index
                readonly property var info: SistemaState.temps[index] ?? ({})
                Layout.fillWidth: true
                spacing: 2
                RowLayout {
                    spacing: 4
                    StyledText {
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                        text: root.sensorName(sensor.info)
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: Appearance.colors.colOnLayer0
                    }
                    StyledText {
                        text: sensor.info.c != null ? Math.round(sensor.info.c) + "°" : "—"
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: root.heat(sensor.info.c ?? 0)
                    }
                }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 3
                    radius: 2
                    color: Appearance.colors.colSecondaryContainer
                    Rectangle {
                        height: parent.height
                        radius: 2
                        width: parent.width * Math.min(1, (sensor.info.c ?? 0) / (sensor.info.max || 100))
                        color: root.heat(sensor.info.c ?? 0)
                        Behavior on width { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
                    }
                }
            }
        }
    }
}
