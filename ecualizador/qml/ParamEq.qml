pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.ecualizador
import QtQuick
import QtQuick.Layouts

// Ecualizador paramétrico: 10 filtros con tipo, frecuencia, Q y ganancia.
// Arrastrar un punto: frecuencia (horizontal) y ganancia (vertical); rueda sobre un punto: Q;
// doble clic: activar o desactivar el filtro. Abajo, los controles del filtro elegido.
ColumnLayout {
    id: root
    property int sel: 4
    property int busy: 0
    readonly property var banda: EqState.param[sel] ?? EqState.param[0]
    readonly property bool conGanancia: EqState.conGanancia.indexOf(banda.tipo) >= 0
    spacing: 6

    function xOf(f, w) { return w * Math.log(f / 20) / Math.log(1000) }
    function fOf(x, w) { return 20 * Math.pow(1000, Math.max(0, Math.min(1, x / w))) }
    function fmtHz(f) { return f >= 1000 ? parseFloat((f / 1000).toFixed(f >= 10000 ? 1 : 2)) + "k" : Math.round(f) + "" }

    Item {
        id: grafica
        Layout.fillWidth: true
        implicitHeight: 140
        readonly property real dbMax: 18
        function yOf(db) { return height / 2 - Math.max(-dbMax, Math.min(dbMax, db)) / dbMax * (height / 2 - 8) }
        function dbOf(y) { return (height / 2 - y) / (height / 2 - 8) * dbMax }
        opacity: EqState.active ? 1 : 0.45

        Rectangle {
            anchors.fill: parent
            radius: Appearance.rounding.small
            color: Appearance.colors.colLayer1
            opacity: 0.5
        }
        Repeater {         // rejilla de dB
            model: [12, 6, 0, -6, -12]
            delegate: Rectangle {
                required property int modelData
                y: grafica.yOf(modelData)
                width: grafica.width
                height: 1
                color: Appearance.colors.colOutlineVariant
                opacity: modelData === 0 ? 0.9 : 0.4
                StyledText {
                    x: 3; y: -height - 1
                    text: (parent.modelData > 0 ? "+" : "") + parent.modelData
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colSubtext
                }
            }
        }
        Repeater {         // rejilla de frecuencias
            model: [50, 100, 200, 500, 1000, 2000, 5000, 10000]
            delegate: Rectangle {
                required property int modelData
                x: root.xOf(modelData, grafica.width)
                width: 1
                height: grafica.height
                color: Appearance.colors.colOutlineVariant
                opacity: 0.35
                StyledText {
                    x: 2; y: grafica.height - height - 1
                    text: root.fmtHz(parent.modelData)
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colSubtext
                }
            }
        }

        Canvas {
            id: curva
            anchors.fill: parent
            property color linea: Appearance.colors.colPrimary
            property color sombra: Appearance.colors.colPrimary
            property color elegida: Appearance.m3colors.m3tertiary
            Connections {
                target: EqState
                function onParamChanged() { curva.requestPaint() }
                function onActiveChanged() { curva.requestPaint() }
            }
            onWidthChanged: requestPaint()
            onPaint: {
                const ctx = getContext("2d")
                ctx.reset()
                const n = Math.max(2, Math.round(width / 2)), bandas = EqState.param
                const total = [], propia = []
                for (let i = 0; i <= n; i++) {
                    const f = root.fOf(i / n * width, width)
                    let s = 0
                    for (let k = 0; k < bandas.length; k++) s += EqState.bandDb(bandas[k], f)
                    total.push(s)
                    propia.push(EqState.bandDb(bandas[root.sel], f))
                }
                // filtro elegido, tenue
                ctx.beginPath()
                for (let i = 0; i <= n; i++) ctx.lineTo(i / n * width, grafica.yOf(propia[i]))
                ctx.lineTo(width, grafica.yOf(0)); ctx.lineTo(0, grafica.yOf(0)); ctx.closePath()
                ctx.fillStyle = Qt.rgba(elegida.r, elegida.g, elegida.b, 0.22)
                ctx.fill()
                // respuesta total, rellena hacia 0 dB
                ctx.beginPath()
                for (let i = 0; i <= n; i++) ctx.lineTo(i / n * width, grafica.yOf(total[i]))
                ctx.lineTo(width, grafica.yOf(0)); ctx.lineTo(0, grafica.yOf(0)); ctx.closePath()
                ctx.fillStyle = Qt.rgba(sombra.r, sombra.g, sombra.b, 0.18)
                ctx.fill()
                ctx.beginPath()
                for (let i = 0; i <= n; i++) ctx.lineTo(i / n * width, grafica.yOf(total[i]))
                ctx.lineWidth = 2
                ctx.strokeStyle = linea
                ctx.stroke()
            }
        }
        Connections { target: root; function onSelChanged() { curva.requestPaint() } }

        Repeater {
            model: 10
            delegate: Rectangle {
                id: punto
                required property int index
                readonly property var b: EqState.param[index]
                readonly property bool gana: EqState.conGanancia.indexOf(b.tipo) >= 0
                readonly property bool elegido: root.sel === index
                width: elegido ? 20 : 16
                height: width
                radius: width / 2
                x: root.xOf(b.freq, grafica.width) - width / 2
                y: grafica.yOf(gana ? b.gain : 0) - height / 2
                z: elegido ? 2 : 1
                color: !b.on ? Appearance.colors.colLayer2 : elegido ? Appearance.m3colors.m3tertiary : Appearance.colors.colPrimary
                border.width: b.on ? 0 : 1
                border.color: Appearance.colors.colOutline
                StyledText {
                    anchors.centerIn: parent
                    text: punto.index + 1
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: !punto.b.on ? Appearance.colors.colOnLayer2
                        : punto.elegido ? Appearance.m3colors.m3onTertiary : Appearance.m3colors.m3onPrimary
                }
                MouseArea {
                    anchors.fill: parent
                    anchors.margins: -6
                    preventStealing: true
                    cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
                    property point inicio
                    onPressedChanged: root.busy += pressed ? 1 : -1
                    onPressed: event => { root.sel = punto.index; inicio = Qt.point(event.x, event.y) }
                    onPositionChanged: event => {
                        if (!pressed) return
                        const p = mapToItem(grafica, event.x, event.y)
                        const cambios = { freq: root.fOf(p.x, grafica.width), on: true }
                        if (punto.gana) cambios.gain = grafica.dbOf(p.y)
                        EqState.setBand(punto.index, cambios)
                    }
                    onDoubleClicked: EqState.setBand(punto.index, { on: !punto.b.on })
                    onWheel: event => {
                        root.sel = punto.index
                        EqState.setBand(punto.index, { q: punto.b.q * (event.angleDelta.y > 0 ? 1.12 : 1 / 1.12) })
                    }
                }
            }
        }
    }

    // Controles del filtro elegido
    RowLayout {
        spacing: 6
        Repeater {
            model: 10
            delegate: RippleButton {
                required property int index
                implicitWidth: 22
                implicitHeight: 22
                buttonRadius: Appearance.rounding.full
                toggled: root.sel === index
                colBackground: Appearance.colors.colSecondaryContainer
                colBackgroundHover: Appearance.colors.colSecondaryContainerHover
                onClicked: root.sel = index
                contentItem: StyledText {
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    text: parent.index + 1
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: parent.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                    opacity: EqState.param[parent.index].on ? 1 : 0.5
                }
            }
        }
        Item { Layout.fillWidth: true }
        StyledSwitch {
            scale: 0.8
            checked: root.banda.on
            onClicked: {
                EqState.setBand(root.sel, { on: checked })
                checked = Qt.binding(() => root.banda.on)
            }
        }
    }
    RowLayout {
        spacing: 6
        RippleButton {      // tipo de filtro: clic para el siguiente
            implicitWidth: 112
            implicitHeight: 26
            buttonRadius: Appearance.rounding.full
            colBackground: Appearance.colors.colSecondaryContainer
            colBackgroundHover: Appearance.colors.colSecondaryContainerHover
            onClicked: EqState.setBand(root.sel, {
                tipo: EqState.tipos[(EqState.tipos.indexOf(root.banda.tipo) + 1) % EqState.tipos.length] })
            contentItem: StyledText {
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: EqState.nombresTipo[root.banda.tipo] ?? root.banda.tipo
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: Appearance.colors.colOnSecondaryContainer
            }
            StyledToolTip { text: "Tipo de filtro (clic para cambiar)" }
        }
        StyledText {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignRight
            text: root.fmtHz(root.banda.freq) + " Hz · Q " + root.banda.q.toFixed(2)
                + (root.conGanancia ? " · " + (root.banda.gain > 0 ? "+" : "") + root.banda.gain + " dB" : "")
            font.pixelSize: Appearance.font.pixelSize.smaller
            color: Appearance.colors.colOnLayer1
        }
        RippleButton {
            implicitWidth: 26
            implicitHeight: 26
            buttonRadius: Appearance.rounding.full
            colBackground: Appearance.colors.colSecondaryContainer
            colBackgroundHover: Appearance.colors.colSecondaryContainerHover
            onClicked: EqState.resetParam()
            contentItem: MaterialSymbol {
                text: "restart_alt"
                iconSize: 16
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                color: Appearance.colors.colOnSecondaryContainer
            }
            StyledToolTip { text: "Todas las ganancias a 0 dB" }
        }
    }
    ParamSlider {
        Layout.fillWidth: true
        label: "Ancho (Q)"
        from: 0.1; to: 10; step: 0.01; curve: 2.5
        value: root.banda.q
        onMoved: v => EqState.setBand(root.sel, { q: v })
        onPressedChanged: root.busy += pressed ? 1 : -1
    }
    ParamSlider {
        Layout.fillWidth: true
        visible: root.conGanancia
        label: "Ganancia"
        unit: " dB"
        from: -18; to: 18; step: 0.5
        value: root.banda.gain
        onMoved: v => EqState.setBand(root.sel, { gain: v })
        onPressedChanged: root.busy += pressed ? 1 : -1
    }
}
