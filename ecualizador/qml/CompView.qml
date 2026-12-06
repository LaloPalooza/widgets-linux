pragma ComponentBehavior: Bound

import qs.modules.ii.ecualizador
import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts

// Módulo compresor: curva entrada/salida, parámetros y presets.
ColumnLayout {
    id: root
    spacing: 6
    readonly property bool busy: threshold.pressed || ratio.pressed || makeup.pressed
        || attack.pressed || release.pressed || knee.pressed
    readonly property var c: EqState.comp

    StyledText {
        Layout.fillWidth: true
        Layout.fillHeight: true
        visible: !EqState.compAvailable
        wrapMode: Text.Wrap
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        text: "Falta el plugin del compresor.\nInstálalo con:\nsudo pacman -S swh-plugins"
        color: Appearance.colors.colOnLayer1
    }

    // Curva: horizontal = entrada, vertical = salida (-48 a 0 dB)
    Canvas {
        id: graph
        visible: EqState.compAvailable
        Layout.fillWidth: true
        implicitHeight: 56
        property color stroke: Appearance.colors.colPrimary
        property color guide: Appearance.colors.colOutlineVariant
        property var values: root.c
        onValuesChanged: requestPaint()
        onStrokeChanged: requestPaint()
        onWidthChanged: requestPaint()

        function output(x) {
            const c = values, k = c.knee, over = x - c.threshold, slope = 1 / c.ratio - 1
            let y = x
            if (over >= k) y = x + slope * over
            else if (over > -k) y = x + slope * (over + k) * (over + k) / (4 * k)
            return y + c.makeup
        }
        onPaint: {
            const ctx = getContext("2d")
            ctx.reset()
            const px = db => (db + 48) / 48 * width
            const py = db => height - (db + 48) / 48 * height
            ctx.strokeStyle = guide
            ctx.lineWidth = 1
            ctx.beginPath(); ctx.moveTo(0, py(-48)); ctx.lineTo(width, py(0)); ctx.stroke()
            ctx.beginPath(); ctx.moveTo(px(values.threshold), 0); ctx.lineTo(px(values.threshold), height); ctx.stroke()
            ctx.strokeStyle = stroke
            ctx.lineWidth = 2
            ctx.beginPath()
            for (let i = 0; i <= 96; i++) {
                const x = -48 + i / 2
                if (i === 0) ctx.moveTo(px(x), py(output(x)))
                else ctx.lineTo(px(x), py(output(x)))
            }
            ctx.stroke()
        }
    }

    ParamSlider {
        id: threshold; visible: EqState.compAvailable; label: "Umbral"; unit: " dB"
        from: -30; to: 0; value: root.c.threshold; onMoved: v => EqState.setCompParam("threshold", v)
    }
    ParamSlider {
        id: ratio; visible: EqState.compAvailable; label: "Ratio"; unit: ":1"
        from: 1; to: 20; step: 0.5; curve: 2; value: root.c.ratio; onMoved: v => EqState.setCompParam("ratio", v)
    }
    ParamSlider {
        id: attack; visible: EqState.compAvailable; label: "Ataque"; unit: " ms"
        from: 2; to: 400; curve: 3; value: root.c.attack; onMoved: v => EqState.setCompParam("attack", v)
    }
    ParamSlider {
        id: release; visible: EqState.compAvailable; label: "Relajación"; unit: " ms"
        from: 2; to: 800; curve: 2; value: root.c.release; onMoved: v => EqState.setCompParam("release", v)
    }
    ParamSlider {
        id: knee; visible: EqState.compAvailable; label: "Rodilla"; unit: " dB"
        from: 1; to: 10; value: root.c.knee; onMoved: v => EqState.setCompParam("knee", v)
    }
    ParamSlider {
        id: makeup; visible: EqState.compAvailable; label: "Ganancia"; unit: " dB"
        from: 0; to: 24; curve: 1.5; value: root.c.makeup; onMoved: v => EqState.setCompParam("makeup", v)
    }

    RowLayout {
        visible: EqState.compAvailable
        spacing: 6
        uniformCellSizes: true
        Repeater {
            model: EqState.compPresets
            delegate: PresetChip {
                required property var modelData
                label: modelData.name
                toggled: root.c.preset === modelData.name
                onClicked: EqState.useCompPreset(modelData)
            }
        }
    }
}
