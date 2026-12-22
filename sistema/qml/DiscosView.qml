pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.sistema
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: root

    readonly property var drives: [...SistemaState.drives].sort((a, b) => b.external - a.external)
    readonly property int externals: drives.filter(d => d.external).length
    spacing: 5

    component Accion: RippleButton {
        id: accion
        property string symbol
        property string label
        property bool working: false
        implicitHeight: 24
        implicitWidth: content.implicitWidth + 18
        buttonRadius: Appearance.rounding.full
        colBackground: Appearance.colors.colPrimary
        colBackgroundHover: Appearance.colors.colPrimaryHover
        enabled: !SistemaState.ejecting
        contentItem: Item {
            Row {
                id: content
                anchors.centerIn: parent
                spacing: 5
                MaterialSymbol {
                    id: glyph
                    text: accion.working ? "progress_activity" : accion.symbol
                    iconSize: 15
                    color: Appearance.m3colors.m3onPrimary
                    RotationAnimation on rotation {
                        from: 0; to: 360; duration: 900; loops: Animation.Infinite
                        running: accion.working
                        onRunningChanged: if (!running) glyph.rotation = 0
                    }
                }
                StyledText { text: accion.label; font.pixelSize: Appearance.font.pixelSize.smaller; color: Appearance.m3colors.m3onPrimary }
            }
        }
    }

    RowLayout {
        spacing: 6
        MaterialSymbol { text: "hard_drive"; iconSize: 18; color: Appearance.colors.colPrimary }
        StyledText { text: "Discos"; color: Appearance.colors.colOnLayer0 }
        StyledText {
            Layout.fillWidth: true
            text: root.externals + (root.externals === 1 ? " externo" : " externos")
            font.pixelSize: Appearance.font.pixelSize.smaller
            color: Cristal.suave
        }
        Accion { visible: root.externals > 0; symbol: "eject"; label: "Extraer todos"; onClicked: SistemaState.ejectAll() }
    }

    // Aviso de extracción: sigue visible aunque el disco ya no aparezca en la lista
    Repeater {
        model: Object.values(SistemaState.messages)
        delegate: StyledText {
            required property var modelData
            Layout.fillWidth: true
            elide: Text.ElideRight
            text: (modelData.label ?? modelData.drive) + ": " + modelData.message
            font.pixelSize: Appearance.font.pixelSize.smaller
            color: modelData.state === "error" ? Appearance.colors.colError : Appearance.colors.colPrimary
        }
    }

    Repeater {
        model: root.drives.length
        delegate: Rectangle {
            id: card
            required property int index
            readonly property var drive: root.drives[index] ?? ({ volumes: [] })
            // fuera las particiones diminutas sin montar (arranque, recuperación)
            readonly property var useful: (drive.volumes ?? []).filter(v => v.mount || Number(v.size) >= 2e9)
            Layout.fillWidth: true
            implicitHeight: body.implicitHeight + 20
            radius: 18
            color: Cristal.tono(Cristal.texto, 0.055)
            border { width: 1; color: Cristal.tono(Cristal.texto, 0.07) }

            ColumnLayout {
                id: body
                anchors { left: parent.left; right: parent.right; top: parent.top; margins: 10; leftMargin: 14; rightMargin: 12 }
                spacing: 2

                RowLayout {
                    spacing: 6
                    MaterialSymbol {
                        text: card.drive.external ? "usb" : "hard_drive"
                        iconSize: 17
                        color: Appearance.colors.colPrimary
                    }
                    StyledText {
                        Layout.fillWidth: true
                        elide: Text.ElideRight
                        text: card.drive.model ?? ""
                        font.pixelSize: Appearance.font.pixelSize.small
                        color: Appearance.colors.colOnLayer0
                    }
                    StyledText {
                        text: SistemaState.size(card.drive.size) + (card.drive.system ? " · sistema" : card.drive.external ? "" : " · interno")
                        font.pixelSize: Appearance.font.pixelSize.smallest
                        color: Cristal.suave
                    }
                    Accion {
                        visible: card.drive.external ?? false
                        symbol: "eject"
                        label: "Extraer"
                        working: SistemaState.messages[card.drive.name]?.state === "working"
                        onClicked: SistemaState.eject(card.drive.name)
                    }
                }

                Repeater {
                    model: Math.min(3, card.useful.length)
                    delegate: ColumnLayout {
                        id: volume
                        required property int index
                        readonly property var info: card.useful[index] ?? ({})
                        readonly property real fraction: info.mount && info.used ? Number(info.used) / Number(info.size) : 0
                        Layout.fillWidth: true
                        spacing: 1
                        RowLayout {
                            StyledText {
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                                text: (volume.info.name ?? "") + " · " + (volume.info.fs ?? "")
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: Appearance.colors.colOnLayer0
                            }
                            StyledText {
                                text: volume.info.mount ? SistemaState.size(volume.info.used) + " de " + SistemaState.size(volume.info.size) : "sin montar"
                                font.pixelSize: Appearance.font.pixelSize.smaller
                                color: Cristal.suave
                            }
                        }
                        Rectangle {
                            visible: !!volume.info.mount
                            Layout.fillWidth: true
                            implicitHeight: 4
                            radius: 2
                            color: Cristal.tono(Cristal.texto, 0.12)
                            Rectangle {
                                height: parent.height
                                radius: 2
                                width: parent.width * Math.min(1, volume.fraction)
                                color: volume.fraction > 0.9 ? Appearance.colors.colError : Appearance.colors.colPrimary
                                Behavior on width { NumberAnimation { duration: 800; easing.type: Easing.OutCubic } }
                            }
                        }
                    }
                }
                StyledText {
                    visible: card.useful.length > 3
                    text: "+" + (card.useful.length - 3) + " particiones más"
                    font.pixelSize: Appearance.font.pixelSize.smallest
                    color: Cristal.suave
                }
            }
        }
    }
}
