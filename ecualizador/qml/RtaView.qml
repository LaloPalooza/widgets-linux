pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ecualizador
import QtQuick

// Barras por tercio de octava (20 Hz – 20 kHz) en dBFS, con picos retenidos.
Item {
    id: root

    property bool live: false
    property bool counted: false
    readonly property real dbTop: 0
    readonly property real dbBottom: -78
    readonly property real axis: 26          // ancho de la escala de dB
    readonly property real foot: 14          // alto de las etiquetas de frecuencia
    readonly property real plotH: height - foot
    readonly property real slot: (width - axis) / 31

    function yOf(db) { return plotH * (dbTop - Math.max(dbBottom, Math.min(dbTop, db))) / (dbTop - dbBottom) }

    function count(value) {
        if (value === counted) return
        counted = value
        RtaState.viewers += value ? 1 : -1
    }
    onLiveChanged: count(live)
    Component.onCompleted: count(live)
    Component.onDestruction: count(false)

    // Escala cada 12 dB
    Repeater {
        model: 7
        delegate: Item {
            required property int index
            y: root.yOf(-12 * index)
            width: root.width
            Rectangle {
                x: root.axis
                width: root.width - root.axis
                height: 1
                color: Appearance.colors.colOutlineVariant
                opacity: 0.6
            }
            StyledText {
                y: -height / 2
                width: root.axis - 4
                horizontalAlignment: Text.AlignRight
                text: -12 * parent.index
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colOnLayer1
            }
        }
    }

    Repeater {
        model: 31
        delegate: Item {
            id: band
            required property int index
            readonly property real level: RtaState.bands[index] ?? root.dbBottom
            readonly property real peak: RtaState.peaks[index] ?? root.dbBottom
            x: root.axis + index * root.slot
            width: root.slot
            height: root.height

            Rectangle {
                x: 1
                width: parent.width - 2
                y: root.yOf(band.level)
                height: Math.max(0, root.plotH - y)
                radius: Math.min(3, width / 2)
                color: Appearance.colors.colPrimary
                opacity: 0.85
                Behavior on y { NumberAnimation { duration: 40 } }
            }
            Rectangle {      // pico retenido
                x: 1
                width: parent.width - 2
                y: root.yOf(band.peak) - 1
                height: 2
                visible: band.peak > root.dbBottom
                color: Appearance.m3colors.m3tertiary
            }
            StyledText {
                anchors.horizontalCenter: parent.horizontalCenter
                y: root.plotH + 1
                text: RtaState.labels[band.index]
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colOnLayer1
            }
        }
    }

    StyledText {
        anchors.centerIn: parent
        visible: root.live && (RtaState.error.length > 0 || RtaState.bands.length === 0)
        text: RtaState.error || "Esperando audio…"
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: RtaState.error ? Appearance.colors.colError : Appearance.colors.colSubtext
    }
}
