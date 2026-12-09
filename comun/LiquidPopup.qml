pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.ii.lalo
import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland

// Ventana que "gotea" desde la barra. La usan el ecualizador y el menú multimedia.
// El contenido debe tener tamaño implícito y las propiedades "shown" y "busy".
LazyLoader {
    id: root

    property bool open: false
    property Item anchorItem
    property Component content
    property string ns: "quickshell:lalo-popup"
    property int teclado: WlrKeyboardFocus.None      // OnDemand si el contenido tiene campos de texto
    readonly property bool bottom: Config.options.bar.bottom
    readonly property bool hovered: item?.hovered ?? false
    readonly property bool busy: item?.busy ?? false
    // Abierto con clic: se cierra al hacer clic fuera (en otra ventana, el escritorio o al abrir otro globo). El dueño
    // pone cerrarFuera y en clicFuera() cambia su «open» a false. La barra queda dentro del enganche para que su botón
    // siga alternando sin que el globo se cierre y se vuelva a abrir con el mismo clic.
    property bool cerrarFuera: false
    signal clicFuera()
    readonly property bool enganchado: open && cerrarFuera
    // (Un Connections dentro del LazyLoader no se activa: el anterior se cierra con una llamada directa)
    onEnganchadoChanged: {
        const previo = Globos.abierto
        if (enganchado) {
            Globos.abierto = root
            if (previo && previo !== root && previo.enganchado) previo.clicFuera()
        } else if (previo === root) Globos.abierto = null
    }

    onOpenChanged: if (open) active = true
    Component.onCompleted: if (open) active = true

    component: PanelWindow {
        id: popup
        readonly property bool hovered: hover.hovered
        readonly property bool busy: body.item?.busy ?? false
        readonly property real pad: 24
        readonly property real belly: 30
        readonly property real edge: Config.options.bar.cornerStyle === 1
            ? Appearance.sizes.barHeight - Appearance.sizes.hyprlandGapsOut
            : Appearance.sizes.baseBarHeight
        readonly property real bodyWidth: body.item?.implicitWidth ?? 400
        readonly property real bodyHeight: body.item?.implicitHeight ?? 300
        property real iconX: implicitWidth / 2

        color: "transparent"
        visible: root.open || liquid.grow > 0.001
        exclusionMode: ExclusionMode.Ignore
        WlrLayershell.namespace: root.ns
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: root.teclado

        screen: root.anchorItem?.QsWindow.window?.screen ?? Quickshell.screens[0]
        anchors { left: true; top: !root.bottom; bottom: root.bottom }
        implicitWidth: bodyWidth + pad * 2
        implicitHeight: bodyHeight + belly
        margins { top: popup.edge; bottom: popup.edge }
        mask: Region { item: holder }

        HyprlandFocusGrab {
            active: root.enganchado && popup.visible
            windows: [popup, root.anchorItem?.QsWindow.window].filter(w => !!w)
            onCleared: if (root.enganchado) root.clicFuera()
        }

        function locate() {
            const total = screen?.width ?? 1920
            const anchor = root.anchorItem
            const center = anchor?.QsWindow.mapFromItem(anchor, anchor.width / 2, 0).x ?? total / 2
            const left = Math.max(0, Math.min(center - implicitWidth / 2, total - implicitWidth))
            margins.left = left
            iconX = center - left
        }

        function play(opening) {
            if (opening) { locate(); closing.stop(); entering.restart() }
            else { entering.stop(); closing.restart() }
        }
        Connections {
            target: root
            function onOpenChanged() { popup.play(root.open) }
        }
        Component.onCompleted: if (root.open) play(true)
        onImplicitWidthChanged: if (root.open) locate()   // contenido que mide tarde

        QtObject {
            id: liquid
            property real grow: 0     // alto
            property real spread: 0   // ancho
            property real sag: 0      // panza inferior, en px
            property real reveal: 0   // contenido
        }

        ParallelAnimation {
            id: entering
            NumberAnimation { target: liquid; property: "grow"; to: 1; duration: 520
                easing.type: Easing.BezierSpline; easing.bezierCurve: [0.3, 1.12, 0.35, 1, 1, 1] }
            SequentialAnimation {
                PauseAnimation { duration: 40 }
                NumberAnimation { target: liquid; property: "spread"; to: 1; duration: 520
                    easing.type: Easing.BezierSpline; easing.bezierCurve: [0.3, 1.08, 0.35, 1, 1, 1] }
            }
            SequentialAnimation {
                NumberAnimation { target: liquid; property: "sag"; to: 14; duration: 190; easing.type: Easing.OutSine }
                NumberAnimation { target: liquid; property: "sag"; to: -4; duration: 260; easing.type: Easing.InOutSine }
                NumberAnimation { target: liquid; property: "sag"; to: 0; duration: 220; easing.type: Easing.InOutSine }
            }
            SequentialAnimation {
                PauseAnimation { duration: 210 }
                NumberAnimation { target: liquid; property: "reveal"; to: 1; duration: 300; easing.type: Easing.OutCubic }
            }
        }

        ParallelAnimation {
            id: closing
            NumberAnimation { target: liquid; property: "reveal"; to: 0; duration: 130 }
            SequentialAnimation {
                PauseAnimation { duration: 70 }
                ParallelAnimation {
                    NumberAnimation { target: liquid; property: "grow"; to: 0; duration: 300; easing.type: Easing.InOutCubic }
                    NumberAnimation { target: liquid; property: "spread"; to: 0; duration: 300; easing.type: Easing.InCubic }
                }
            }
            SequentialAnimation {
                NumberAnimation { target: liquid; property: "sag"; to: -7; duration: 170 }
                NumberAnimation { target: liquid; property: "sag"; to: 0; duration: 200 }
            }
        }

        // Vidrio: el fondo desenfocado prerenderizado (Desenfoque) rellena la gota; el color translúcido va encima
        Image {
            id: vidrio
            visible: false
            source: Modo.optimizado ? Desenfoque.ruta : ""
            width: popup.screen?.width ?? 1920
            height: popup.screen?.height ?? 1080
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
        }
        Shape {
            anchors.fill: parent
            visible: Modo.optimizado && Desenfoque.ruta !== "" && vidrio.status === Image.Ready
            preferredRendererType: Shape.CurveRenderer
            transform: Scale { origin.y: drop.height / 2; yScale: root.bottom ? -1 : 1 }
            ShapePath {
                strokeWidth: 0
                strokeColor: "transparent"
                fillItem: vidrio
                // De la textura (coordenadas de pantalla) a las de la gota (sin voltear)
                fillTransform: root.bottom
                    ? Qt.matrix4x4(1, 0, 0, -popup.margins.left, 0, -1, 0, vidrio.height - popup.edge, 0, 0, 1, 0, 0, 0, 0, 1)
                    : Qt.matrix4x4(1, 0, 0, -popup.margins.left, 0, 1, 0, -popup.edge, 0, 0, 1, 0, 0, 0, 0, 1)
                startX: drop.x0 - drop.neck; startY: 0
                PathQuad { controlX: drop.x0; controlY: 0; x: drop.x0; y: drop.neck }
                PathLine { x: drop.x0; y: drop.h - drop.r }
                PathQuad { controlX: drop.x0; controlY: drop.h; x: drop.x0 + drop.r; y: drop.h }
                PathQuad { controlX: drop.cx; controlY: drop.h + 2 * drop.sag; x: drop.x1 - drop.r; y: drop.h }
                PathQuad { controlX: drop.x1; controlY: drop.h; x: drop.x1; y: drop.h - drop.r }
                PathLine { x: drop.x1; y: drop.neck }
                PathQuad { controlX: drop.x1; controlY: 0; x: drop.x1 + drop.neck; y: 0 }
            }
        }

        Shape {
            id: drop
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            transform: Scale { origin.y: drop.height / 2; yScale: root.bottom ? -1 : 1 }

            readonly property real w: 28 + (popup.bodyWidth - 28) * liquid.spread
            readonly property real h: popup.bodyHeight * liquid.grow
            readonly property real cx: popup.iconX + (popup.implicitWidth / 2 - popup.iconX) * liquid.spread
            readonly property real x0: cx - w / 2
            readonly property real x1: cx + w / 2
            readonly property real neck: Math.max(0, Math.min(22, h / 2))
            readonly property real r: Math.max(0, Math.min(Appearance.rounding.large, h - neck, w / 2))
            readonly property real sag: liquid.sag * Math.min(1, h / 40)

            ShapePath {
                strokeWidth: 1
                strokeColor: Cristal.borde
                fillGradient: LinearGradient {
                    x1: 0; y1: 0; x2: 0; y2: 90
                    GradientStop { position: 0; color: Cristal.enBarra(Appearance.colors.colLayer0) }
                    GradientStop { position: 1; color: Cristal.fondo }
                }
                startX: drop.x0 - drop.neck; startY: 0
                PathQuad { controlX: drop.x0; controlY: 0; x: drop.x0; y: drop.neck }
                PathLine { x: drop.x0; y: drop.h - drop.r }
                PathQuad { controlX: drop.x0; controlY: drop.h; x: drop.x0 + drop.r; y: drop.h }
                PathQuad { controlX: drop.cx; controlY: drop.h + 2 * drop.sag; x: drop.x1 - drop.r; y: drop.h }
                PathQuad { controlX: drop.x1; controlY: drop.h; x: drop.x1; y: drop.h - drop.r }
                PathLine { x: drop.x1; y: drop.neck }
                PathQuad { controlX: drop.x1; controlY: 0; x: drop.x1 + drop.neck; y: 0 }
            }
        }

        Item {
            id: holder
            x: popup.pad
            y: root.bottom ? popup.belly : 0
            width: popup.bodyWidth
            height: popup.bodyHeight

            HoverHandler { id: hover }
            Loader {
                id: body
                sourceComponent: root.content
                opacity: liquid.reveal
                visible: opacity > 0
                layer.enabled: liquid.reveal > 0 && liquid.reveal < 1
                layer.effect: MultiEffect { blurEnabled: true; blurMax: 28; blur: 1 - liquid.reveal }
            }
            Binding {
                target: body.item
                when: body.item !== null
                property: "shown"
                value: root.open && liquid.reveal > 0
            }
        }
    }
}
