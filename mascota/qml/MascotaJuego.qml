pragma ComponentBehavior: Bound

import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import qs.modules.ii.mascota
import QtQuick
import QtQuick.Layouts
import Quickshell.Widgets

// Minijuegos de 30 segundos (mismas reglas que Juego en Casa.kt): atrapar comida (el chile quita 2) y columpiarse lo más alto posible.
Item {
    id: root
    required property string cual
    readonly property var st: MascotaState
    readonly property bool atrapar: cual === "atrapar"
    signal salir()

    property real falta: 30
    property int puntos: 0
    property var premio: null
    property string animo: "normal"
    property string pista: "Haz clic cuando pase por abajo"
    property real px: campo.width / 2            // atrapar: dónde está
    property real sig: 0.6
    property real ang: 0.25                      // columpio: ángulo y velocidad
    property real vel: 0
    readonly property real largo: campo.height * 0.32
    readonly property real clavo: campo.height * 0.42

    function empezar() { falta = 30; puntos = 0; premio = null; ang = 0.25; vel = 0; sig = 0.6; caen.clear(); pista = "Haz clic cuando pase por abajo" }
    function gesto(a) { animo = a; calma.restart() }
    Timer { id: calma; interval: 500; onTriggered: root.animo = "normal" }
    ListModel { id: caen }
    Connections {
        target: root.st
        function onRespuesta(r, args) { if (args[0] === "vida" && args[1] === "jugar") root.premio = r }
    }

    FrameAnimation {
        running: root.visible && root.falta > 0
        onTriggered: {
            const dt = Math.min(0.05, frameTime)
            root.falta -= dt
            if (root.atrapar) {
                const av = 1 - root.falta / 30, h = campo.height, w = campo.width
                root.sig -= dt
                if (root.sig <= 0) {
                    root.sig = 0.75 - 0.35 * av
                    const cs = root.st.catalogo.comidas
                    caen.append({ cual: Math.random() < 0.18 ? -1 : Math.floor(Math.random() * cs.length), cx: 24 + Math.random() * (w - 48), cy: -30, cv: 130 + 140 * av + Math.random() * 40 })
                }
                root.px += (Math.max(40, Math.min(w - 40, raton.mouseX)) - root.px) * Math.min(1, dt * 16)
                for (let i = caen.count - 1; i >= 0; i--) {
                    const k = caen.get(i), y = k.cy + k.cv * dt
                    if (y > h - 92 && y < h - 36 && Math.abs(k.cx - root.px) < 42) {
                        if (k.cual < 0) { root.puntos = Math.max(0, root.puntos - 2); root.gesto("sudando") } else { root.puntos++; root.gesto("comiendo") }
                        caen.remove(i)
                    } else if (y > h + 30) caen.remove(i)
                    else caen.setProperty(i, "cy", y)
                }
            } else {
                for (let i = 0; i < 4; i++) { root.vel += (-9.8 * Math.sin(root.ang) - 0.15 * root.vel) * dt / 4; root.ang += root.vel * dt / 4 }
                root.puntos = Math.max(root.puntos, Math.min(180, Math.floor(Math.abs(root.ang) * 180 / Math.PI)))
            }
            if (root.falta <= 0) { root.st.sentir("festeja", 3000); root.st.vivir("jugar", root.cual, String(root.puntos)) }
        }
    }

    component Yo: Ajolote {
        personaje: root.st.personaje
        ojos: root.st.ojos
        contorno: root.st.ajustes.contorno
        animado: !Modo.optimizado
        cuerpo: root.st.colorCuerpo
        branquias: root.st.colorBranquias
        mejillas: root.st.colorMejillas
        colorOjos: root.st.colorOjos
        animo: root.animo
    }
    component Pastilla: RippleButton {
        id: pa
        property string texto
        property bool activo: false
        implicitHeight: 30; implicitWidth: tp.implicitWidth + 26
        buttonRadius: 15
        colBackground: activo ? Appearance.colors.colPrimary : Appearance.colors.colLayer2
        contentItem: StyledText { id: tp; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; text: pa.texto; color: pa.activo ? Appearance.m3colors.m3onPrimary : Appearance.colors.colOnLayer1 }
    }

    RowLayout {
        id: arriba
        width: parent.width
        StyledText { Layout.fillWidth: true; text: root.puntos + (!root.atrapar ? "°" : root.puntos === 1 ? " punto" : " puntos"); font.pixelSize: 22; font.weight: Font.Bold; color: Appearance.m3colors.m3primary }
        StyledText { text: Math.max(0, Math.ceil(root.falta)) + " s"; color: Appearance.colors.colOnLayer0 }
        Pastilla { texto: "Salir"; onClicked: root.salir() }
    }
    ClippingRectangle {
        id: campo
        anchors { left: parent.left; right: parent.right; top: arriba.bottom; bottom: parent.bottom; topMargin: 8 }
        radius: Appearance.rounding.normal
        color: "transparent"
        FondoCasa { anchors.fill: parent; animado: false }
        Repeater {
            model: caen
            delegate: Dibujo {
                required property int cual
                required property real cx
                required property real cy
                x: cx - 19; y: cy - 19; width: 38; height: 38
                capas: cual < 0 ? root.st.catalogo.chile : root.st.catalogo.comidas[cual].capas
            }
        }
        Yo { visible: root.atrapar; anilla: false; mirada: Qt.point(0, -0.8); x: root.px - 50; y: campo.height - 92; width: 100; height: 87 }
        Item {
            visible: !root.atrapar
            x: campo.width / 2; y: root.clavo
            rotation: -root.ang * 180 / Math.PI
            Rectangle { x: -1; width: 2; height: root.largo; color: Qt.rgba(root.st.colorOjos.r, root.st.colorOjos.g, root.st.colorOjos.b, 0.7) }
            Rectangle { x: -5; y: -5; width: 10; height: 10; radius: 5; color: root.st.colorBranquias }
            Yo { x: -42; y: root.largo - 2; width: 84; height: 73 }
        }
        StyledText { visible: !root.atrapar && root.falta > 0; anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 10 } text: root.pista; font.weight: Font.Bold; color: root.st.arana ? Appearance.m3colors.m3onSurface : "white" }
        MouseArea {
            id: raton
            anchors.fill: parent
            hoverEnabled: true
            enabled: root.falta > 0
            onPressed: {
                if (root.atrapar) return
                if (Math.abs(Math.sin(root.ang / 2)) < 0.22) { root.vel += (root.vel >= 0 ? 1 : -1) * 0.55; root.pista = "¡Eso!"; root.gesto("feliz") }
                else { root.vel *= 0.85; root.pista = "¡A destiempo!"; root.gesto("sorpresa") }
            }
        }
        Rectangle {
            visible: root.premio !== null
            anchors.centerIn: parent
            width: fin.implicitWidth + 44; height: fin.implicitHeight + 32
            radius: Appearance.rounding.normal
            color: Appearance.m3colors.m3surface
            ColumnLayout {
                id: fin
                anchors.centerIn: parent
                spacing: 6
                StyledText { Layout.alignment: Qt.AlignHCenter; text: root.premio?.record ? "¡Nuevo récord!" : "¡Se acabó!"; font.pixelSize: 19; font.weight: Font.Bold; color: Appearance.m3colors.m3onSurface }
                StyledText { Layout.alignment: Qt.AlignHCenter; text: root.atrapar ? root.puntos + (root.puntos === 1 ? " punto" : " puntos") : "Llegaste a " + root.puntos + "°"; color: Appearance.m3colors.m3onSurface }
                StyledText { Layout.alignment: Qt.AlignHCenter; text: root.premio?.premio?.length ? "Ganaste: " + root.premio.premio.join(", ") : "Con más puntos ganas comida"; color: Appearance.colors.colSubtext }
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter
                    Pastilla { texto: "Otra vez"; activo: true; onClicked: root.empezar() }
                    Pastilla { texto: "A su casa"; onClicked: root.salir() }
                }
            }
        }
    }
}
