pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.ii.lalo
import qs.modules.ii.mascota
import QtQuick
import Quickshell
import Quickshell.Wayland

// Solo la cabecita, saliendo de una orilla de la pantalla (encima de las ventanas): asoma los ojos, duda, sale, voltea a ver qué
// haces y se mete. Con un clic se asusta. La manda Mascota.qml; mientras tanto no cuelga de la barra.
// Medidas en unidades de 1/120 del ancho, como el dibujo (mismo diseño que Asomo.kt en Android).
PanelWindow {
    id: win

    property real ancho: 110                   // de la mascota completa
    property string borde: ""                  // "", izquierda, derecha, abajo
    property real lugar: 0.3                   // en qué parte de la orilla
    readonly property bool abajo: borde === "abajo"
    readonly property real u: ancho / 120
    property real sale: 0                      // 0 = escondida, 1 = con la cabeza de fuera
    property real ladea: 0
    property point ve: Qt.point(0, 0)          // hacia dónde mira, en la pantalla
    property bool susto: false
    readonly property real angulo: (borde === "izquierda" ? 92 - 28 * sale : borde === "derecha" ? -92 + 28 * sale : 0) + ladea
    signal termino()

    function asomar(b, donde) {
        borde = b; lugar = donde; sale = 0; ladea = 0; susto = false; vueltas = 3 + Math.floor(Math.random() * 3)
        ve = b === "izquierda" ? Qt.point(1, 0) : b === "derecha" ? Qt.point(-1, 0) : Qt.point(0, -0.8)
        duda.duration = Math.random() < 0.5 ? 170 : 0
        entrar.restart()
    }
    function meter(ms) { entrar.stop(); girar.stop(); chismear.stop(); salir.duration = ms; salir.restart() }
    function quitar() { entrar.stop(); chismear.stop(); salir.stop(); borde = "" }

    screen: Quickshell.screens[0]
    visible: borde !== ""
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "quickshell:lalo-mascota-asomo"
    WlrLayershell.layer: WlrLayer.Top
    anchors { top: !win.abajo; bottom: win.abajo; left: win.borde !== "derecha"; right: win.borde === "derecha" }
    margins {
        top: win.abajo ? 0 : win.lugar * ((win.screen?.height ?? 1080) - win.implicitHeight)
        left: win.abajo ? win.lugar * ((win.screen?.width ?? 1920) - win.implicitWidth) : 0
    }
    implicitWidth: (abajo ? 150 : 100) * u
    implicitHeight: (abajo ? 84 : 150) * u

    property int vueltas: 0
    SequentialAnimation {
        id: entrar
        PauseAnimation { duration: 80 }
        NumberAnimation { target: win; property: "sale"; to: 0.52; duration: 480; easing.type: Easing.OutBack }      // primero los ojos
        PauseAnimation { duration: 900 }
        NumberAnimation { id: duda; target: win; property: "sale"; to: duration > 0 ? 0.1 : 0.52 }                   // «¡me vieron!»
        PauseAnimation { duration: duda.duration > 0 ? 800 : 0 }
        NumberAnimation { target: win; property: "sale"; to: 1; duration: 520; easing.type: Easing.OutBack; easing.overshoot: 2.2 }
        ScriptAction { script: chismear.restart() }
    }
    Timer {
        id: chismear
        interval: 300
        onTriggered: {
            if (win.vueltas-- <= 0) { win.meter(340); return }
            const r = () => Math.random() * 2 - 1, d = win.borde === "izquierda" ? [1, 0] : win.borde === "derecha" ? [-1, 0] : [0, -0.8]
            win.ve = Math.random() < 0.6 ? Qt.point(d[0] + r() / 2, d[1] + r() / 2) : Qt.point(r(), r())
            girar.to = r() * 9; girar.restart()
            interval = 1000 + Math.random() * 900; restart()
        }
    }
    NumberAnimation { id: girar; target: win; property: "ladea"; duration: 420; easing.type: Easing.OutBack }
    NumberAnimation { id: salir; target: win; property: "sale"; to: 0; easing.type: Easing.InCubic; onFinished: { win.borde = ""; win.termino() } }
    Timer { id: asustar; interval: 280; onTriggered: win.meter(150) }

    Item {
        anchors.fill: parent
        clip: true

        Ajolote {
            // el cuello es el que va pegado a la orilla
            readonly property real fuera: 4 + (1 - win.sale) * 78
            readonly property real nx: win.borde === "izquierda" ? -fuera : win.borde === "derecha" ? 100 + fuera : 75
            readonly property real ny: win.abajo ? 84 + fuera : 75
            readonly property real rad: -win.angulo * Math.PI / 180
            x: (nx - 60) * win.u; y: (ny - 60) * win.u
            width: win.ancho; height: win.ancho * 104 / 120
            transform: Rotation { origin.x: 60 * win.u; origin.y: 60 * win.u; angle: win.angulo }
            cuelga: false
            animo: win.susto ? "sorpresa" : MascotaState.animo === "musica" ? "musica" : "normal"
            accesorio: ["cafe", "taco", "chela"].includes(MascotaState.accesorio) ? "" : MascotaState.accesorio
            // la mirada va en la pantalla; el dibujo está girado
            mirada: Qt.point(Math.max(-1, Math.min(1, win.ve.x * Math.cos(rad) - win.ve.y * Math.sin(rad))),
                             Math.max(-1, Math.min(1, win.ve.x * Math.sin(rad) + win.ve.y * Math.cos(rad))))
            personaje: MascotaState.personaje
            ojos: MascotaState.ojos
            contorno: MascotaState.ajustes.contorno
            animado: !Modo.optimizado
            cuerpo: MascotaState.colorCuerpo
            branquias: MascotaState.colorBranquias
            mejillas: MascotaState.colorMejillas
            colorOjos: MascotaState.colorOjos
        }
        // manitas agarradas de la orilla
        Item {
            x: win.abajo ? 75 * win.u : win.borde === "derecha" ? parent.width : 0
            y: win.abajo ? parent.height : 75 * win.u
            rotation: win.abajo ? 0 : win.borde === "izquierda" ? 90 : -90
            transformOrigin: Item.TopLeft
            Repeater {
                model: 6
                delegate: Rectangle {
                    required property int index
                    readonly property int n: index % 3 - 1
                    visible: win.abajo || (index < 3) === (win.borde === "derecha")     // de lado, solo la de abajo
                    x: ((index < 3 ? -33 : 33) + n * 6.6 - 3.2) * win.u
                    y: -(n === 0 ? 11 : 9) * win.u * Math.max(0, Math.min(1, (win.sale - 0.2) / 0.3))
                    width: 6.4 * win.u; height: 20 * win.u; radius: width / 2
                    antialiasing: true
                    color: MascotaState.arana ? MascotaState.colorBranquias : MascotaState.colorCuerpo
                    border.width: Math.max(1, 0.9 * win.u)
                    border.color: Qt.darker(color, 1.25)
                }
            }
        }
    }
    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.PointingHandCursor
        onClicked: { if (!win.susto) MascotaState.vivir("rasgo", "chismoso"); win.susto = true; asustar.restart() }
    }
}
