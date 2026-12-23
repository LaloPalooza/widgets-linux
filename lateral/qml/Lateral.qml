pragma ComponentBehavior: Bound

import qs
import qs.services
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.sistema
import qs.modules.ii.lateral
import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland

// Dock pegado a la orilla derecha: anillos con icono; al pasar el mouse (o con clic) sale una lengua líquida con el detalle.
// «Se asoma»: visible con el escritorio libre y, con ventanas, al llevar el mouse a la orilla. «Fijo»: aparta su espacio.
PanelWindow {
    id: win

    readonly property real ancho: 54
    readonly property real paso: 58
    readonly property real curva: 16
    readonly property real lengua: 236
    readonly property real altoLengua: panelAjustes ? Math.min(ajustes.implicitHeight + 36, height - 140) : abierta === "recientes" || (abierta === "" && detalle.cual === "recientes") ? 92 + 42 * Math.max(1, Math.min(6, LateralState.ventanas.length)) : 142
    readonly property var lista: LateralState.puestas
    readonly property real total: paso * lista.length + curva * 2 + 10
    readonly property real y0: Math.max(10, Math.round((height - total - 46) / 2))

    property string abierta: ""
    property bool fijado: false              // chincheta
    property bool panelAjustes: false
    readonly property bool sale: abierta !== "" || panelAjustes
    readonly property bool dentro: zona.hovered || detalle.busy || ajustes.busy
    readonly property var monitor: Hyprland.monitorFor(screen)
    readonly property var ventanas: monitor?.activeWorkspace?.toplevels.values ?? []
    readonly property bool tapado: GlobalStates.screenLocked || ventanas.some(t => t.wayland?.fullscreen)
    readonly property bool asomado: LateralState.fijo || ventanas.length === 0 || sale || fijado || asoma
    property bool asoma: false
    onDentroChanged: { if (dentro) { asoma = true; cerrar.stop() } else cerrar.restart() }
    onAbiertaChanged: if (abierta !== "") detalle.cual = abierta
    Timer {
        id: cerrar
        interval: 550
        onTriggered: { if (win.dentro) return; if (!win.fijado) win.abierta = ""; win.panelAjustes = false; win.asoma = false }
    }

    screen: Quickshell.screens[0]
    visible: LateralState.ver && !tapado
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "quickshell:lalo-lateral"
    WlrLayershell.layer: WlrLayer.Top
    anchors { right: true; top: true; bottom: true }
    implicitWidth: ancho + lengua + 8
    mask: Region {
        Region { item: win.asomado ? cuerpo : orilla }
        Region { item: win.asomado ? engrane : null }
        Region { item: win.sale ? bolsa : null }
    }

    // Fijo: una franja invisible aparta el espacio. Nace después de la barra; si no, la barra saldría recortada
    property bool yaHayBarra: false
    Timer { interval: 2500; running: true; onTriggered: win.yaHayBarra = true }
    LazyLoader {
        active: win.yaHayBarra && LateralState.fijo && LateralState.ver
        component: PanelWindow {
            screen: win.screen
            anchors { right: true; top: true; bottom: true }
            implicitWidth: win.ancho + 4
            exclusiveZone: implicitWidth
            color: "transparent"
            mask: Region { }
            WlrLayershell.layer: WlrLayer.Top
            WlrLayershell.namespace: "quickshell:lalo-lateral-espacio"
        }
    }

    Component.onCompleted: Secciones.agregar({ id: "lateral", titulo: "Dock de la derecha", simbolo: "dock_to_left",
                                               url: Qt.resolvedUrl("LateralAjustes.qml"), orden: 26 })

    // 0 = escondido, 1 = a la vista
    property real vista: asomado ? 1 : 0
    Behavior on vista { NumberAnimation { duration: Modo.optimizado ? 160 : 320; easing.type: Easing.OutCubic } }
    property real sacada: sale ? 1 : 0       // cuánto salió la lengua
    Behavior on sacada { NumberAnimation { duration: Modo.optimizado ? 170 : 420; easing.type: Easing.BezierSpline; easing.bezierCurve: win.sale ? [0.3, 1.15, 0.35, 1, 1, 1] : [0.4, 0, 0.6, 1, 1, 1] } }
    readonly property int cual: lista.findIndex(h => h.id === abierta)
    readonly property real metaY: {
        const c = panelAjustes ? total + 26 : curva + 5 + paso * (Math.max(0, cual) + 0.5)
        return Math.max(curva + 14, Math.min(Math.max(curva + 14, total - altoLengua - curva - 14), c - altoLengua / 2))
    }
    property real lenguaY: metaY
    Behavior on lenguaY { enabled: win.sacada > 0.2; NumberAnimation { duration: Modo.optimizado ? 140 : 300; easing.type: Easing.OutCubic } }
    property real lenguaH: altoLengua
    Behavior on lenguaH { enabled: win.sacada > 0.2; NumberAnimation { duration: Modo.optimizado ? 140 : 260; easing.type: Easing.OutCubic } }

    // Orilla sensible con una rayita para saber dónde está
    Item {
        id: orilla
        width: 5; height: win.total
        x: win.width - width; y: win.y0
        Rectangle { anchors { right: parent.right; verticalCenter: parent.verticalCenter } width: 3; height: 64; radius: 2; color: Appearance.colors.colPrimary; opacity: 0.55 * (1 - win.vista) }
    }

    Item {
        id: todo
        width: win.width; height: Math.max(win.total, win.lenguaH + 60) + 50
        x: (1 - win.vista) * (win.ancho + 12); y: win.y0
        opacity: Math.min(1, win.vista * 2)
        HoverHandler { id: zona }

        // Silueta: el cuerpo es cóncavo donde toca la orilla y la lengua se le une con curvas
        readonly property string silueta: {
            const w = width, h = Math.max(win.total, win.sacada > 0.02 ? win.lenguaH + 2 * win.curva + 28 : 0), c = win.curva, x = w - win.ancho, r = 24
            let d = `M${w} 0Q${w} ${c} ${w - c} ${c}L${x + r} ${c}Q${x} ${c} ${x} ${c + r}`
            const s = win.lengua * Math.max(0, win.sacada)
            if (s > 2) {
                const a = win.lenguaY, b = a + win.lenguaH, iz = x - s, k = Math.min(c, s / 2), q = Math.min(24, s / 2)
                d += `L${x} ${Math.max(c + r, a - k)}Q${x} ${a} ${x - k} ${a}L${iz + q} ${a}Q${iz} ${a} ${iz} ${a + q}L${iz} ${b - q}Q${iz} ${b} ${iz + q} ${b}L${x - k} ${b}Q${x} ${b} ${x} ${Math.min(h - c - r, b + k)}`
            }
            return d + `L${x} ${h - c - r}Q${x} ${h - c} ${x + r} ${h - c}L${w - c} ${h - c}Q${w} ${h - c} ${w} ${h}Z`
        }
        Image {
            id: vidrio
            visible: false
            source: Modo.optimizado ? Desenfoque.ruta : ""
            width: win.screen?.width ?? 1920; height: win.screen?.height ?? 1080
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
        }
        Shape {
            anchors.fill: parent
            visible: Modo.optimizado && Desenfoque.ruta !== "" && vidrio.status === Image.Ready
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeWidth: 0; strokeColor: "transparent"
                fillItem: vidrio
                fillTransform: Qt.matrix4x4(1, 0, 0, win.width - vidrio.width, 0, 1, 0, win.height - vidrio.height - win.y0, 0, 0, 1, 0, 0, 0, 0, 1)
                PathSvg { path: todo.silueta }
            }
        }
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            ShapePath { strokeWidth: 1; strokeColor: Cristal.borde; fillColor: Cristal.fondo; PathSvg { path: todo.silueta } }
        }

        // herramientas
        Item {
            id: cuerpo
            x: todo.width - width; width: win.ancho; height: win.total
            Column {
                y: win.curva + 5
                Repeater {
                    model: win.lista.map(h => h.id)
                    delegate: MouseArea {
                        id: he
                        required property string modelData
                        readonly property var h: LateralState.todas.find(t => t.id === modelData) ?? ({})
                        readonly property var d: LateralState.dato(modelData)
                        readonly property bool activa: win.abierta === modelData && !win.panelAjustes
                        readonly property color tono: d[2] ? Appearance.colors.colError : Appearance.colors.colPrimary
                        width: win.ancho; height: win.paso
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onEntered: if (!win.fijado) espera.restart()
                        onExited: espera.stop()
                        Timer { id: espera; interval: 160; onTriggered: if (!win.panelAjustes) win.abierta = he.h.directa ? "" : he.modelData }
                        onClicked: {
                            espera.stop(); win.panelAjustes = false
                            if (h.directa || modelData === "recientes") { win.abierta = ""; LateralState.hacer(modelData) } else win.abierta = modelData
                        }
                        onWheel: w => {
                            const p = w.angleDelta.y > 0 ? 0.03 : -0.03
                            if (modelData === "volumen" && Audio.sink) Audio.sink.audio.volume = Math.max(0, Math.min(1, Audio.value + p))
                            else if (modelData === "brillo") LateralState.monitorBrillo?.setBrightness(Math.max(0.01, Math.min(1, LateralState.monitorBrillo.brightness + p)))
                        }
                        Column {
                            anchors.centerIn: parent
                            spacing: 2
                            Item {
                                anchors.horizontalCenter: parent.horizontalCenter
                                width: 36; height: 36
                                Rectangle { anchors.fill: parent; radius: 18; color: he.activa ? Qt.rgba(he.tono.r, he.tono.g, he.tono.b, 0.22) : Cristal.tono(Cristal.texto, he.d[0] < 0 || he.containsMouse ? 0.09 : 0) }
                                Anillo { visible: he.d[0] >= 0; anchors.fill: parent; thickness: 3.5; value: Math.max(0, he.d[0]); color: he.tono; pista: Cristal.tono(Cristal.texto, 0.15) }
                                MaterialSymbol { anchors.centerIn: parent; text: he.h.simbolo ?? ""; iconSize: 18; fill: he.activa ? 1 : 0; color: he.activa ? he.tono : Appearance.colors.colOnLayer0 }
                            }
                            StyledText { anchors.horizontalCenter: parent.horizontalCenter; visible: text !== ""; text: he.d[1]; font.pixelSize: 11; color: he.d[2] ? Appearance.colors.colError : Appearance.colors.colOnLayer0; opacity: 0.8 }
                        }
                    }
                }
            }
        }

        // lengua
        Item {
            id: bolsa
            x: todo.width - win.ancho - win.lengua; y: win.lenguaY
            width: win.lengua; height: win.lenguaH
            visible: win.sacada > 0.05
            opacity: Math.max(0, Math.min(1, (win.sacada - 0.45) * 2))
            clip: true
            LateralDetalle {
                id: detalle
                visible: !win.panelAjustes
                anchors { fill: parent; leftMargin: 16; rightMargin: 10; topMargin: 12; bottomMargin: 14 }
                viva: win.abierta !== "" && !win.panelAjustes
                fija: win.fijado
                onAlternarFija: win.fijado = !win.fijado
            }
            Flickable {
                visible: win.panelAjustes
                anchors { fill: parent; leftMargin: 14; rightMargin: 8; topMargin: 16; bottomMargin: 16 }
                contentHeight: ajustes.implicitHeight
                boundsBehavior: Flickable.StopAtBounds
                interactive: !ajustes.busy
                clip: true
                LateralAjustes { id: ajustes; width: parent.width }
            }
        }

        // engrane aparte, colgando debajo
        Rectangle {
            id: engrane
            x: todo.width - width - 8; y: Math.max(win.total, win.sacada > 0.02 ? win.lenguaH + 2 * win.curva + 28 : 0) + 4
            width: 38; height: 38; radius: 19
            color: Cristal.fondo
            border { width: 1; color: Cristal.borde }
            MaterialSymbol { anchors.centerIn: parent; text: "tune"; iconSize: 18; fill: win.panelAjustes ? 1 : 0; color: win.panelAjustes || boton.containsMouse ? Appearance.colors.colPrimary : Appearance.colors.colOnLayer0 }
            MouseArea { id: boton; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: { win.fijado = false; win.abierta = ""; win.panelAjustes = !win.panelAjustes } }
        }
    }

    IpcHandler {                             // qs -c ii ipc call lateral abrir ram
        target: "lateral"
        function abrir(id: string): void { win.panelAjustes = false; win.abierta = id; win.fijado = true }
        function ajustes(): void { win.abierta = ""; win.panelAjustes = true }
        function cerrar(): void { win.fijado = false; win.abierta = ""; win.panelAjustes = false }
    }
}
