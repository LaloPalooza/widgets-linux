pragma ComponentBehavior: Bound

import qs.modules.ii.ecualizador
import qs.modules.ii.lalo
import qs.services
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.common.functions
import Qt5Compat.GraphicalEffects
import QtQuick
import QtQuick.Layouts
import Quickshell.Services.Mpris

// Contenido: reproductor + ecualizador. Solo usa colores del tema (matugen).
Rectangle {
    id: root

    readonly property MprisPlayer player: MprisController.activePlayer
    property bool shown: true          // al pasar a true, las bandas suben en cascada
    readonly property bool busy: bands.busy > 0 || seek.pressed || compView.busy || paramEq.busy > 0
    property int tab: 0                // 0: ecualizador, 1: compresor

    implicitWidth: 400
    implicitHeight: column.implicitHeight + 32
    radius: Appearance.rounding.large
    // Vidrio: color del tema, translúcido. El desenfoque lo pone Hyprland.
    property bool framed: true   // false: el fondo lo dibuja la forma líquida
    color: framed ? Cristal.fondo : "transparent"
    border.width: framed ? 1 : 0
    border.color: Cristal.borde

    function clock(seconds) {
        const s = Math.max(0, Math.floor(seconds || 0))
        return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0")
    }

    Timer {
        running: root.visible && (root.player?.isPlaying ?? false)
        interval: 500
        repeat: true
        onTriggered: root.player.positionChanged()
    }

    component HeaderButton: RippleButton {
        id: hb
        property string simbolo
        implicitWidth: 28
        implicitHeight: 28
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colSecondaryContainer
        colBackgroundHover: Appearance.colors.colSecondaryContainerHover
        contentItem: MaterialSymbol {
            text: hb.simbolo
            iconSize: 17
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: hb.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
        }
    }

    component MediaButton: RippleButton {
        id: mb
        property string simbolo
        property bool primary: false
        implicitWidth: primary ? 46 : 34
        implicitHeight: implicitWidth
        buttonRadius: Appearance.rounding.full
        colBackground: primary ? Appearance.colors.colPrimary : ColorUtils.transparentize(Appearance.colors.colLayer1Hover, 1)
        colBackgroundHover: primary ? Appearance.colors.colPrimaryHover : Appearance.colors.colLayer1Hover
        contentItem: MaterialSymbol {
            text: mb.simbolo
            fill: 1
            iconSize: mb.primary ? 26 : 22
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: mb.primary ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer0
        }
    }

    ColumnLayout {
        id: column
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
        spacing: 12

        RowLayout {
            spacing: 6
            MaterialSymbol { text: "music_note"; iconSize: 18; color: Appearance.colors.colPrimary }
            StyledText {
                Layout.fillWidth: true
                text: root.player?.identity ?? "Sin reproductor"
                color: Appearance.colors.colOnLayer1
                font.pixelSize: Appearance.font.pixelSize.smaller
            }
            HeaderButton {      // encender o apagar el procesamiento
                simbolo: "power_settings_new"
                toggled: EqState.power
                onClicked: EqState.setPower(!EqState.power)
            }
        }

        RowLayout {
            spacing: 12

            Rectangle {
                implicitWidth: 64
                implicitHeight: 64
                radius: width / 2
                color: Appearance.colors.colSecondaryContainer

                MaterialSymbol {
                    anchors.centerIn: parent
                    visible: art.status !== Image.Ready
                    text: "album"
                    iconSize: 30
                    color: Appearance.colors.colOnSecondaryContainer
                }
                Image {
                    id: art
                    anchors.fill: parent
                    source: root.player?.trackArtUrl ?? ""
                    sourceSize: Qt.size(128, 128)
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    layer.enabled: true
                    layer.effect: OpacityMask {
                        maskSource: Rectangle { width: art.width; height: art.height; radius: width / 2 }
                    }
                    // El disco gira mientras suena
                    RotationAnimation on rotation {
                        from: 0; to: 360; duration: 12000
                        loops: Animation.Infinite
                        running: root.visible
                        paused: running && !(root.player?.isPlaying ?? false)
                    }
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                StyledText {
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    text: root.player?.trackTitle || "Nada sonando"
                    font.pixelSize: Appearance.font.pixelSize.normal
                    font.weight: Font.DemiBold
                    color: Appearance.colors.colOnLayer0
                }
                StyledText {
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    text: root.player?.trackArtist ?? ""
                    color: Appearance.colors.colOnLayer1
                    font.pixelSize: Appearance.font.pixelSize.smallie
                }
            }

            MediaButton { simbolo: "skip_previous"; onClicked: root.player?.previous() }
            MediaButton {
                primary: true
                simbolo: (root.player?.isPlaying ?? false) ? "pause" : "play_arrow"
                onClicked: root.player?.togglePlaying()
            }
            MediaButton { simbolo: "skip_next"; onClicked: root.player?.next() }
        }

        RowLayout {
            spacing: 8
            StyledText {
                text: root.clock(root.player?.position)
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colOnLayer1
            }
            Item {
                Layout.fillWidth: true
                implicitHeight: 14
                readonly property real progress: (root.player?.length ?? 0) > 0
                    ? Math.max(0, Math.min(1, root.player.position / root.player.length)) : 0

                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width; height: 4; radius: 2
                    color: Appearance.colors.colSecondaryContainer
                }
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width * parent.progress; height: 4; radius: 2
                    color: Appearance.colors.colPrimary
                }
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    x: parent.width * parent.progress - width / 2
                    width: 10; height: 10; radius: 5
                    color: Appearance.colors.colPrimary
                }
                MouseArea {
                    id: seek
                    anchors.fill: parent
                    preventStealing: true
                    cursorShape: Qt.PointingHandCursor
                    onReleased: event => {
                        if (root.player?.canSeek && root.player.length > 0)
                            root.player.position = root.player.length * Math.max(0, Math.min(1, event.x / width))
                    }
                }
            }
            StyledText {
                text: root.clock(root.player?.length)
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colOnLayer1
            }
        }

        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Appearance.colors.colOutlineVariant }

        RowLayout {
            spacing: 8

            // Selector Ecualizador / Compresor con píldora deslizante
            Rectangle {
                implicitWidth: 212
                implicitHeight: 30
                radius: height / 2
                color: Appearance.colors.colSecondaryContainer

                Rectangle {
                    x: 3 + root.tab * width
                    y: 3
                    width: (parent.width - 6) / 2
                    height: parent.height - 6
                    radius: height / 2
                    color: Appearance.colors.colPrimary
                    Behavior on x {
                        NumberAnimation {
                            duration: Appearance.animationCurves.expressiveFastSpatialDuration
                            easing.type: Easing.BezierSpline
                            easing.bezierCurve: Appearance.animationCurves.expressiveFastSpatial
                        }
                    }
                }
                Row {
                    x: 3
                    Repeater {
                        model: ["Ecualizador", "Compresor"]
                        delegate: MouseArea {
                            required property string modelData
                            required property int index
                            width: 103
                            height: 30
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.tab = index
                            StyledText {
                                anchors.centerIn: parent
                                text: parent.modelData
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: root.tab === parent.index ? Appearance.m3colors.m3onPrimary
                                    : Appearance.colors.colOnSecondaryContainer
                            }
                        }
                    }
                }
            }
            RippleButton {     // modo del ecualizador: gráfico (10 bandas fijas) o paramétrico
                visible: root.tab === 0
                implicitWidth: modoTexto.implicitWidth + 18
                implicitHeight: 26
                buttonRadius: Appearance.rounding.full
                colBackground: Appearance.colors.colSecondaryContainer
                colBackgroundHover: Appearance.colors.colSecondaryContainerHover
                onClicked: EqState.setModo(EqState.modo === "parametrico" ? "grafico" : "parametrico")
                contentItem: StyledText {
                    id: modoTexto
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    text: EqState.modo === "parametrico" ? "Paramétrico" : "Gráfico"
                    font.pixelSize: Appearance.font.pixelSize.smaller
                    color: Appearance.colors.colOnSecondaryContainer
                }
                StyledToolTip { text: "Modo del ecualizador (clic para cambiar)" }
            }
            StyledText {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignRight
                elide: Text.ElideRight
                visible: root.tab === 1 || EqState.modo !== "parametrico"
                text: !EqState.power ? "apagado" : EqState.failed ? "inactivo"
                    : root.tab === 0 ? EqState.preset : EqState.comp.preset
                color: EqState.failed && EqState.power ? Appearance.colors.colError : Appearance.colors.colOnLayer1
                font.pixelSize: Appearance.font.pixelSize.smaller
            }
            StyledSwitch {
                enabled: EqState.power && (root.tab === 0 || EqState.compAvailable)
                checked: root.tab === 0 ? EqState.active : EqState.comp.on
                onClicked: {
                    if (root.tab === 0) EqState.setOn(checked)
                    else EqState.changeComp({ on: checked })
                    checked = Qt.binding(() => root.tab === 0 ? EqState.active : EqState.comp.on)
                }
            }
        }

        // Altura fija: la ventana no cambia de tamaño al alternar
        Item {
            id: modules
            Layout.fillWidth: true
            implicitHeight: 262
            enabled: EqState.power
            opacity: EqState.power ? 1 : 0.35
            Behavior on opacity { NumberAnimation { duration: 200 } }
            clip: true

            CompView {
                id: compView
                width: parent.width
                height: parent.height
                x: root.tab === 1 ? 0 : width
                opacity: root.tab === 1 ? 1 : 0
                visible: opacity > 0
                Behavior on x { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
                Behavior on opacity { NumberAnimation { duration: 220 } }
            }

            ParamEq {
                id: paramEq
                width: parent.width
                height: parent.height
                x: root.tab === 0 ? 0 : -width
                opacity: root.tab === 0 && EqState.modo === "parametrico" ? 1 : 0
                visible: opacity > 0
                Behavior on x { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
                Behavior on opacity { NumberAnimation { duration: 220 } }
            }

            ColumnLayout {
                width: parent.width
                height: parent.height
                spacing: 12
                x: root.tab === 0 ? 0 : -width
                opacity: root.tab === 0 && EqState.modo !== "parametrico" ? 1 : 0
                visible: opacity > 0
                Behavior on x { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
                Behavior on opacity { NumberAnimation { duration: 220 } }

        Item {
            id: bands
            property int busy: 0
            readonly property real slot: width / 10
            readonly property real trackHeight: 164
            Layout.fillWidth: true
            implicitHeight: trackHeight + 20
            opacity: EqState.active ? 1 : 0.45
            Behavior on opacity { NumberAnimation { duration: 200 } }

            // Curva que une las perillas
            Canvas {
                id: curve
                width: parent.width
                height: bands.trackHeight
                property color stroke: Appearance.colors.colPrimary
                onStrokeChanged: requestPaint()
                onWidthChanged: requestPaint()
                onPaint: {
                    const ctx = getContext("2d")
                    ctx.reset()
                    const points = []
                    for (let i = 0; i < repeater.count; i++) {
                        const band = repeater.itemAt(i)
                        if (band) points.push([band.x + band.width / 2, band.knobY])
                    }
                    if (points.length < 2) return
                    ctx.beginPath()
                    ctx.moveTo(points[0][0], points[0][1])
                    for (let i = 1; i < points.length; i++) {
                        const mid = (points[i - 1][0] + points[i][0]) / 2
                        ctx.bezierCurveTo(mid, points[i - 1][1], mid, points[i][1], points[i][0], points[i][1])
                    }
                    ctx.lineWidth = 2
                    ctx.strokeStyle = stroke
                    ctx.stroke()
                }
            }

            Repeater {
                id: repeater
                model: 10
                delegate: Item {
                    id: band
                    required property int index
                    property real level: root.shown ? (EqState.gains[index] ?? 0) : -18
                    readonly property real knobY: 7 + (18 - level) / 36 * (bands.trackHeight - 14)
                    x: index * bands.slot
                    width: bands.slot
                    height: bands.height
                    onKnobYChanged: curve.requestPaint()

                    Behavior on level {
                        enabled: !drag.pressed
                        SequentialAnimation {
                            PauseAnimation { duration: band.index * 22 }
                            NumberAnimation {
                                duration: Appearance.animationCurves.expressiveDefaultSpatialDuration
                                easing.type: Easing.BezierSpline
                                easing.bezierCurve: Appearance.animationCurves.expressiveDefaultSpatial
                            }
                        }
                    }

                    Rectangle {
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: 8; height: bands.trackHeight; radius: 4
                        color: Appearance.colors.colSecondaryContainer
                    }
                    Rectangle {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: band.knobY
                        width: 8; height: Math.max(0, bands.trackHeight - band.knobY); radius: 4
                        color: Appearance.colors.colPrimary
                        opacity: 0.55
                    }
                    Rectangle {
                        anchors.horizontalCenter: parent.horizontalCenter
                        y: band.knobY - height / 2
                        width: 14; height: 14; radius: 7
                        color: Appearance.colors.colPrimary
                        scale: drag.pressed ? 1.35 : 1
                        Behavior on scale { NumberAnimation { duration: 120 } }
                    }
                    StyledText {
                        anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
                        text: drag.pressed ? (band.level > 0 ? "+" : "") + band.level : EqState.freqLabels[band.index]
                        font.pixelSize: Appearance.font.pixelSize.smallest
                        color: Appearance.colors.colOnLayer1
                    }
                    MouseArea {
                        id: drag
                        width: parent.width
                        height: bands.trackHeight
                        preventStealing: true
                        cursorShape: Qt.PointingHandCursor
                        function pick(y) { EqState.setGain(band.index, 18 - (y - 7) / (height - 14) * 36) }
                        onPressedChanged: bands.busy += pressed ? 1 : -1
                        onPressed: event => pick(event.y)
                        onPositionChanged: event => { if (pressed) pick(event.y) }
                        onDoubleClicked: EqState.setGain(band.index, 0)
                    }
                }
            }
        }

        GridLayout {
            columns: 4
            rowSpacing: 6
            columnSpacing: 6
            uniformCellWidths: true

            Repeater {
                model: EqState.presets
                delegate: PresetChip {
                    required property var modelData
                    label: modelData.name
                    toggled: EqState.preset === modelData.name
                    onClicked: EqState.usePreset(modelData)
                }
            }
        }
            }
        }

        // Analizador de espectro (RTA): mostrar u ocultar, sacarlo a una ventana, siempre al frente
        RowLayout {
            spacing: 6
            MaterialSymbol { text: "graphic_eq"; iconSize: 18; color: Appearance.colors.colPrimary }
            StyledText {
                Layout.fillWidth: true
                text: RtaState.floating ? "Analizador (RTA) · en ventana" : "Analizador (RTA)"
                color: Appearance.colors.colOnLayer1
                font.pixelSize: Appearance.font.pixelSize.smaller
            }
            RtaModo {}
            HeaderButton {
                simbolo: RtaState.show ? "visibility" : "visibility_off"
                toggled: RtaState.show
                enabled: !RtaState.floating
                opacity: enabled ? 1 : 0.4
                onClicked: RtaState.setShow(!RtaState.show)
                StyledToolTip { text: RtaState.show ? "Ocultar analizador" : "Mostrar analizador" }
            }
            HeaderButton {
                simbolo: "picture_in_picture_alt"
                toggled: RtaState.floating
                onClicked: RtaState.setFloating(!RtaState.floating)
                StyledToolTip { text: RtaState.floating ? "Regresar al panel" : "Ventana flotante" }
            }
            HeaderButton {
                simbolo: "push_pin"
                toggled: RtaState.onTop
                onClicked: RtaState.setOnTop(!RtaState.onTop)
                StyledToolTip { text: RtaState.onTop ? "Quitar de siempre al frente" : "Siempre al frente" }
            }
        }
        RtaView {
            Layout.fillWidth: true
            implicitHeight: 120
            visible: RtaState.show && !RtaState.floating
            live: visible && root.shown && root.visible
        }
    }
}
