pragma ComponentBehavior: Bound

import qs.services
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.lateral
import qs.modules.ii.sistema
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets

// Lo que sale en la lengua del dock: nombre con su chincheta, dos datos y una gráfica o un control.
ColumnLayout {
    id: root
    property string cual
    property bool viva: false                // abierta de verdad: solo así se piden datos
    property bool fija: false
    readonly property bool busy: deslizador.pressed
    readonly property var h: LateralState.todas.find(t => t.id === cual) ?? ({})
    signal alternarFija()
    spacing: 6

    property bool contado: false
    function contar() {                      // temperatura e hilos: sistema.py solo corre con el detalle de CPU abierto
        const v = viva && cual === "cpu"
        if (v !== contado) { contado = v; SistemaState.viewers += v ? 1 : -1 }
        LateralState.viendoRed = viva && cual === "red"
    }
    onVivaChanged: contar()
    onCualChanged: contar()
    Component.onDestruction: { if (contado) SistemaState.viewers -= 1; LateralState.viendoRed = false }

    readonly property var temp: {
        const c = SistemaState.temps.filter(t => t.group === "CPU" && t.c != null)
        return c.find(t => t.label.startsWith("Package") || t.label === "Tctl") ?? c[0]
    }
    readonly property var cola: LateralState.pendientes.filter(p => !p.hecho)
    readonly property var pares: {
        const kb = v => (v / 1048576).toFixed(1) + " GB", hm = s => s > 0 ? (s >= 3600 ? Math.floor(s / 3600) + " h " : "") + Math.floor(s % 3600 / 60) + " min" : "—"
        switch (cual) {
        case "cpu": return [["Uso", Math.round(ResourceUsage.cpuUsage * 100) + " %"], ["Temperatura", temp ? Math.round(temp.c) + " °C" : "—"]]
        case "ram": return [["En uso", kb(ResourceUsage.memoryUsed)], ["Libre", kb(ResourceUsage.memoryFree)]]
        case "bateria": return [[Battery.isCharging ? "Llena en" : "Queda", hm(Battery.isCharging ? Battery.timeToFull : Battery.timeToEmpty)], ["Potencia", Math.abs(Battery.energyRate).toFixed(1) + " W"]]
        case "disco": return [["Ocupado", LateralState.gb(LateralState.discoUsado)], ["Libre", LateralState.gb(LateralState.discoTotal - LateralState.discoUsado)]]
        case "volumen": return [["Suena en", Audio.sink ? Audio.friendlyDeviceName(Audio.sink) : "—"], ["Nivel", Math.round(Audio.value * 100) + " %"]]
        case "brillo": return [["Nivel", Math.round((LateralState.monitorBrillo?.brightness ?? 0) * 100) + " %"]]
        case "red": return [["Bajada", LateralState.velocidad(LateralState.bajada)], ["Subida", LateralState.velocidad(LateralState.subida)]]
        case "foco": return [["Ahora", !LateralState.foco ? "Sin foco" : LateralState.foco.etiqueta === "descanso" ? "Descanso" : LateralState.foco.etiqueta || "En foco"], ["Hoy", LateralState.focoHoy + " min"]]
        }
        return []
    }

    component Boton: RippleButton {
        id: b
        property string texto
        property bool fuerte: false
        implicitHeight: 30
        implicitWidth: t.implicitWidth + 26
        buttonRadius: Appearance.rounding.full
        colBackground: fuerte ? Appearance.colors.colPrimary : Appearance.colors.colLayer2
        colBackgroundHover: fuerte ? Appearance.colors.colPrimaryHover : Appearance.colors.colLayer2Hover
        contentItem: StyledText { id: t; horizontalAlignment: Text.AlignHCenter; text: b.texto; font.pixelSize: Appearance.font.pixelSize.smaller; color: b.fuerte ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1 }
    }
    component Redondo: RippleButton {
        id: r
        property string simbolo
        property bool fuerte: false
        implicitWidth: 36; implicitHeight: 36
        buttonRadius: 18
        colBackground: fuerte ? Appearance.colors.colPrimary : "transparent"
        colBackgroundHover: fuerte ? Appearance.colors.colPrimaryHover : Appearance.colors.colLayer2Hover
        contentItem: MaterialSymbol { horizontalAlignment: Text.AlignHCenter; text: r.simbolo; iconSize: 20; fill: 1; color: r.fuerte ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1 }
    }

    RowLayout {
        StyledText { Layout.fillWidth: true; text: root.h.nombre ?? ""; color: Appearance.colors.colOnLayer0 }
        RippleButton {
            implicitWidth: 26; implicitHeight: 26; buttonRadius: 13
            colBackground: "transparent"
            onClicked: root.alternarFija()
            contentItem: MaterialSymbol { horizontalAlignment: Text.AlignHCenter; text: "keep"; iconSize: 16; fill: root.fija ? 1 : 0; color: root.fija ? Appearance.colors.colPrimary : Cristal.suave }
        }
    }
    RowLayout {
        visible: root.pares.length > 0
        spacing: 12
        Repeater {
            model: root.pares
            delegate: ColumnLayout {
                required property var modelData
                Layout.fillWidth: true
                Layout.preferredWidth: 1
                spacing: 0
                StyledText { text: parent.modelData[0]; font.pixelSize: Appearance.font.pixelSize.smallest; color: Cristal.suave }
                StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: parent.modelData[1]; font.pixelSize: Appearance.font.pixelSize.large; color: Appearance.colors.colOnLayer0 }
            }
        }
    }

    // música
    ColumnLayout {
        visible: root.cual === "musica"
        spacing: 0
        StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: MprisController.activePlayer?.trackTitle || "Nada sonando"; font.pixelSize: Appearance.font.pixelSize.large; color: Appearance.colors.colOnLayer0 }
        StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: MprisController.activePlayer?.trackArtist ?? ""; font.pixelSize: Appearance.font.pixelSize.smaller; color: Cristal.suave }
        RowLayout {
            Layout.topMargin: 6
            Redondo { simbolo: "skip_previous"; onClicked: MprisController.previous() }
            Redondo { simbolo: MprisController.isPlaying ? "pause" : "play_arrow"; fuerte: true; onClicked: MprisController.togglePlaying() }
            Redondo { simbolo: "skip_next"; onClicked: MprisController.next() }
        }
    }
    // ventanas: clic para ir, la cruz (o clic de en medio) la cierra
    ColumnLayout {
        visible: root.cual === "recientes"
        spacing: 2
        StyledText { visible: LateralState.ventanas.length === 0; text: "No hay ventanas abiertas"; color: Cristal.suave }
        Repeater {
            model: root.cual === "recientes" ? LateralState.ventanas.slice(0, 6) : []
            delegate: Rectangle {
                id: v
                required property var modelData
                Layout.fillWidth: true
                implicitHeight: 40
                radius: 14
                color: Cristal.tono(Cristal.texto, sobre.containsMouse ? 0.12 : v.modelData.activated ? 0.07 : 0)
                MouseArea {
                    id: sobre
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                    onClicked: m => m.button === Qt.MiddleButton ? v.modelData.close() : v.modelData.activate()
                }
                RowLayout {
                    anchors { fill: parent; leftMargin: 8; rightMargin: 4 }
                    spacing: 10
                    IconImage { implicitSize: 24; source: Quickshell.iconPath(AppSearch.guessIcon(v.modelData.appId), "image-missing") }
                    StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: v.modelData.title || v.modelData.appId; font.pixelSize: Appearance.font.pixelSize.small; color: Appearance.colors.colOnLayer0 }
                    RippleButton {
                        implicitWidth: 28; implicitHeight: 28; buttonRadius: 14
                        colBackground: "transparent"
                        onClicked: v.modelData.close()
                        contentItem: MaterialSymbol { horizontalAlignment: Text.AlignHCenter; text: "close"; iconSize: 16; color: Cristal.suave }
                    }
                }
            }
        }
    }
    // pendientes
    ColumnLayout {
        visible: root.cual === "pendientes"
        spacing: 2
        StyledText { visible: root.cola.length === 0; text: "Nada pendiente"; color: Cristal.suave }
        Repeater {
            model: root.cola.slice(0, 3)
            delegate: RowLayout {
                id: p
                required property var modelData
                Layout.fillWidth: true
                MaterialSymbol {
                    text: "radio_button_unchecked"; iconSize: 17; color: Appearance.colors.colPrimary
                    MouseArea { anchors { fill: parent; margins: -4 } cursorShape: Qt.PointingHandCursor; onClicked: LateralState.mandar(["hecho", p.modelData.id]) }
                }
                StyledText { Layout.fillWidth: true; elide: Text.ElideRight; text: p.modelData.texto; font.pixelSize: Appearance.font.pixelSize.small; color: Appearance.colors.colOnLayer0 }
            }
        }
    }

    Item {
        Layout.fillWidth: true
        Layout.fillHeight: true
        Linea { visible: root.cual === "cpu" && !hilos.visible; anchors.fill: parent; datos: visible ? ResourceUsage.cpuUsageHistory : [] }
        Palitos { id: hilos; visible: root.cual === "cpu" && (SistemaState.cpu.threads ?? []).length > 0; anchors.fill: parent; datos: visible ? SistemaState.cpu.threads.map(t => t.use / 100) : [] }
        Linea { visible: root.cual === "ram"; anchors.fill: parent; datos: visible ? ResourceUsage.memoryUsageHistory : [] }
        Linea { visible: root.cual === "red"; anchors.fill: parent; maximo: 0; datos: visible ? LateralState.hBajada : [] }
        Rectangle {
            readonly property real v: root.cual === "bateria" ? Battery.percentage : LateralState.discoUsado / LateralState.discoTotal
            visible: root.cual === "bateria" || root.cual === "disco"
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter }
            height: 8; radius: 4
            color: Cristal.tono(Cristal.texto, 0.12)
            Rectangle { height: 8; radius: 4; width: Math.max(8, parent.width * Math.min(1, parent.v)); color: Appearance.colors.colPrimary }
        }
        StyledSlider {
            id: deslizador
            visible: root.cual === "volumen" || root.cual === "brillo"
            anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter }
            configuration: StyledSlider.Configuration.S
            value: root.cual === "brillo" ? (LateralState.monitorBrillo?.brightness ?? 0) : Math.min(1, Audio.value)
            onMoved: if (root.cual === "brillo") LateralState.monitorBrillo?.setBrightness(value); else if (Audio.sink) Audio.sink.audio.volume = value
        }
        Boton { visible: root.cual === "recientes"; anchors { left: parent.left; bottom: parent.bottom } texto: "Ver todas"; onClicked: LateralState.hacer("recientes") }
        RowLayout {
            visible: root.cual === "foco"
            anchors { left: parent.left; verticalCenter: parent.verticalCenter }
            Boton { visible: !LateralState.foco; fuerte: true; texto: "25 min"; onClicked: LateralState.mandar(["foco", "25"]) }
            Boton { visible: !LateralState.foco; texto: "50 min"; onClicked: LateralState.mandar(["foco", "50"]) }
            Boton { visible: !!LateralState.foco; fuerte: true; texto: LateralState.foco?.pausado ? "Seguir" : "Pausa"; onClicked: LateralState.mandar([LateralState.foco?.pausado ? "foco-seguir" : "foco-pausa"]) }
            Boton { visible: !!LateralState.foco; texto: "Cortar"; onClicked: LateralState.mandar(["foco-cortar"]) }
        }
    }
}
