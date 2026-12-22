pragma ComponentBehavior: Bound

import qs
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.mascota
import QtQuick
import QtQuick.Shapes
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland

// La mascota (arañita o ajolote) cuelga de un hilo bajo el centro de la barra. Se columpia (física de péndulo), te sigue con la
// mirada y al pasar el mouse (o con clic) gotea su panel desde la barra y el ajolote se sube a él.
PanelWindow {
    id: win

    readonly property var a: MascotaState.ajustes
    readonly property real escala: Math.max(0.6, Math.min(1.6, a.tamano || 1))
    readonly property real anchoAxo: 96 * escala
    readonly property real altoAxo: anchoAxo * 104 / 120
    readonly property real largoHilo: MascotaState.tipoHilo === "ninguno" ? 14 : Math.max(20, Math.min(220, a.hilo || 70))
    readonly property real edge: Config.options.bar.cornerStyle === 1
        ? Appearance.sizes.barHeight - Appearance.sizes.hyprlandGapsOut
        : Appearance.sizes.baseBarHeight
    property bool open: false
    property bool fijo: false
    onOpenChanged: {
        MascotaState.panelAbierto = open
        if (!open) { fijo = false; bajar.restart() }
        else { trepar.stop(); subir.restart(); panelTocado = false; gracia.restart() }
    }

    readonly property bool covered: GlobalStates.screenLocked
        || (Hyprland.monitorFor(screen)?.activeWorkspace?.toplevels.values.some(t => t.wayland?.fullscreen) ?? false)

    screen: Quickshell.screens[0]
    visible: !covered
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "quickshell:lalo-mascota"
    WlrLayershell.layer: WlrLayer.Top
    anchors { top: !Config.options.bar.bottom; bottom: Config.options.bar.bottom; left: true; right: true }
    margins { top: Config.options.bar.bottom ? 0 : edge; bottom: 0 }
    implicitHeight: largoHilo + altoAxo + 140
    mask: Region {
        item: zona
        Region { item: globo.visible ? globo : null }
    }

    // ---------- péndulo ----------
    property real angulo: 0            // radianes
    property real vel: 0
    property real bajada: 0            // 0 = guardado arriba (panel abierto), 1 = colgando
    property bool arrastrando: false
    readonly property real largo: (largoHilo + altoAxo * 0.45) * bajada
    readonly property real amort: Modo.optimizado ? 2.6 : 1.5

    FrameAnimation {
        running: win.visible && (win.arrastrando || Math.abs(win.angulo) > 0.003 || Math.abs(win.vel) > 0.003)
        onTriggered: {
            if (win.arrastrando) return
            const dt = Math.min(0.05, frameTime)
            const L = Math.max(60, win.largo)
            const acc = -(2600 / L) * Math.sin(win.angulo) - win.amort * win.vel
            win.vel += acc * dt
            win.angulo = Math.max(-1.2, Math.min(1.2, win.angulo + win.vel * dt))
            if (Math.abs(win.angulo) <= 0.003 && Math.abs(win.vel) <= 0.003) { win.angulo = 0; win.vel = 0 }
        }
    }
    function empujar(v) { if (a.columpio !== false) vel += v }
    Timer {                                  // brisa: de vez en cuando se mece solo
        interval: 9000 + Math.random() * 7000
        running: win.visible && !Modo.optimizado && win.a.columpio !== false && !win.open && MascotaState.animo !== "dormido"
        repeat: true
        onTriggered: { interval = 9000 + Math.random() * 7000; win.empujar((Math.random() - 0.5) * 0.5) }
    }
    NumberAnimation {
        id: bajar
        target: win; property: "bajada"; to: 1; duration: 900; easing.type: Easing.OutBack; easing.overshoot: 1.6
        onStarted: win.empujar((Math.random() > 0.5 ? 1 : -1) * 0.9)
    }
    NumberAnimation { id: subir; target: win; property: "bajada"; to: 0; duration: 260; easing.type: Easing.InCubic }
    // La arañita a veces trepa un poco por su hilo y vuelve a bajar
    SequentialAnimation {
        id: trepar
        NumberAnimation { target: win; property: "bajada"; to: 0.62; duration: 1100; easing.type: Easing.InOutSine }
        PauseAnimation { duration: 700 }
        NumberAnimation { target: win; property: "bajada"; to: 1; duration: 1300; easing.type: Easing.OutBack }
    }
    Timer {
        interval: 38000 + Math.random() * 30000
        running: win.visible && MascotaState.arana && !Modo.optimizado && win.a.columpio !== false && !win.open
                 && !win.arrastrando && !toque.containsMouse && MascotaState.animo !== "dormido"
        repeat: true
        onTriggered: { interval = 38000 + Math.random() * 30000; trepar.restart() }
    }
    Component.onCompleted: {
        bajar.start()
        Secciones.agregar({ id: "mascota", titulo: "Mascota (arañita o ajolote)", simbolo: "pets",
                            url: Qt.resolvedUrl("MascotaAjustes.qml"), orden: 28 })
    }

    // salto al festejar
    property real salto: 0
    SequentialAnimation {
        id: brinco
        loops: 2
        NumberAnimation { target: win; property: "salto"; to: -18; duration: 180; easing.type: Easing.OutQuad }
        NumberAnimation { target: win; property: "salto"; to: 0; duration: 220; easing.type: Easing.OutBounce }
    }
    Connections {
        target: MascotaState
        function onAnimoChanged() {
            if (MascotaState.animo === "festeja") brinco.restart()
            else if (MascotaState.animo === "sorpresa") win.empujar(0.7)
        }
    }

    // Centro del ajolote en la ventana
    readonly property real cx: width / 2 + Math.sin(angulo) * largo
    readonly property real cy: Math.cos(angulo) * largo + salto

    // ---------- mirada ----------
    property point mirada: Qt.point(0, 0)
    function mirarA(x, y) {                  // coordenadas de la ventana
        const dx = x - cx, dy = y - cy
        const d = Math.max(1, Math.hypot(dx, dy))
        const f = Math.min(1, d / 160)
        mirada = Qt.point(dx / d * f, dy / d * f)
    }
    // En Hyprland: posición del cursor por su socket (sin abrir procesos)
    readonly property string firma: Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE") ?? ""
    property real cursorX: NaN
    property real cursorY: NaN
    Socket {
        id: hypr
        path: win.firma ? (Quickshell.env("XDG_RUNTIME_DIR") + "/hypr/" + win.firma + "/.socket.sock") : ""
        onConnectedChanged: if (connected) { write("j/cursorpos"); flush() }
        parser: SplitParser {
            onRead: linea => {
                const x = linea.match(/"x":\s*(-?\d+)/), y = linea.match(/"y":\s*(-?\d+)/)
                if (x) win.cursorX = Number(x[1])
                if (y) {
                    win.cursorY = Number(y[1])
                    if (!toque.containsMouse) win.mirarA(win.cursorX - (win.screen?.x ?? 0),
                                                         win.cursorY - (win.screen?.y ?? 0) - win.margins.top)
                }
            }
        }
    }
    Timer {
        interval: Modo.optimizado ? 330 : 120
        running: win.firma !== "" && win.visible && !win.open && win.a.seguirMouse !== false
                 && MascotaState.animo !== "dormido" && !toque.containsMouse
        repeat: true
        onTriggered: { hypr.connected = false; hypr.connected = true }
    }
    Timer {                                  // sin Hyprland (o sin seguir el mouse): voltea a ver cosas
        interval: 2600
        running: win.visible && !toque.containsMouse && (win.firma === "" || win.a.seguirMouse === false)
        repeat: true
        onTriggered: win.mirada = Math.random() < 0.4 ? Qt.point(0, 0.3) : Qt.point(Math.random() * 2 - 1, Math.random() * 1.4 - 0.4)
    }

    // ---------- dibujo ----------
    Item {                                   // ancla del panel: centro de la barra
        id: ancla
        x: win.width / 2; y: 0; width: 1; height: 1
    }

    Item {
        id: pivote
        x: win.width / 2; y: 0
        rotation: -win.angulo * 180 / Math.PI             // en QML girar en positivo lleva lo de abajo a la izquierda
        opacity: Math.min(1, win.bajada * 1.6)

        // hilo: cadenita de bolitas o hilo liso
        Shape {
            visible: MascotaState.tipoHilo === "hilo"
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: Qt.rgba(Appearance.colors.colOnLayer0.r, Appearance.colors.colOnLayer0.g, Appearance.colors.colOnLayer0.b, 0.55)
                strokeWidth: 1.6
                startX: 0; startY: 0
                PathLine { x: 0; y: win.largoHilo * win.bajada + 4 }
            }
        }
        Repeater {
            model: MascotaState.tipoHilo === "cadena" ? Math.max(0, Math.floor(win.largoHilo * win.bajada / 7)) : 0
            delegate: Rectangle {
                required property int index
                x: -2.2; y: index * 7
                width: 4.4; height: 4.4; radius: 2.2
                color: Qt.rgba(Appearance.colors.colOnLayer0.r, Appearance.colors.colOnLayer0.g, Appearance.colors.colOnLayer0.b, 0.6)
            }
        }

        Ajolote {
            id: axo
            x: -width / 2
            y: win.largoHilo * win.bajada - 2 * win.escala + win.salto
            width: win.anchoAxo
            height: win.altoAxo
            rotation: win.angulo * 180 / Math.PI * 0.35      // la cabeza se queda un poco atrás al mecerse
            transformOrigin: Item.Top
            animo: win.arrastrando && Math.abs(win.angulo) > 0.7 ? "mareado" : MascotaState.animo
            accesorio: MascotaState.accesorio
            mirada: win.mirada
            personaje: MascotaState.personaje
            mece: Math.max(-1, Math.min(1, win.vel * 0.22))
            ojos: MascotaState.ojos
            contorno: win.a.contorno
            animado: !Modo.optimizado
            cuerpo: MascotaState.colorCuerpo
            branquias: MascotaState.colorBranquias
            mejillas: MascotaState.colorMejillas
            colorOjos: MascotaState.colorOjos
        }

        // tiempo de foco bajo el ajolote
        Rectangle {
            visible: MascotaState.foco !== null && win.bajada > 0.9
            x: -width / 2
            y: axo.y + axo.height + 4
            rotation: win.angulo * 180 / Math.PI
            width: tiempo.implicitWidth + 16; height: 22; radius: 11
            color: Cristal.fondo
            border.width: 1; border.color: Cristal.borde
            StyledText {
                id: tiempo
                anchors.centerIn: parent
                text: (MascotaState.foco?.pausado ? "Pausa " : "") + MascotaState.textoFoco
                font.pixelSize: Appearance.font.pixelSize.smaller
                font.family: Appearance.font.family.numbers ?? Appearance.font.family.main
                color: MascotaState.descanso ? Appearance.colors.colSubtext : Appearance.m3colors.m3primary
            }
        }
    }

    // Zona que recibe el mouse: sigue al ajolote mientras se mece
    Item {
        id: zona
        x: win.cx - width / 2
        y: win.cy - win.altoAxo * 0.45
        width: win.bajada > 0.5 ? win.anchoAxo : 0
        height: win.bajada > 0.5 ? win.altoAxo : 0

        MouseArea {
            id: toque
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: win.arrastrando ? Qt.ClosedHandCursor : Qt.PointingHandCursor
            property real inicioX: 0
            property bool movido: false
            property int toques: 0
            onEntered: {
                win.empujar(mouseX < width / 2 ? -0.35 : 0.35)
                if (MascotaState.animo === "dormido") MascotaState.sentir("sorpresa", 2500)   // lo despiertas
                if (win.a.abrirAlPasar !== false) abrirTrasPasar.restart()
            }
            onExited: abrirTrasPasar.stop()
            onPositionChanged: mouse => {
                const p = mapToItem(win.contentItem, mouse.x, mouse.y)
                if (pressed) {
                    if (Math.abs(p.x - inicioX) > 6) movido = true
                    if (movido) {
                        win.arrastrando = true
                        abrirTrasPasar.stop()
                        const nuevo = Math.max(-1.1, Math.min(1.1, Math.atan2(p.x - win.width / 2, Math.max(20, p.y))))
                        win.vel = (nuevo - win.angulo) * 30
                        win.angulo = nuevo
                    }
                } else win.mirarA(p.x, p.y)
            }
            onPressed: mouse => { inicioX = mapToItem(win.contentItem, mouse.x, mouse.y).x; movido = false }
            onReleased: {
                if (win.arrastrando) {
                    win.arrastrando = false
                    if (Math.abs(win.angulo) > 0.7) { MascotaState.sentir("mareado", 2200) }
                    return
                }
            }
            onClicked: {
                if (movido) return
                toques++
                cuentaToques.restart()
                if (toques >= 5) { MascotaState.sentir("enojado", 2500); MascotaState.decirGlobo("¡Ya, ya!", 2500); toques = 0; return }
                win.fijo = true
                win.open = true
            }
            onDoubleClicked: { MascotaState.sentir("enamorado", 3000) }
            Timer { id: cuentaToques; interval: 1500; onTriggered: toque.toques = 0 }
        }
    }
    Timer { id: abrirTrasPasar; interval: 450; onTriggered: win.open = true }
    // Al abrirse, el panel aparece bajo un cursor quieto: el compositor no avisa que el mouse «entró» hasta que se
    // mueve. Por eso no se cierra solo hasta que el mouse lo toca por primera vez (o pasan 4 s sin tocarlo).
    property bool panelTocado: false
    Connections {
        target: panel
        function onHoveredChanged() { if (panel.hovered) win.panelTocado = true }
    }
    Timer { id: gracia; interval: 4000 }
    Timer {
        interval: 400
        running: win.open && !win.fijo && !toque.containsMouse && !panel.hovered && !panel.busy
                 && (win.panelTocado || !gracia.running)
        onTriggered: win.open = false
    }

    // Globo de diálogo junto al ajolote
    Rectangle {
        id: globo
        visible: MascotaState.globo !== "" && !win.open && win.bajada > 0.9
        readonly property bool izquierda: win.cx > win.width - 360
        x: izquierda ? win.cx - win.anchoAxo / 2 - width - 6 : win.cx + win.anchoAxo / 2 + 6
        y: Math.max(4, win.cy - win.altoAxo * 0.35)
        width: Math.min(300, texto.implicitWidth + 24)
        height: texto.implicitHeight + 16
        radius: 14
        topLeftRadius: izquierda ? 14 : 4
        topRightRadius: izquierda ? 4 : 14
        color: Cristal.fondo
        border.width: 1
        border.color: Cristal.borde
        Vidrio { z: -1; anchors.fill: parent; radius: parent.radius }
        StyledText {
            id: texto
            anchors.centerIn: parent
            width: Math.min(276, implicitWidth)
            wrapMode: Text.Wrap
            text: MascotaState.globo
            color: Appearance.colors.colOnLayer0
        }
        MouseArea { anchors.fill: parent; onClicked: MascotaState.globo = "" }
    }

    LiquidPopup {
        id: panel
        open: win.open
        cerrarFuera: win.fijo
        onClicFuera: win.open = false
        anchorItem: ancla
        ns: "quickshell:lalo-mascota-panel"
        teclado: WlrKeyboardFocus.OnDemand
        content: Component { MascotaPanel { onCerrar: win.open = false } }
    }

    IpcHandler {                    // qs -c ii ipc call mascotapanel toggle
        target: "mascotapanel"
        function toggle(): void { win.fijo = !win.open; win.open = !win.open }
        function abrir(): void { win.fijo = true; win.open = true }
        function cerrar(): void { win.open = false }
    }
}
