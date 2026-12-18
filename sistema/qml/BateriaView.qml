pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.sistema
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Layouts

// Círculo que se llena como líquido; al cargar, rayos orbitando.
RowLayout {
    id: root

    property bool live: true
    readonly property var battery: SistemaState.batteries[0] ?? null
    readonly property int percent: battery?.percent ?? 0
    readonly property bool charging: battery?.status === "Charging"
    readonly property color accent: !charging && percent <= 20 ? Appearance.colors.colError : Appearance.colors.colPrimary
    readonly property var states: ({ "Charging": "Cargando", "Discharging": "En uso", "Full": "Completa",
                                     "Not charging": "Sin cargar" })
    spacing: 10

    function duration(hours) {
        const m = Math.round(hours * 60)
        return Math.floor(m / 60) + " h " + String(m % 60).padStart(2, "0") + " min"
    }

    StyledText {
        visible: !root.battery
        Layout.alignment: Qt.AlignHCenter
        text: "Sin batería detectada"
        color: Appearance.colors.colSubtext
    }

    Item {
        visible: !!root.battery
        implicitWidth: 156
        implicitHeight: 156

        // Rayos alrededor
        Item {
            id: orbit
            anchors.fill: parent
            opacity: root.charging ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: 400 } }
            NumberAnimation on rotation { from: 0; to: 360; duration: 18000; loops: Animation.Infinite; running: root.live && root.charging }

            Repeater {
                model: 8
                delegate: Item {
                    id: ray
                    required property int index
                    anchors.fill: parent
                    rotation: index * 45
                    MaterialSymbol {
                        id: bolt
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: 1
                        text: "bolt"
                        fill: 1
                        iconSize: ray.index % 2 ? 11 : 15
                        color: Appearance.colors.colPrimary
                        SequentialAnimation {
                            running: root.live && root.charging
                            loops: Animation.Infinite
                            PauseAnimation { duration: ray.index * 160 }
                            ParallelAnimation {
                                NumberAnimation { target: bolt; property: "opacity"; from: 0.2; to: 1; duration: 450; easing.type: Easing.OutSine }
                                NumberAnimation { target: bolt; property: "scale"; from: 0.7; to: 1.15; duration: 450; easing.type: Easing.OutBack }
                            }
                            ParallelAnimation {
                                NumberAnimation { target: bolt; property: "opacity"; to: 0.2; duration: 700; easing.type: Easing.InSine }
                                NumberAnimation { target: bolt; property: "scale"; to: 0.7; duration: 700 }
                            }
                            PauseAnimation { duration: (7 - ray.index) * 160 }
                        }
                    }
                }
            }
        }

        Anillo {
            anchors.centerIn: parent
            width: 124; height: 124
            thickness: 7
            value: root.percent / 100
            color: root.accent
        }

        // Líquido dentro del círculo
        Canvas {
            id: wave
            anchors.centerIn: parent
            width: 106; height: 106
            property real phase: 0
            property real level: root.percent / 100
            property color ink: root.accent
            Behavior on level { NumberAnimation { duration: 900; easing.type: Easing.InOutCubic } }
            onLevelChanged: requestPaint()
            onInkChanged: requestPaint()

            Timer {
                interval: Modo.optimizado ? 50 : 33
                repeat: true
                running: root.live && root.visible
                onTriggered: { wave.phase += (root.charging ? 0.11 : 0.04) * interval / 33; wave.requestPaint() }
            }
            onPaint: {
                const ctx = getContext("2d")
                ctx.reset()
                ctx.beginPath()
                ctx.arc(width / 2, height / 2, width / 2, 0, Math.PI * 2)
                ctx.clip()
                const base = height * (1 - level)
                const amplitude = (root.charging ? 5 : 3) * Math.sin(Math.PI * Math.max(0.03, Math.min(0.97, level)))
                for (const [alpha, shift] of [[0.22, 2.2], [0.42, 0]]) {
                    ctx.beginPath()
                    ctx.moveTo(0, height)
                    for (let x = 0; x <= width; x += 4)
                        ctx.lineTo(x, base + amplitude * Math.sin(x / 17 + phase + shift))
                    ctx.lineTo(width, height)
                    ctx.closePath()
                    ctx.fillStyle = Qt.rgba(ink.r, ink.g, ink.b, alpha)
                    ctx.fill()
                }
            }
        }

        Column {
            anchors.centerIn: parent
            StyledText {
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.percent + "%"
                font.pixelSize: 27
                color: Appearance.colors.colOnLayer0
            }
            StyledText {
                anchors.horizontalCenter: parent.horizontalCenter
                text: root.states[root.battery?.status] ?? "—"
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colSubtext
            }
        }
    }

    GridLayout {
        visible: !!root.battery
        Layout.fillWidth: true
        columns: 2
        columnSpacing: 8
        rowSpacing: 8
        uniformCellWidths: true

        Repeater {
            model: 4
            delegate: Rectangle {
                id: card
                required property int index
                readonly property var b: root.battery ?? ({})
                Layout.fillWidth: true
                implicitHeight: 52
                radius: Appearance.rounding.normal
                color: Appearance.colors.colSecondaryContainer

                Column {
                    anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
                    StyledText {
                        text: ["Salud", "Ciclos", root.charging ? "Para llenarse" : "Restante", "Potencia"][card.index]
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: Appearance.colors.colSubtext
                    }
                    StyledText {
                        font.pixelSize: Appearance.font.pixelSize.small
                        text: card.index === 0 ? (card.b.health != null ? card.b.health + "% · " + card.b.full + " " + card.b.unit : "—")
                            : card.index === 1 ? (card.b.cycles > 0 ? card.b.cycles : "—")
                            : card.index === 2 ? (card.b.hours != null ? root.duration(card.b.hours) : "—")
                            : (card.b.watts != null ? card.b.watts + " W" : "—")
                        color: Appearance.colors.colOnSecondaryContainer
                    }
                }
            }
        }
    }
}
