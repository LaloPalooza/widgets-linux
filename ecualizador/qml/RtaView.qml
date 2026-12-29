pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ecualizador
import QtQuick

// Modos (RtaState.modo):
//   basico    barras por tercio de octava (20 Hz – 20 kHz) en dBFS, con picos retenidos
//   medio     espectro de 1/12 de octava relleno y suavizado, línea de picos y etiqueta del pico mayor
//   avanzado  línea instantánea + promedio, rejilla de frecuencias y lectura de Hz/dB bajo el cursor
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
    readonly property bool fino: RtaState.modo !== "basico"
    readonly property real plotW: width - axis - 4

    function xOfFreq(f) { return axis + plotW * Math.log(f / 20) / Math.log(1000) }
    function freqOfX(x) { return 20 * Math.pow(1000, Math.max(0, Math.min(1, (x - axis) / plotW))) }
    function fmtHz(f) { return f >= 1000 ? (f / 1000).toFixed(f >= 10000 ? 1 : 2) + " kHz" : Math.round(f) + " Hz" }
    function valueAt(list, f) {           // dB interpolado en la escala logarítmica de 1/12 de octava
        if (!list || list.length === 0) return dbBottom
        const k = Math.max(0, Math.min(list.length - 1, 12 * Math.log2(f / 20)))
        const i = Math.floor(k), j = Math.min(list.length - 1, i + 1)
        return list[i] + (list[j] - list[i]) * (k - i)
    }
    readonly property int picoIndice: {
        const l = RtaState.fine
        let best = -1
        for (let i = 0; i < l.length; i++) if (best < 0 || l[i] > l[best]) best = i
        return best
    }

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
        model: root.fino ? 0 : 31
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

    // Modos medio y avanzado: rejilla de frecuencias y etiquetas en escala logarítmica
    Repeater {
        model: root.fino ? [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000] : []
        delegate: Item {
            required property real modelData
            x: root.xOfFreq(modelData)
            Rectangle {
                visible: RtaState.modo === "avanzado"
                width: 1
                height: root.plotH
                color: Appearance.colors.colOutlineVariant
                opacity: 0.45
            }
            StyledText {
                x: parent.modelData <= 20 ? -2 : parent.modelData >= 20000 ? -width : -width / 2
                y: root.plotH + 1
                text: parent.modelData >= 1000 ? parent.modelData / 1000 + "k" : parent.modelData
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colOnLayer1
            }
        }
    }

    Canvas {
        id: lienzo
        anchors.fill: parent
        visible: root.fino
        renderStrategy: Canvas.Cooperative
        property color relleno: Appearance.colors.colPrimary
        property color pico: Appearance.m3colors.m3tertiary
        property color instante: Appearance.colors.colError
        property color promedio: Appearance.colors.colPrimary
        Connections {
            target: RtaState
            enabled: root.fino && root.visible
            function onFineChanged() { lienzo.requestPaint() }
        }
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        function trazo(ctx, list) {
            const n = list.length, f = RtaState.fineFreqs
            for (let i = 0; i < n; i++) {
                const x = root.xOfFreq(f[i]), y = root.yOf(list[i])
                if (i === 0) ctx.moveTo(x, y)
                else {
                    const xa = root.xOfFreq(f[i - 1]), ya = root.yOf(list[i - 1]), xm = (xa + x) / 2
                    ctx.bezierCurveTo(xm, ya, xm, y, x, y)
                }
            }
        }
        onPaint: {
            const ctx = getContext("2d")
            ctx.reset()
            const fino = RtaState.fine
            if (!root.fino || fino.length < 2) return
            ctx.save()
            ctx.beginPath()
            ctx.rect(root.axis, 0, root.plotW, root.plotH)
            ctx.clip()
            if (RtaState.modo === "medio") {
                ctx.beginPath()
                trazo(ctx, fino)
                ctx.lineTo(root.xOfFreq(RtaState.fineFreqs[fino.length - 1]), root.plotH)
                ctx.lineTo(root.xOfFreq(20), root.plotH)
                ctx.closePath()
                const g = ctx.createLinearGradient(0, 0, 0, root.plotH)
                g.addColorStop(0, Qt.rgba(relleno.r, relleno.g, relleno.b, 0.85))
                g.addColorStop(1, Qt.rgba(relleno.r, relleno.g, relleno.b, 0.15))
                ctx.fillStyle = g
                ctx.fill()
                ctx.beginPath()
                trazo(ctx, fino)
                ctx.lineWidth = 1.5
                ctx.strokeStyle = relleno
                ctx.stroke()
                if (RtaState.peaks.length === fino.length) {
                    ctx.beginPath()
                    trazo(ctx, RtaState.peaks)
                    ctx.lineWidth = 1.5
                    ctx.strokeStyle = pico
                    ctx.stroke()
                }
            } else {
                if (RtaState.avg.length === fino.length) {
                    ctx.beginPath()
                    trazo(ctx, RtaState.avg)
                    ctx.lineWidth = 2
                    ctx.strokeStyle = promedio
                    ctx.stroke()
                }
                ctx.beginPath()
                trazo(ctx, fino)
                ctx.lineWidth = 1.2
                ctx.strokeStyle = instante
                ctx.stroke()
            }
            ctx.restore()
        }
    }

    // Medio: frecuencia y nivel del pico mayor
    StyledText {
        visible: RtaState.modo === "medio" && root.picoIndice >= 0 && RtaState.fine[root.picoIndice] > root.dbBottom + 6
        anchors { right: parent.right; top: parent.top; rightMargin: 6; topMargin: 2 }
        text: visible ? "Pico: " + root.fmtHz(RtaState.fineFreqs[root.picoIndice]) + ", "
            + Math.round(RtaState.fine[root.picoIndice]) + " dB" : ""
        font.pixelSize: Appearance.font.pixelSize.smallest
        color: Appearance.colors.colOnLayer0
    }

    // Avanzado: leyenda y lectura bajo el cursor
    Row {
        visible: RtaState.modo === "avanzado"
        anchors { right: parent.right; top: parent.top; rightMargin: 6; topMargin: 2 }
        spacing: 10
        StyledText { text: "— instantáneo"; color: lienzo.instante; font.pixelSize: Appearance.font.pixelSize.smallest }
        StyledText { text: "— promedio"; color: lienzo.promedio; font.pixelSize: Appearance.font.pixelSize.smallest }
    }
    MouseArea {
        id: cursor
        anchors.fill: parent
        enabled: RtaState.modo === "avanzado"
        hoverEnabled: enabled
        acceptedButtons: Qt.NoButton
    }
    Item {
        visible: RtaState.modo === "avanzado" && cursor.containsMouse && cursor.mouseX > root.axis
        readonly property real f: root.freqOfX(cursor.mouseX)
        Rectangle {
            x: cursor.mouseX
            width: 1
            height: root.plotH
            color: Appearance.colors.colOnLayer0
            opacity: 0.5
        }
        Rectangle {
            x: Math.min(cursor.mouseX + 8, root.width - width - 2)
            y: Math.max(2, Math.min(cursor.mouseY - height - 6, root.plotH - height))
            width: lectura.implicitWidth + 12
            height: lectura.implicitHeight + 6
            radius: 6
            color: Appearance.colors.colLayer2
            StyledText {
                id: lectura
                anchors.centerIn: parent
                text: root.fmtHz(parent.parent.f) + " · " + Math.round(root.valueAt(RtaState.fine, parent.parent.f))
                    + " dB · prom. " + Math.round(root.valueAt(RtaState.avg, parent.parent.f)) + " dB"
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colOnLayer2
            }
        }
    }

    StyledText {
        anchors.centerIn: parent
        visible: root.live && (RtaState.error.length > 0 || (root.fino ? RtaState.fine.length === 0 : RtaState.bands.length === 0))
        text: RtaState.error || "Esperando audio…"
        font.pixelSize: Appearance.font.pixelSize.smaller
        color: RtaState.error ? Appearance.colors.colError : Appearance.colors.colSubtext
    }
}
