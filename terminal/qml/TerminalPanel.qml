pragma ComponentBehavior: Bound

import qs
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.common.functions
import qs.modules.ii.terminal
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell

// Mini terminal con pestañas tipo globo. Sustituye a la pestaña de IA de la barra lateral.
FocusScope {
    id: root

    property bool shown: GlobalStates.sidebarLeftOpen && SwipeView.isCurrentItem
    property bool framed: false        // true en el escritorio
    readonly property bool glass: true // pide a la barra lateral quitar su fondo sólido
    property string confirm            // "", "clear" o el id de la pestaña a cerrar
    property bool counted: false
    readonly property var activeTab: TermState.tabs.find(t => t.active)

    // Paleta ANSI derivada del tema: cambia junto con end-4
    readonly property bool dark: Appearance.m3colors.darkmode
    function tone(hue, bright) {
        const base = Qt.hsla(hue, 0.7, root.dark ? (bright ? 0.80 : 0.70) : (bright ? 0.42 : 0.33), 1)
        return hex(ColorUtils.mix(base, Appearance.colors.colPrimary, 0.8))
    }
    function hex(c) { return Qt.rgba(c.r, c.g, c.b, 1).toString() }
    readonly property string fg: hex(Appearance.colors.colOnLayer0)
    readonly property string bg: hex(Appearance.m3colors.m3background)
    readonly property var ansi: [
        hex(Appearance.colors.colOutlineVariant), tone(0.99, false), tone(0.33, false), tone(0.12, false),
        tone(0.60, false), tone(0.83, false), tone(0.50, false), fg,
        hex(Appearance.m3colors.m3outline), tone(0.99, true), tone(0.33, true), tone(0.12, true),
        tone(0.60, true), tone(0.83, true), tone(0.50, true), fg
    ]

    readonly property string html: {
        const colors = ansi, normal = fg, back = bg, accent = hex(Appearance.colors.colPrimary)
        const pick = (v, fallback) => v === -1 ? fallback : (typeof v === "number" ? colors[v] : v)
        const escape = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
        const body = TermState.lines.map(line => line.map(run => {
            const flags = run[3]
            let color = pick(run[1], normal), fill = pick(run[2], "")
            if (flags & 4) { const swap = color; color = fill || back; fill = swap }
            if (flags & 16) { color = back; fill = accent }
            let style = "color:" + color + ";"
            if (fill) style += "background-color:" + fill + ";"
            if (flags & 1) style += "font-weight:bold;"
            if (flags & 2) style += "text-decoration:underline;"
            if (flags & 32) style += "font-style:italic;"
            return "<span style=\"" + style + "\">" + escape(run[0]) + "</span>"
        }).join("")).join("<br>")
        return "<div style=\"white-space:pre\">" + body + "</div>"
    }

    function count(value) {
        if (value === counted) return
        counted = value
        TermState.viewers += value ? 1 : -1
    }
    function fit() {
        if (!shown || area.width <= 0 || area.height <= 0) return
        if (framed && TermState.sideShowing) return
        TermState.resize(Math.floor((area.width - 20) / metrics.advanceWidth("M")),
                         Math.floor((area.height - 16) / metrics.lineSpacing))
    }
    function focusTerminal() {
        input.forceActiveFocus()
        fit()
    }
    function accept() {
        if (confirm === "clear") TermState.send({ op: "clear" })
        else if (confirm) TermState.send({ op: "close", id: confirm })
        confirm = ""
        focusTerminal()
    }

    onShownChanged: {
        count(shown)
        if (!framed) TermState.sideShowing = shown
        if (!shown) confirm = ""
        else Qt.callLater(framed ? fit : focusTerminal)   // al reabrir ya puedes escribir
    }
    Connections {
        target: TermState
        function onSideShowingChanged() {
            if (root.framed && !TermState.sideShowing) Qt.callLater(root.fit)
        }
    }
    Component.onCompleted: count(shown)
    Component.onDestruction: count(false)

    function key(event) {
        const ctrl = event.modifiers & Qt.ControlModifier
        const shift = event.modifiers & Qt.ShiftModifier
        const alt = event.modifiers & Qt.AltModifier
        if (confirm) {          // "No" es la opción por defecto: solo S confirma
            event.accepted = true
            if (event.key === Qt.Key_S) accept()
            else confirm = ""
            return
        }
        if (ctrl && shift) {
            if (event.key === Qt.Key_C) output.copy()
            else if (event.key === Qt.Key_V) TermState.send({ op: "paste", data: Quickshell.clipboardText })
            else if (event.key === Qt.Key_T) TermState.send({ op: "new" })
            else if (event.key === Qt.Key_W && activeTab) confirm = activeTab.id
            else return
            event.accepted = true
            return
        }
        if (ctrl && (event.key === Qt.Key_PageUp || event.key === Qt.Key_PageDown)) return  // pestañas de la barra
        if (shift && (event.key === Qt.Key_PageUp || event.key === Qt.Key_PageDown)) {
            TermState.send({ op: "scroll", delta: event.key === Qt.Key_PageUp ? 10 : -10 })
            event.accepted = true
            return
        }
        const names = {}
        names[Qt.Key_Return] = "Enter"; names[Qt.Key_Enter] = "Enter"; names[Qt.Key_Backspace] = "BSpace"
        names[Qt.Key_Tab] = "Tab"; names[Qt.Key_Backtab] = "BTab"; names[Qt.Key_Escape] = "Escape"
        names[Qt.Key_Up] = "Up"; names[Qt.Key_Down] = "Down"; names[Qt.Key_Left] = "Left"; names[Qt.Key_Right] = "Right"
        names[Qt.Key_Home] = "Home"; names[Qt.Key_End] = "End"; names[Qt.Key_PageUp] = "PPage"
        names[Qt.Key_PageDown] = "NPage"; names[Qt.Key_Insert] = "IC"; names[Qt.Key_Delete] = "DC"
        const prefix = (ctrl ? "C-" : "") + (alt ? "M-" : "")
        let name = names[event.key]
        if (!name && (ctrl || alt) && event.key >= Qt.Key_A && event.key <= Qt.Key_Z)
            name = String.fromCharCode(event.key).toLowerCase()
        if (!name && ctrl && event.key === Qt.Key_Space) name = "Space"
        if (name) TermState.send({ op: "key", data: prefix + name })
        else if (ctrl && event.text) TermState.send({ op: "text", data: event.text })
        else return             // texto normal y acentos: los recoge el TextInput
        event.accepted = true
    }

    FontMetrics {
        id: metrics
        font.family: Appearance.font.family.monospace
        font.pixelSize: Appearance.font.pixelSize.smaller
    }

    // Entrada oculta: permite acentos con teclas muertas (teclado latinoamericano)
    TextInput {
        id: input
        focus: true
        width: 1; height: 1; opacity: 0
        onTextChanged: if (text.length > 0) { TermState.send({ op: "text", data: text }); clear() }
        Keys.onShortcutOverride: event => event.accepted = true
        Keys.onPressed: event => root.key(event)
        onActiveFocusChanged: if (activeFocus) root.fit()
    }

    Rectangle {
        anchors.fill: parent
        visible: root.framed
        radius: Appearance.rounding.large
        color: Cristal.fondo
        border.width: 1
        border.color: Cristal.borde
    }

    component Bubble: RippleButton {
        id: bubble
        property string symbol
        implicitWidth: 28
        implicitHeight: 28
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colSecondaryContainer
        colBackgroundHover: Appearance.colors.colSecondaryContainerHover
        contentItem: MaterialSymbol {
            text: bubble.symbol
            iconSize: 17
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: bubble.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
        }
    }

    ColumnLayout {
        anchors { fill: parent; margins: 8 }
        spacing: 8

        RowLayout {
            spacing: 6

            // Pestañas en globo, como el selector de escritorios
            Flickable {
                id: strip
                function reveal(x, w) {
                    contentX = Math.max(0, Math.min(Math.max(contentX, x + w + 33 - width), x))
                }
                Layout.fillWidth: true
                implicitHeight: 28
                contentWidth: bubbles.width
                clip: true
                boundsBehavior: Flickable.StopAtBounds

                Row {
                    id: bubbles
                    spacing: 5
                    Repeater {
                        model: TermState.tabs.length
                        delegate: Rectangle {
                            id: tab
                            required property int index
                            readonly property var info: TermState.tabs[index] ?? ({})
                            readonly property bool current: info.active ?? false
                            width: current ? 112 : 28
                            height: 28
                            radius: 14
                            color: current ? Appearance.colors.colPrimary : Appearance.colors.colSecondaryContainer
                            Behavior on width {
                                NumberAnimation {
                                    duration: Appearance.animationCurves.expressiveFastSpatialDuration
                                    easing.type: Easing.BezierSpline
                                    easing.bezierCurve: Appearance.animationCurves.expressiveFastSpatial
                                }
                            }
                            Behavior on color { ColorAnimation { duration: 180 } }
                            onCurrentChanged: if (current) Qt.callLater(strip.reveal, x, 112)

                            StyledText {
                                anchors.centerIn: parent
                                visible: !tab.current
                                text: tab.index + 1
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: Appearance.colors.colOnSecondaryContainer
                            }
                            StyledText {
                                anchors { left: parent.left; right: closer.left; leftMargin: 11; verticalCenter: parent.verticalCenter }
                                visible: tab.current
                                elide: Text.ElideRight
                                text: tab.info.title ?? ""
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: Appearance.m3colors.m3onPrimary
                            }
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                                onClicked: event => {
                                    if (event.button === Qt.MiddleButton) root.confirm = tab.info.id
                                    else TermState.send({ op: "select", id: tab.info.id })
                                    root.focusTerminal()
                                }
                            }
                            MouseArea {
                                id: closer
                                anchors { right: parent.right; rightMargin: 5; verticalCenter: parent.verticalCenter }
                                width: 20; height: 20
                                visible: tab.current
                                cursorShape: Qt.PointingHandCursor
                                onClicked: { root.confirm = tab.info.id; root.focusTerminal() }
                                MaterialSymbol {
                                    anchors.centerIn: parent
                                    text: "close"
                                    iconSize: 14
                                    color: Appearance.m3colors.m3onPrimary
                                }
                            }
                        }
                    }
                    Bubble { symbol: "add"; onClicked: { TermState.send({ op: "new" }); root.focusTerminal() } }
                }
            }
            Bubble { symbol: "delete_sweep"; onClicked: { root.confirm = "clear"; root.focusTerminal() } }
            Bubble { symbol: "desktop_windows"; toggled: TermState.desk; onClicked: TermState.setDesk(!TermState.desk) }
        }

        Rectangle {
            id: area
            Layout.fillWidth: true
            Layout.fillHeight: true
            radius: Appearance.rounding.normal
            color: Cristal.recuadro(root.framed ? Cristal.tWidgets : Cristal.tIzquierda)
            border.width: 1
            border.color: input.activeFocus ? Appearance.colors.colPrimary : Appearance.colors.colOutlineVariant
            clip: true
            onWidthChanged: Qt.callLater(root.fit)
            onHeightChanged: Qt.callLater(root.fit)

            TextEdit {
                id: output
                anchors { fill: parent; leftMargin: 10; topMargin: 8 }
                readOnly: true
                selectByMouse: true
                persistentSelection: true
                activeFocusOnPress: false
                textFormat: TextEdit.RichText
                wrapMode: TextEdit.NoWrap
                font: metrics.font
                color: root.fg
                selectionColor: Appearance.colors.colSecondaryContainer
                text: root.html
            }
            TapHandler { onPressedChanged: if (pressed) root.focusTerminal() }
            WheelHandler {
                property real pending: 0       // el touchpad manda pasos muy pequeños
                onWheel: event => {
                    pending += event.angleDelta.y
                    const delta = Math.trunc(pending / 40)
                    if (delta === 0) return
                    pending -= delta * 40
                    TermState.send({ op: "scroll", delta: delta })
                }
            }

            StyledText {
                anchors.centerIn: parent
                visible: TermState.error.length > 0
                text: TermState.error
                color: Appearance.colors.colError
            }
            StyledText {
                anchors { right: parent.right; bottom: parent.bottom; margins: 8 }
                visible: TermState.scroll > 0
                text: "historial ↑ " + TermState.scroll
                font.pixelSize: Appearance.font.pixelSize.smallest
                color: Appearance.colors.colPrimary
            }

            // Confirmación antes de borrar; "No" por defecto
            Rectangle {
                anchors.centerIn: parent
                visible: root.confirm.length > 0
                width: question.implicitWidth + 32
                height: question.implicitHeight + 28
                radius: Appearance.rounding.normal
                color: Appearance.m3colors.m3surfaceContainerHigh
                border.width: 1
                border.color: Appearance.colors.colOutlineVariant

                ColumnLayout {
                    id: question
                    anchors.centerIn: parent
                    spacing: 10
                    StyledText {
                        text: root.confirm === "clear" ? "¿Limpiar esta pestaña?" : "¿Cerrar esta pestaña?"
                        color: Appearance.colors.colOnLayer0
                    }
                    RowLayout {
                        Layout.alignment: Qt.AlignHCenter
                        RippleButton {
                            implicitWidth: 70; implicitHeight: 30
                            toggled: true
                            buttonText: "No"
                            onClicked: { root.confirm = ""; root.focusTerminal() }
                            contentItem: StyledText { text: "No"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; color: Appearance.m3colors.m3onPrimary }
                        }
                        RippleButton {
                            implicitWidth: 70; implicitHeight: 30
                            colBackground: Appearance.colors.colSecondaryContainer
                            onClicked: root.accept()
                            contentItem: StyledText { text: "Sí"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; color: Appearance.colors.colOnSecondaryContainer }
                        }
                    }
                }
            }
        }
    }
}
