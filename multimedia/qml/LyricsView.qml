pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris

// Letras sincronizadas. Clic en una línea para saltar; - / + corrigen el desfase.
ColumnLayout {
    id: root

    property MprisPlayer player
    property bool live: false
    property string url
    property string status: "loading"
    property var lines: []
    property string plain
    property real offset: 0
    property string loadedKey

    readonly property int duration: {
        const d = Math.round(player?.length ?? 0)
        return d > 0 && d < 36000 ? d : 0
    }
    readonly property string key: JSON.stringify([player?.trackTitle ?? "", player?.trackArtist ?? "", duration])
    readonly property int current: {
        const now = (player?.position ?? 0) + offset
        let i = -1
        while (i + 1 < lines.length && lines[i + 1][0] <= now) i++
        return i
    }
    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")

    function request() {
        if (!live || key === loadedKey) return
        status = "loading"
        lines = []
        plain = ""
        offset = 0
        delay.restart()
    }
    onKeyChanged: request()
    onLiveChanged: request()
    Component.onCompleted: request()

    // El navegador actualiza los datos por partes: esperar antes de buscar
    Timer {
        id: delay
        interval: 700
        onTriggered: {
            if (fetch.running) { restart(); return }
            fetch.command = ["python3", root.base + "/lalo-widgets/lyrics.py",
                "--title=" + (root.player?.trackTitle ?? ""), "--artist=" + (root.player?.trackArtist ?? ""),
                "--album=" + (root.player?.trackAlbum ?? ""), "--url=" + root.url,
                "--player=" + (root.player?.identity ?? ""), "--duration=" + root.duration, "--key=" + root.key]
            fetch.running = true
        }
    }
    Process {
        id: fetch
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const r = JSON.parse(text)
                    if (r.key !== root.key) return
                    root.lines = r.synced
                    root.plain = r.plain
                    root.status = r.status
                    root.loadedKey = r.status === "error" ? "" : r.key
                } catch (e) {
                    root.status = "error"
                }
            }
        }
    }

    component Nudge: RippleButton {
        id: nudge
        property string label
        implicitWidth: 24
        implicitHeight: 22
        buttonRadius: Appearance.rounding.full
        contentItem: StyledText {
            text: nudge.label
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: Appearance.colors.colOnLayer0
        }
    }

    RowLayout {
        MaterialSymbol { text: "lyrics"; iconSize: 18; color: Appearance.colors.colPrimary }
        StyledText {
            Layout.fillWidth: true
            text: "Letras" + (root.offset !== 0 ? "  " + (root.offset > 0 ? "+" : "") + root.offset + " s" : "")
            font.weight: Font.DemiBold
            color: Appearance.colors.colOnLayer0
        }
        Nudge { label: "−"; visible: root.lines.length > 0; onClicked: root.offset -= 0.5 }
        Nudge { label: "+"; visible: root.lines.length > 0; onClicked: root.offset += 0.5 }
    }

    Item {
        Layout.fillWidth: true
        Layout.fillHeight: true
        clip: true

        ListView {
            id: list
            anchors.fill: parent
            visible: root.lines.length > 0
            model: root.lines
            currentIndex: root.current
            spacing: 4
            highlightRangeMode: ListView.ApplyRange
            preferredHighlightBegin: height / 2 - 24
            preferredHighlightEnd: height / 2 + 24
            highlightMoveDuration: 350
            delegate: StyledText {
                id: line
                required property var modelData
                required property int index
                readonly property bool active: index === root.current
                width: list.width
                wrapMode: Text.Wrap
                text: modelData[1]
                font.pixelSize: active ? Appearance.font.pixelSize.normal : Appearance.font.pixelSize.smallie
                font.weight: active ? Font.DemiBold : Font.Normal
                color: active ? Appearance.colors.colPrimary : Appearance.colors.colOnLayer1
                opacity: active ? 1 : 0.6
                Behavior on opacity { NumberAnimation { duration: 200 } }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: if (root.player?.canSeek) root.player.position = Math.max(0, line.modelData[0] - root.offset)
                }
            }
        }

        StyledFlickable {
            anchors.fill: parent
            visible: root.lines.length === 0 && root.plain.length > 0
            contentHeight: plainText.implicitHeight
            StyledText {
                id: plainText
                width: parent.width
                wrapMode: Text.Wrap
                text: root.plain
                font.pixelSize: Appearance.font.pixelSize.smallie
                color: Appearance.colors.colOnLayer0
            }
        }

        StyledText {
            anchors.centerIn: parent
            width: parent.width
            wrapMode: Text.Wrap
            horizontalAlignment: Text.AlignHCenter
            visible: root.lines.length === 0 && root.plain.length === 0
            color: Appearance.colors.colOnLayer1
            text: root.status === "loading" ? "Buscando letra…"
                : root.status === "instrumental" ? "Instrumental"
                : root.status === "error" ? "Sin conexión con el servicio de letras"
                : "No encontré la letra"
        }
    }
}
