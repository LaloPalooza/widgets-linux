pragma ComponentBehavior: Bound

import qs.services
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.common.functions
import qs.modules.ii.multimedia
import qs.modules.ii.lalo
import Qt5Compat.GraphicalEffects
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris

Item {
    id: root

    property bool shown: false
    property bool framed: false    // true en el escritorio: dibuja su propio vidrio
    readonly property bool busy: seek.pressed
    readonly property MprisPlayer player: MprisController.activePlayer
    property list<real> points: []

    implicitWidth: 760
    implicitHeight: 264

    readonly property string pageUrl: String(player?.metadata["xesam:url"] ?? "")
    readonly property string source: {
        if (!player) return "Sin reproductor"
        if (/spotify/i.test(player.identity + player.dbusName)) return "Spotify"
        if (pageUrl.includes("music.youtube.com")) return "YouTube Music"
        if (/youtube\.com|youtu\.be/.test(pageUrl)) return "YouTube"
        return player.identity
    }

    function clock(seconds) {
        const s = Math.max(0, Math.floor(seconds || 0))
        return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0")
    }
    function nextPlayer() {
        const list = MprisController.players
        if (list.length < 2) return
        MprisController.trackedPlayer = list[(list.indexOf(player) + 1) % list.length]
    }

    Timer {
        running: root.shown && (root.player?.isPlaying ?? false)
        interval: 250
        repeat: true
        onTriggered: root.player.positionChanged()
    }

    // Espectro: solo mientras el menú está visible
    Process {
        running: root.shown && (root.player?.isPlaying ?? false)
        onRunningChanged: if (!running) root.points = []
        command: ["cava", "-p", `${FileUtils.trimFileProtocol(Directories.scriptPath)}/cava/raw_output_config.txt`]
        stdout: SplitParser {
            onRead: data => root.points = data.split(";").map(p => parseFloat(p)).filter(p => !isNaN(p))
        }
    }

    component MediaKey: RippleButton {
        id: control
        property string simbolo
        implicitWidth: 40
        implicitHeight: 40
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colSecondaryContainer
        colBackgroundHover: Appearance.colors.colSecondaryContainerHover
        contentItem: MaterialSymbol {
            text: control.simbolo
            fill: 1
            iconSize: 21
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            color: control.toggled ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
        }
    }

    Rectangle {
        anchors.fill: parent
        visible: root.framed
        radius: Appearance.rounding.large
        color: Cristal.fondo
        border.width: 1
        border.color: Cristal.borde
    }

    RowLayout {
        anchors { fill: parent; margins: 18 }
        spacing: 18

        // Carátula con espectro circular
        Item {
            implicitWidth: 176
            implicitHeight: 176

            Repeater {
                model: 50
                delegate: Item {
                    id: ray
                    required property int index
                    readonly property real level: Math.min(1, (root.points[index] ?? 0) / 1000)
                    anchors.centerIn: parent
                    rotation: index * 7.2
                    Rectangle {
                        x: -1.5
                        y: -66 - height
                        width: 3
                        height: 4 + ray.level * 18
                        radius: 1.5
                        color: Appearance.colors.colPrimary
                        Behavior on height { NumberAnimation { duration: 60 } }
                    }
                }
            }
            Rectangle {
                id: disc
                anchors.centerIn: parent
                width: 124; height: 124; radius: 62
                color: Appearance.colors.colSecondaryContainer
                MaterialSymbol {
                    anchors.centerIn: parent
                    visible: art.status !== Image.Ready
                    text: "music_note"
                    iconSize: 48
                    color: Appearance.colors.colOnSecondaryContainer
                }
                Image {
                    id: art
                    anchors.fill: parent
                    source: root.player?.trackArtUrl ?? ""
                    sourceSize.height: 248
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    layer.enabled: true
                    layer.effect: OpacityMask {
                        maskSource: Rectangle { width: art.width; height: art.height; radius: width / 2 }
                    }
                }
            }
        }

        ColumnLayout {
            Layout.preferredWidth: 250
            Layout.maximumWidth: 250
            spacing: 4

            StyledText {
                Layout.fillWidth: true
                elide: Text.ElideRight
                text: root.player?.trackTitle || "Nada sonando"
                font.pixelSize: Appearance.font.pixelSize.huge
                font.weight: Font.DemiBold
                color: Appearance.colors.colOnLayer0
            }
            StyledText {
                Layout.fillWidth: true
                elide: Text.ElideRight
                text: root.player?.trackArtist ?? ""
                color: Appearance.colors.colPrimary
            }
            StyledText {
                Layout.fillWidth: true
                elide: Text.ElideRight
                text: root.player?.trackAlbum ?? ""
                font.pixelSize: Appearance.font.pixelSize.smaller
                color: Appearance.colors.colOnLayer1
            }

            StyledSlider {
                id: seek
                Layout.fillWidth: true
                configuration: StyledSlider.Configuration.Wavy
                animateWave: root.player?.isPlaying ?? false
                enabled: root.player?.canSeek ?? false
                tooltipContent: root.clock(value * (root.player?.length ?? 0))
                onPressedChanged: {
                    if (!pressed && root.player?.canSeek) root.player.position = value * root.player.length
                }
                Binding on value {
                    when: !seek.pressed
                    value: (root.player?.length ?? 0) > 0 ? Math.min(1, root.player.position / root.player.length) : 0
                    restoreMode: Binding.RestoreNone
                }
            }
            RowLayout {
                StyledText {
                    Layout.fillWidth: true
                    text: root.clock(root.player?.position)
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colOnLayer1
                }
                StyledText {
                    text: root.clock(root.player?.length)
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Appearance.colors.colOnLayer1
                }
            }

            RowLayout {
                Layout.alignment: Qt.AlignHCenter
                spacing: 6
                MediaKey {
                    simbolo: "shuffle"
                    enabled: root.player?.shuffleSupported ?? false
                    toggled: enabled && root.player.shuffle
                    onClicked: root.player.shuffle = !root.player.shuffle
                }
                MediaKey { simbolo: "skip_previous"; onClicked: root.player?.previous() }
                MediaKey {
                    implicitWidth: 76
                    toggled: true
                    simbolo: (root.player?.isPlaying ?? false) ? "pause" : "play_arrow"
                    onClicked: root.player?.togglePlaying()
                }
                MediaKey { simbolo: "skip_next"; onClicked: root.player?.next() }
                MediaKey {
                    enabled: root.player?.loopSupported ?? false
                    toggled: enabled && root.player.loopState !== MprisLoopState.None
                    simbolo: root.player?.loopState === MprisLoopState.Track ? "repeat_one" : "repeat"
                    onClicked: root.player.loopState = root.player.loopState === MprisLoopState.None ? MprisLoopState.Playlist
                        : root.player.loopState === MprisLoopState.Playlist ? MprisLoopState.Track : MprisLoopState.None
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 6

            LyricsView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                player: root.player
                live: root.shown
                url: root.pageUrl
            }
            RowLayout {
                spacing: 6
                RippleButton {   // fuente actual; clic para cambiar de reproductor
                    Layout.fillWidth: true
                    implicitHeight: 30
                    buttonRadius: Appearance.rounding.full
                    colBackground: Appearance.colors.colSecondaryContainer
                    colBackgroundHover: Appearance.colors.colSecondaryContainerHover
                    onClicked: root.nextPlayer()
                    contentItem: StyledText {
                        text: root.source + (MprisController.players.length > 1 ? "  ⇄" : "")
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        font.pixelSize: Appearance.font.pixelSize.smaller
                        color: Appearance.colors.colOnSecondaryContainer
                    }
                }
                RippleButton {   // agregar o quitar del escritorio
                    implicitWidth: 30
                    implicitHeight: 30
                    buttonRadius: Appearance.rounding.full
                    toggled: MediaState.desk
                    colBackground: Appearance.colors.colSecondaryContainer
                    colBackgroundHover: Appearance.colors.colSecondaryContainerHover
                    onClicked: MediaState.setDesk(!MediaState.desk)
                    contentItem: MaterialSymbol {
                        text: "desktop_windows"
                        iconSize: 17
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        color: MediaState.desk ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnSecondaryContainer
                    }
                }
            }
        }
    }
}
