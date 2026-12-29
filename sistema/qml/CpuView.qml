pragma ComponentBehavior: Bound

import qs.services
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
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
    property bool porHilo: false
    spacing: 12

    function sensorName(t) {
        if (!t.group) return ""
        if (t.group === "CPU") return t.label.startsWith("Package") ? "CPU total" : t.label.replace("Core", "Núcleo")
        if (t.label === "en reposo") return "GPU en reposo"
        return SistemaState.temps.filter(s => s.group === t.group).length > 1 ? t.group + " " + t.label : t.group
    }

    // Procesador
    StyledText {
        Layout.fillWidth: true
        elide: Text.ElideRight
        text: [SistemaState.info.model, root.threads.length ? root.threads.length + " hilos" : ""].filter(s => s).join(" · ")
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: Cristal.suave
    }

    GridLayout {
        Layout.fillWidth: true
        columns: 2
        columnSpacing: 10
        rowSpacing: 10
        uniformCellWidths: true
        Ficha {
            Layout.fillWidth: true
            nombre: "Procesador"; simbolo: "memory"
            valor: Math.round(SistemaState.cpu.total ?? 0); unidad: "%"
            estado: valor >= 90 ? "Al tope" : valor >= 60 ? "Trabajando" : "Tranquilo"
            aviso: valor >= 90
            Linea { anchors { fill: parent; leftMargin: -14; rightMargin: -12; bottomMargin: -10 } datos: ResourceUsage.cpuUsageHistory }
        }
        Ficha {
            Layout.fillWidth: true
            readonly property real f: SistemaState.memory.total ? SistemaState.memory.used / SistemaState.memory.total : 0
            nombre: "Memoria"; simbolo: "memory_alt"
            valor: SistemaState.size(SistemaState.memory.used).split(" ")[0]; unidad: "GB"
            estado: Math.round(f * 100) + "%"
            aviso: f > 0.92
            Linea { anchors { fill: parent; rightMargin: -12 } puntos: true; datos: ResourceUsage.memoryUsageHistory }
        }
        Ficha {
            Layout.fillWidth: true
            nombre: "Temperatura"; simbolo: "thermostat"
            MedioAnillo {
                anchors.fill: parent
                valor: root.cpuTemp ? Math.min(1, root.cpuTemp.c / (root.cpuTemp.max || 100)) : 0
                texto: root.cpuTemp ? Math.round(root.cpuTemp.c) + "°" : "—"
                pie: root.cpuTemp ? "límite " + Math.round(root.cpuTemp.max) + "°" : "sin sensor"
                tinta: root.heat(root.cpuTemp?.c ?? 0)
            }
        }
        Ficha {
            Layout.fillWidth: true
            nombre: "Hilos"; simbolo: "speed"
            valor: root.ghz ? root.ghz.toFixed(1) : root.threads.length; unidad: root.ghz ? "GHz" : "hilos"
            estado: SistemaState.info.maxGhz ? "máx. " + SistemaState.info.maxGhz.toFixed(1) : ""
            Palitos { anchors.fill: parent; datos: root.threads.map(t => t.use / 100) }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: root.porHilo = !root.porHilo }   // detalle de cada hilo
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
                    color: Cristal.suave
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
        visible: root.hilos && root.porHilo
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
                    color: Cristal.tono(Cristal.texto, 0.08)
                    Rectangle {
                        anchors { bottom: parent.bottom; left: parent.left; right: parent.right }
                        height: Math.max(width, parent.height * thread.use / 100)
                        radius: width / 2
                        color: thread.use >= Math.max(...root.threads.map(t => t.use)) ? Appearance.colors.colPrimary : Cristal.tono(Cristal.texto, 0.6)
                        Behavior on height { NumberAnimation { duration: 600; easing.type: Easing.OutCubic } }
                    }
                }
                StyledText {
                    Layout.alignment: Qt.AlignHCenter
                    text: thread.index
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Cristal.suave
                }
                StyledText {
                    Layout.alignment: Qt.AlignHCenter
                    visible: thread.ghz != null
                    text: thread.ghz?.toFixed(1) ?? ""
                    font.pixelSize: Appearance.font.pixelSize.smallest - 1
                    color: Cristal.suave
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
                    color: Cristal.tono(Cristal.texto, 0.08)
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
