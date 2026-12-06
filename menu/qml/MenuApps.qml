pragma ComponentBehavior: Bound

import qs
import qs.services
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland

// Menú de apps estilo Windows 11: ventana pequeña en el centro con buscador y todas las apps.
// Se abre con la tecla Super (toma el IPC "search" que usaba la vista general de end-4).
Scope {
    id: root
    property bool abierto: false
    readonly property string script: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/lalo-widgets/ventana.sh"
    onAbiertoChanged: if (abierto) Hyprland.refreshToplevels()

    IpcHandler {
        target: "search"
        function toggle(): void { root.abierto = !root.abierto }
        function open(): void { root.abierto = true }
        function close(): void { root.abierto = false }
        function toggleReleaseInterrupt(): void { GlobalStates.superReleaseMightTrigger = false }
        function workspacesToggle(): void { GlobalStates.overviewOpen = !GlobalStates.overviewOpen }
        function clipboardToggle(): void { GlobalStates.overviewOpen = true }
    }

    Loader {
        active: root.abierto
        sourceComponent: PanelWindow {
            id: ventana
            color: "transparent"
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "quickshell:lalo-menu"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
            anchors { top: true; bottom: true; left: true; right: true }

            readonly property var apps: {
                const q = buscar.text.trim()
                const lista = q ? AppSearch.fuzzyQuery(q)
                                : AppSearch.list.filter(a => !a.noDisplay).sort((a, b) => a.name.localeCompare(b.name))
                return lista
            }
            readonly property var minimizadas: Hyprland.toplevels.values.filter(t => t.workspace?.name === "special:minimizadas")
            function lanzar(app) {
                if (!app) return
                app.execute()
                root.abierto = false
            }

            // Clic fuera de la ventana: cerrar
            MouseArea {
                anchors.fill: parent
                onClicked: root.abierto = false
            }

            Rectangle {
                id: caja
                anchors.centerIn: parent
                width: Math.min(parent.width - 80, 680)
                height: Math.min(parent.height - 120, 620)
                radius: Appearance.rounding.large
                color: Cristal.fondo
                border.width: 1
                border.color: Cristal.borde
                Vidrio { z: -1; anchors.fill: parent; radius: parent.radius }
                // Aparece con un pequeño salto (solo opacidad y escala: barato para la GPU)
                opacity: 0
                scale: 0.94
                Component.onCompleted: { opacity = 1; scale = 1 }
                Behavior on opacity { NumberAnimation { duration: 140 } }
                Behavior on scale { NumberAnimation { duration: 180; easing.type: Easing.OutBack } }

                MouseArea { anchors.fill: parent }        // los clics dentro no cierran

                ColumnLayout {
                    anchors { fill: parent; margins: 22 }
                    spacing: 16

                    // Buscador
                    Rectangle {
                        Layout.fillWidth: true
                        implicitHeight: 44
                        radius: Appearance.rounding.full
                        color: Appearance.colors.colLayer2
                        RowLayout {
                            anchors { fill: parent; leftMargin: 16; rightMargin: 16 }
                            spacing: 10
                            MaterialSymbol { text: "search"; iconSize: 20; color: Appearance.colors.colSubtext }
                            TextField {
                                id: buscar
                                Layout.fillWidth: true
                                focus: true
                                placeholderText: "Busca una app ♡"
                                color: Appearance.colors.colOnLayer2
                                placeholderTextColor: Appearance.colors.colSubtext
                                background: null
                                font.pixelSize: Appearance.font.pixelSize.normal
                                Keys.onEscapePressed: root.abierto = false
                                Keys.onDownPressed: rejilla.forceActiveFocus()
                                onAccepted: ventana.lanzar(ventana.apps[0])
                            }
                        }
                    }

                    // Ventanas minimizadas (botón «–» de la barra de título): un clic las regresa
                    ColumnLayout {
                        Layout.fillWidth: true
                        visible: ventana.minimizadas.length > 0 && !buscar.text
                        spacing: 6
                        StyledText {
                            text: "Minimizadas"
                            font.weight: Font.Medium
                            color: Appearance.colors.colOnLayer0
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 6
                            Repeater {
                                model: ventana.minimizadas
                                delegate: RippleButton {
                                    id: min
                                    required property var modelData
                                    implicitHeight: 34
                                    implicitWidth: Math.min(220, filaMin.implicitWidth + 24)
                                    buttonRadius: Appearance.rounding.full
                                    colBackground: Appearance.colors.colSecondaryContainer
                                    colBackgroundHover: Appearance.colors.colSecondaryContainerHover
                                    onClicked: {
                                        Quickshell.execDetached(["sh", root.script, "restaurar", String(min.modelData.address)])
                                        root.abierto = false
                                    }
                                    contentItem: RowLayout {
                                        id: filaMin
                                        spacing: 6
                                        Image {
                                            Layout.preferredWidth: 18
                                            Layout.preferredHeight: 18
                                            sourceSize: Qt.size(18, 18)
                                            source: Quickshell.iconPath(AppSearch.guessIcon(min.modelData.lastIpcObject?.class ?? ""), "application-x-executable")
                                        }
                                        StyledText {
                                            Layout.maximumWidth: 170
                                            text: min.modelData.title
                                            elide: Text.ElideRight
                                            font.pixelSize: Appearance.font.pixelSize.smaller
                                            color: Appearance.colors.colOnSecondaryContainer
                                        }
                                    }
                                }
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        StyledText {
                            text: buscar.text ? "Resultados" : "Todas las apps"
                            font.pixelSize: Appearance.font.pixelSize.normal
                            font.weight: Font.Medium
                            color: Appearance.colors.colOnLayer0
                        }
                        MaterialSymbol { text: "favorite"; fill: 1; iconSize: 14; color: Appearance.colors.colPrimary }
                        Item { Layout.fillWidth: true }
                        StyledText {
                            text: ventana.apps.length + " apps"
                            font.pixelSize: Appearance.font.pixelSize.smaller
                            color: Appearance.colors.colSubtext
                        }
                    }

                    GridView {
                        id: rejilla
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        cellWidth: width / 6
                        cellHeight: 96
                        model: ventana.apps
                        boundsBehavior: Flickable.StopAtBounds
                        keyNavigationEnabled: true
                        cacheBuffer: 0
                        ScrollBar.vertical: ScrollBar {}
                        Keys.onReturnPressed: ventana.lanzar(ventana.apps[currentIndex])
                        Keys.onEscapePressed: root.abierto = false
                        delegate: RippleButton {
                            id: boton
                            required property var modelData
                            required property int index
                            width: rejilla.cellWidth - 6
                            height: rejilla.cellHeight - 6
                            buttonRadius: Appearance.rounding.normal
                            colBackground: rejilla.activeFocus && rejilla.currentIndex === index
                                ? Appearance.colors.colLayer2 : "transparent"
                            colBackgroundHover: Appearance.colors.colLayer2Hover
                            onClicked: ventana.lanzar(modelData)
                            contentItem: ColumnLayout {
                                spacing: 6
                                Image {
                                    Layout.alignment: Qt.AlignHCenter
                                    Layout.preferredWidth: 40
                                    Layout.preferredHeight: 40
                                    source: Quickshell.iconPath(AppSearch.guessIcon(boton.modelData.icon || boton.modelData.id), "application-x-executable")
                                    sourceSize: Qt.size(40, 40)
                                    asynchronous: true
                                }
                                StyledText {
                                    Layout.fillWidth: true
                                    Layout.leftMargin: 4
                                    Layout.rightMargin: 4
                                    horizontalAlignment: Text.AlignHCenter
                                    text: boton.modelData.name
                                    elide: Text.ElideRight
                                    font.pixelSize: Appearance.font.pixelSize.smaller
                                    color: Appearance.colors.colOnLayer0
                                }
                            }
                        }
                    }

                    // Pie: usuario y apagado (como el menú de Windows 11)
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 10
                        MaterialSymbol { text: "face_retouching_natural"; iconSize: 22; color: Appearance.colors.colPrimary }
                        StyledText {
                            text: SystemInfo.username
                            color: Appearance.colors.colOnLayer0
                        }
                        Item { Layout.fillWidth: true }
                        RippleButton {
                            implicitWidth: 38
                            implicitHeight: 38
                            buttonRadius: Appearance.rounding.full
                            onClicked: { root.abierto = false; GlobalStates.sessionOpen = true }
                            contentItem: MaterialSymbol {
                                horizontalAlignment: Text.AlignHCenter
                                text: "power_settings_new"
                                iconSize: 20
                                color: Appearance.colors.colOnLayer0
                            }
                        }
                    }
                }
            }
        }
    }
}
