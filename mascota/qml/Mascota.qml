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

// La mascota (arañita o ajolote) cuelga de un hilo bajo el centro de la barra. Se columpia (física en Cuerda.qml: hilo elástico, cuerpo con inercia), te sigue con la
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
        else { dejarChisme(); trepar.stop(); subir.restart(); panelTocado = false; gracia.restart() }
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
    implicitHeight: largoHilo + altoAxo + 200
    mask: Region {
        item: zona
        Region { item: globo.visible ? globo : null }
    }

    // ---------- física (Cuerda.qml) ----------
    property real bajada: 0            // 0 = guardado arriba (panel abierto), 1 = colgando
    property real trepa: 1             // la arañita recoge su hilo
    property bool arrastrando: false
    property real metaX: NaN           // a dónde la jala el mouse
    property real metaY: NaN
    readonly property real panza: altoAxo * 0.45      // de la anilla al centro del cuerpo
    readonly property real subida: -(largoHilo + altoAxo + 40) * (1 - bajada)

    Cuerda {
        id: cuerda
        largo: win.largoHilo * win.trepa
        aire: Modo.optimizado ? 1.6 : 0.75
        onLargoChanged: despertar()
    }
    FrameAnimation {                   // quieta: no se calcula nada
        running: win.visible && win.bajada > 0 && (win.arrastrando || !cuerda.quieta)
        onTriggered: cuerda.avanzar(frameTime, win.metaX, win.metaY)
    }
    function empujar(v) { if (a.columpio !== false) cuerda.empujar(v * 420, 0, v * 2) }
    Timer {                                  // brisa: de vez en cuando se mece solo
        interval: 9000 + Math.random() * 7000
        running: win.visible && !Modo.optimizado && win.a.columpio !== false && !win.open && MascotaState.animo !== "dormido"
        repeat: true
        onTriggered: { interval = (9000 + Math.random() * 7000) / (MascotaState.personalidad === "jugueton" ? 2 : 1); cuerda.soplar((Math.random() < 0.5 ? -1 : 1) * (140 + Math.random() * 260)) }
    }
    SequentialAnimation {                   // se deja caer y rebota en su hilo
        id: bajar
        PauseAnimation { duration: 120 }
        ScriptAction { script: { subir.stop(); cuerda.soltarDesde(Math.random() < 0.5 ? -5 : 5, 2); win.bajada = 1 } }
    }
    NumberAnimation { id: subir; target: win; property: "bajada"; to: 0; duration: 260; easing.type: Easing.InCubic }
    // La arañita a veces trepa un poco por su hilo y vuelve a bajar
    SequentialAnimation {
        id: trepar
        NumberAnimation { target: win; property: "trepa"; to: 0.4; duration: 1100; easing.type: Easing.InOutSine }
        PauseAnimation { duration: 700 }
        NumberAnimation { target: win; property: "trepa"; to: 1; duration: 260; easing.type: Easing.InQuad }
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

    // ---------- a veces, en vez de colgar, se sube y se asoma por las orillas a chismosear ----------
    readonly property bool puedeChismear: visible && !open && !arrastrando && !toque.containsMouse && MascotaState.globo === ""
                                          && !["dormido", "concentrado"].includes(MascotaState.animo)
    property int asomadas: 0
    property string ultimoBorde: ""
    function chismear() { if (asomadas > 0 || !puedeChismear) return; asomadas = 1 + Math.floor(Math.random() * 3); bajar.stop(); trepar.stop(); subir.restart(); otra.interval = 500; otra.restart() }
    function asomarOtra() {
        const b = ["izquierda", "derecha", "abajo"].filter(x => x !== ultimoBorde && !(x === "abajo" && Config.options.bar.bottom))
        ultimoBorde = b[Math.floor(Math.random() * b.length)]
        // lejos de la barra; a la derecha, arriba del dock; abajo, a los lados del centro
        const r = Math.random()
        asomo.asomar(ultimoBorde, ultimoBorde === "derecha" ? 0.1 + r * 0.1 : ultimoBorde === "izquierda" ? 0.15 + r * 0.55 : r < 0.5 ? 0.12 + r * 0.4 : 0.48 + r * 0.4)
    }
    function dejarChisme() { if (asomadas === 0) return; asomadas = 0; otra.stop(); asomo.quitar(); if (!open) bajar.restart() }
    Timer { id: otra; onTriggered: win.asomarOtra() }
    Timer {
        readonly property var lapso: ({ poco: [15, 30], normal: [5, 12], mucho: [1, 3] })[win.a.chisme] ?? null      // minutos
        function sortear() { if (lapso) interval = (lapso[0] + Math.random() * (lapso[1] - lapso[0])) * (MascotaState.personalidad === "chismoso" ? 36000 : 60000) }
        onLapsoChanged: sortear()
        Component.onCompleted: sortear()
        interval: 300000
        running: lapso !== null
        repeat: true
        onTriggered: { sortear(); win.chismear() }
    }
    MascotaAsomo {
        id: asomo
        ancho: win.anchoAxo * 1.1
        onTermino: { if (--win.asomadas > 0) { otra.interval = 500 + Math.random() * 1300; otra.restart() } else bajar.restart() }
    }
    onCoveredChanged: if (covered) dejarChisme()       // pantalla completa o bloqueada: no molesta

    // saltos al festejar
    SequentialAnimation {
        id: brinco
        loops: 4
        ScriptAction { script: cuerda.empujar(0, -330, Math.random() < 0.5 ? -5 : 5) }
        PauseAnimation { duration: 420 }
    }
    Connections {
        target: MascotaState
        function onAnimoChanged() {
            if (MascotaState.animo === "festeja") brinco.restart()
            else if (MascotaState.animo === "sorpresa") cuerda.empujar(0, -220, 3)
        }
    }

    // Centro del ajolote en la ventana
    readonly property real cx: width / 2 + cuerda.x + Math.sin(cuerda.giro) * panza
    readonly property real cy: cuerda.y + Math.cos(cuerda.giro) * panza + subida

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
        x: win.width / 2; y: win.subida
        opacity: Math.min(1, win.bajada * 1.6)

        // hilo: cadenita de bolitas o hilo liso; sigue los puntos de la cuerda, así que se curva cuando se afloja
        Shape {
            visible: MascotaState.tipoHilo === "hilo"
            preferredRendererType: Shape.CurveRenderer
            ShapePath {
                strokeColor: Qt.rgba(Appearance.colors.colOnLayer0.r, Appearance.colors.colOnLayer0.g, Appearance.colors.colOnLayer0.b, 0.55)
                strokeWidth: 1.6
                fillColor: "transparent"
                joinStyle: ShapePath.RoundJoin
                PathPolyline { path: MascotaState.tipoHilo === "hilo" ? cuerda.hilo.map(p => Qt.point(p[0], p[1])) : [] }
            }
        }
        Repeater {
            id: bolitas
            readonly property int cuantas: MascotaState.tipoHilo === "cadena" ? Math.max(2, Math.floor(win.largoHilo / 7)) : 0
            model: cuantas
            delegate: Rectangle {
                required property int index
                readonly property real t: index / bolitas.cuantas * 8
                readonly property var p: cuerda.hilo[Math.floor(t)] ?? [0, 0]
                readonly property var q: cuerda.hilo[Math.floor(t) + 1] ?? p
                x: p[0] + (q[0] - p[0]) * (t % 1) - 2.2
                y: p[1] + (q[1] - p[1]) * (t % 1)
                width: 4.4; height: 4.4; radius: 2.2
                color: Qt.rgba(Appearance.colors.colOnLayer0.r, Appearance.colors.colOnLayer0.g, Appearance.colors.colOnLayer0.b, 0.6)
            }
        }

        Item {                                             // gira y se estira colgado de la anilla
            id: cuerpo
            x: cuerda.x; y: cuerda.y - 2 * win.escala
            rotation: -cuerda.giro * 180 / Math.PI         // en QML girar en positivo lleva lo de abajo a la izquierda
            transformOrigin: Item.TopLeft

            Ajolote {
                id: axo
                x: -width / 2
                width: win.anchoAxo
                height: win.altoAxo
                transform: Scale { origin.x: axo.width / 2; xScale: 1 - cuerda.estira * 0.8; yScale: 1 + cuerda.estira }
                animo: win.arrastrando && Math.abs(cuerda.giro) > 0.9 ? "mareado" : MascotaState.animo
                accesorio: MascotaState.accesorio
                mirada: win.mirada
                personaje: MascotaState.personaje
                mece: cuerda.mece
                cae: cuerda.cae
                ojos: MascotaState.ojos
                contorno: win.a.contorno
                animado: !Modo.optimizado
                cuerpo: MascotaState.colorCuerpo
                branquias: MascotaState.colorBranquias
                mejillas: MascotaState.colorMejillas
                colorOjos: MascotaState.colorOjos
            }
        }

        // tiempo de foco bajo la mascota
        Rectangle {
            visible: MascotaState.foco !== null && win.bajada > 0.9
            x: cuerda.x + Math.sin(cuerda.giro) * (win.altoAxo + 16) - width / 2
            y: cuerda.y + Math.cos(cuerda.giro) * (win.altoAxo + 16) - height / 2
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
            property real inicioY: 0
            property real agarreX: 0
            property real agarreY: 0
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
                    if (Math.hypot(p.x - inicioX, p.y - inicioY) > 6) movido = true
                    if (movido) {
                        win.arrastrando = true
                        abrirTrasPasar.stop()
                        // el hilo es elástico: da de sí cada vez menos entre más lo jalas
                        const x = p.x - win.width / 2 - agarreX, y = p.y - agarreY, r = Math.max(1, Math.hypot(x, y)), l = cuerda.largo
                        const tope = r > l ? l + 130 * (1 - Math.exp(-(r - l) / 130)) : r
                        win.metaX = x / r * tope; win.metaY = y / r * tope
                    }
                } else win.mirarA(p.x, p.y)
            }
            function soltar() {
                if (!win.arrastrando) return
                win.arrastrando = false; win.metaX = NaN; win.metaY = NaN
                cuerda.despertar()
                if (Math.hypot(cuerda.e.vx, cuerda.e.vy) > 700 || Math.hypot(cuerda.x, cuerda.y) > cuerda.largo * 2) MascotaState.sentir("mareado", 2200)
            }
            onPressed: mouse => {
                const p = mapToItem(win.contentItem, mouse.x, mouse.y)
                inicioX = p.x; inicioY = p.y; movido = false
                agarreX = p.x - win.width / 2 - cuerda.x; agarreY = p.y - cuerda.y
            }
            onReleased: soltar()
            onCanceled: soltar()
            onClicked: {
                if (movido) return
                toques++
                cuentaToques.restart()
                if (toques >= 5) { MascotaState.sentir("enojado", 2500); MascotaState.decirGlobo("¡Ya, ya!", 2500); MascotaState.vivir("rasgo", "grunon"); toques = 0; return }
                win.fijo = true
                win.open = true
            }
            onDoubleClicked: { MascotaState.sentir("enamorado", 3000); MascotaState.acariciar(); cuerda.empujar(0, -300, 4) }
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
        function asomar(): void { win.chismear() }
    }
}
