pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.sistema
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: root

    property bool hilos: true          // barras por hilo (la barra de sistema no las muestra)

    readonly property var threads: SistemaState.cpu.threads ?? []
    readonly property real ghz: {
        const known = threads.filter(t => t.ghz)
        return known.length ? known.reduce((sum, t) => sum + t.ghz, 0) / known.length : 0
    }
    // Temperatura del paquete (o la más alta de la CPU)
    readonly property var cpuTemp: {
        const cpu = SistemaState.temps.filter(t => t.group === "CPU" && t.c != null)
        return cpu.find(t => t.label.startsWith("Package") || t.label === "Tctl")
            ?? cpu.reduce((a, b) => (!a || b.c > a.c) ? b : a, null)
    }
    function uptime(s) {
        if (s == null) return "—"
        const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60)
        return h >= 24 ? Math.floor(h / 24) + " d " + (h % 24) + " h" : h + " h " + m + " min"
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
        property string center: Math.round(gauge.value * 100) + "%"
        property color tint: Appearance.colors.colPrimary
        implicitWidth: 88
        implicitHeight: 88
        Anillo { anchors.fill: parent; thickness: 7; value: gauge.value; color: gauge.tint }
        Column {
            anchors.centerIn: parent
            StyledText {
                anchors.horizontalCenter: parent.horizontalCenter
                text: gauge.center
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

    // Procesador
    StyledText {
        Layout.fillWidth: true
        elide: Text.ElideRight
        text: [SistemaState.info.model, root.threads.length ? root.threads.length + " hilos" : "",
               SistemaState.info.maxGhz ? "máx " + SistemaState.info.maxGhz.toFixed(1) + " GHz" : ""].filter(s => s).join(" · ")
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Appearance.colors.colSubtext
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 8
        Medidor { value: (SistemaState.cpu.total ?? 0) / 100; title: "CPU"; detail: root.ghz ? root.ghz.toFixed(1) + " GHz" : "" }
        Item { Layout.fillWidth: true }
        Medidor {
            value: SistemaState.memory.total ? SistemaState.memory.used / SistemaState.memory.total : 0
            title: "RAM"
            detail: SistemaState.size(SistemaState.memory.used)
        }
        Item { Layout.fillWidth: true }
        Medidor {
            value: root.cpuTemp ? Math.min(1, root.cpuTemp.c / (root.cpuTemp.max || 100)) : 0
            center: root.cpuTemp ? Math.round(root.cpuTemp.c) + "°" : "—"
            title: "Temp. CPU"
            detail: root.cpuTemp ? "límite " + Math.round(root.cpuTemp.max) + "°" : "sin sensor"
            tint: root.heat(root.cpuTemp?.c ?? 0)
        }
    }

    // Carga general
    GridLayout {
        Layout.fillWidth: true
        columns: 2
        columnSpacing: 10
        rowSpacing: 0
        Repeater {
            model: [
                ["Carga 1 · 5 · 15 min", (SistemaState.load.avg ?? []).map(v => v.toFixed(2)).join(" · ")],
                ["Carga por hilo", root.threads.length ? Math.round(100 * (SistemaState.load.avg?.[0] ?? 0) / root.threads.length) + " %" : "—"],
                ["Procesos · hilos", (SistemaState.procs.processes ?? 0) + " · " + (SistemaState.procs.threads ?? 0)],
                ["Encendido", root.uptime(SistemaState.load.uptime)]
            ]
            delegate: RowLayout {
                required property var modelData
                Layout.fillWidth: true
                spacing: 4
                StyledText {
                    Layout.fillWidth: true
                    text: parent.modelData[0]
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colSubtext
                }
                StyledText {
                    text: parent.modelData[1]
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: Appearance.colors.colOnLayer0
                }
            }
        }
    }

    // Uso y frecuencia de cada hilo
    RowLayout {
        visible: root.hilos
        Layout.fillWidth: true
        spacing: 2
        Repeater {
            model: root.threads.length
            delegate: ColumnLayout {
                id: thread
                required property int index
                readonly property real use: root.threads[index]?.use ?? 0
                readonly property var ghz: root.threads[index]?.ghz
                Layout.fillWidth: true
                Layout.maximumWidth: 10000      // si no, el máximo es el de su contenido y la fila no se reparte
                spacing: 1
                StyledText {
                    Layout.alignment: Qt.AlignHCenter
                    text: Math.round(thread.use)
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colOnLayer0
                }
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    implicitWidth: Math.min(12, 300 / Math.max(1, root.threads.length))
                    implicitHeight: 46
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
                StyledText {
                    Layout.alignment: Qt.AlignHCenter
                    visible: thread.ghz != null
                    text: thread.ghz?.toFixed(1) ?? ""
                    font.pixelSize: Appearance.font.pixelSize.smallest - 1
                    color: Appearance.colors.colSubtext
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
