pragma ComponentBehavior: Bound

import qs.modules.common
import QtQuick
import QtQuick.Shapes

// La mascota (arañita o ajolote), dibujada con figuras (sin imágenes): se escala sin perder calidad y toma los colores del tema.
// La cara, los ánimos y los accesorios se comparten; el cuerpo está en CuerpoArana.qml y CuerpoAjolote.qml.
// animo: normal, feliz, festeja, sorpresa, enamorado, dormido, cansado, concentrado, sudando, musica, pensando,
//        escucha, mareado, enojado
// también comiendo y triste
// accesorio: "", audifonos, cafe, taco, chela, calavera, sombrero, gorro, banda
Item {
    id: a

    property string personaje: "ajolote"         // arana, ajolote
    readonly property bool arana: personaje === "arana"
    property real mece: 0                        // -1..1: lo que cuelga se queda atrás al columpiarse
    property real cae: 0                         // -1..1: + va cayendo (las branquias se levantan)
    readonly property real ex: arana ? 20 : 25   // separación y altura de los ojos
    readonly property real ey: arana ? 43 : 46
    property string animo: "normal"
    property string accesorio: ""
    property point mirada: Qt.point(0, 0)        // -1..1 hacia dónde ve
    property string ojos: "pixel"                // pixel, redondos, brillantes, kawaii
    property bool contorno: true
    property bool cuelga: true                   // con su anilla; asomada no la lleva
    property bool anilla: cuelga
    property bool animado: true                  // branquias y respiración (apagado en modo optimizado)
    property color cuerpo: "#f7b6cf"
    property color branquias: "#e8608f"
    property color mejillas: "#f27aa5"
    property color colorOjos: "#2a1720"
    property color panza: Qt.lighter(cuerpo, 1.08)
    readonly property color linea: Qt.rgba(colorOjos.r, colorOjos.g, colorOjos.b, 0.28)
    readonly property real u: width / 120

    implicitWidth: 120
    implicitHeight: 104

    property bool parpadea: false
    Timer {
        interval: 2600 + Math.random() * 3200
        running: a.visible && ["normal", "musica", "escucha", "sudando", "pensando", "sorpresa", "triste"].includes(a.animo)
        repeat: true
        onTriggered: { interval = 2600 + Math.random() * 3200; a.parpadea = true; cierre.restart() }
    }
    Timer { id: cierre; interval: 130; onTriggered: a.parpadea = false }

    // Respiración y bailecito con música
    property real respira: 0
    SequentialAnimation on respira {
        running: a.animado && a.visible
        loops: Animation.Infinite
        NumberAnimation { from: 0; to: 1; duration: a.animo === "musica" ? 300 : 1700; easing.type: Easing.InOutSine }
        NumberAnimation { from: 1; to: 0; duration: a.animo === "musica" ? 300 : 1700; easing.type: Easing.InOutSine }
    }
    property real ondea: 0                       // branquias
    SequentialAnimation on ondea {
        running: a.animado && a.visible
        loops: Animation.Infinite
        NumberAnimation { from: -1; to: 1; duration: ["festeja", "musica", "comiendo"].includes(a.animo) ? 260 : 1300; easing.type: Easing.InOutSine }
        NumberAnimation { from: 1; to: -1; duration: ["festeja", "musica", "comiendo"].includes(a.animo) ? 260 : 1300; easing.type: Easing.InOutSine }
    }

    component Capsula: Rectangle {
        radius: height / 2
        antialiasing: true
        border.width: a.contorno ? Math.max(1, a.u * 0.9) : 0
        border.color: a.linea
    }

    Item {
        id: todo
        readonly property var yo: a
        anchors.fill: parent
        scale: a.arana ? 0.86 : 0.78             // deja lugar para patas, branquias y cola
        transformOrigin: Item.Top
        rotation: a.animo === "musica" ? (a.respira - 0.5) * 10 : 0
        transform: Scale {
            origin.x: todo.width / 2; origin.y: todo.height
            yScale: 1 + (a.animo === "musica" ? 0.03 : 0.012) * a.respira
            xScale: 1 - (a.animo === "musica" ? 0.015 : 0.006) * a.respira
        }

        // Anilla de la que cuelga
        Rectangle {
            visible: a.anilla
            x: 60 * a.u - width / 2; y: 0
            width: 11 * a.u; height: 11 * a.u; radius: width / 2
            color: "transparent"
            border.width: 2.4 * a.u
            border.color: Qt.darker(a.branquias, 1.2)
        }

        // Cuerpo del personaje (el ajolote trae su propia cabeza)
        Loader {
            anchors.fill: parent
            sourceComponent: a.arana ? cuerpoArana : cuerpoAjolote
            Component { id: cuerpoArana; CuerpoArana { a: todo.yo } }
            Component { id: cuerpoAjolote; CuerpoAjolote { a: todo.yo } }
        }

        // Cabeza
        Rectangle {
            id: cabeza
            visible: a.arana
            x: 18 * a.u; y: 10 * a.u
            width: 84 * a.u; height: 66 * a.u
            radius: 30 * a.u
            antialiasing: true
            border.width: a.contorno ? Math.max(1, a.u * 1.1) : 0
            border.color: a.linea
            gradient: Gradient {
                GradientStop { position: 0; color: Qt.lighter(a.cuerpo, 1.07) }
                GradientStop { position: 1; color: a.cuerpo }
            }
            // brillo
            Rectangle {
                x: 14 * a.u; y: 6 * a.u
                width: 22 * a.u; height: 8 * a.u; radius: height / 2
                color: Qt.rgba(1, 1, 1, 0.35)
                rotation: -12
            }
        }

        // Pintura de Día de Muertos (alrededor de los ojos)
        Repeater {
            model: a.accesorio === "calavera" ? 2 : 0
            delegate: Item {
                id: flor
                required property int index
                x: (60 + (index ? a.ex : -a.ex)) * a.u; y: (a.ey + 1) * a.u
                Rectangle {
                    anchors.centerIn: parent
                    width: 24 * a.u; height: 24 * a.u; radius: width / 2
                    color: Qt.rgba(1, 1, 1, 0.75)
                }
                Repeater {
                    model: 8
                    delegate: Rectangle {
                        required property int index
                        readonly property real ang: index * Math.PI / 4
                        x: Math.cos(ang) * 14 * a.u - width / 2
                        y: Math.sin(ang) * 14 * a.u - height / 2
                        width: 5.5 * a.u; height: 5.5 * a.u; radius: width / 2
                        color: index % 2 ? "#f59e0b" : "#a855f7"
                    }
                }
            }
        }

        // Mejillas
        Repeater {
            model: 2
            delegate: Rectangle {
                required property int index
                x: (a.arana ? (index ? 84 : 23) : (index ? 87 : 20)) * a.u; y: 54 * a.u
                width: 13 * a.u; height: 7.5 * a.u; radius: height / 2
                color: a.mejillas
                opacity: a.animo === "enamorado" || a.animo === "feliz" || a.animo === "festeja" ? 0.95 : 0.6
            }
        }

        // Ojos
        Repeater {
            model: 2
            delegate: Item {
                id: ojo
                required property int index
                readonly property bool der: index === 1
                readonly property real dx: (a.animo === "pensando" ? 0.6 : a.mirada.x) * 3.6 * a.u
                readonly property real dy: (a.animo === "pensando" ? -0.8 : a.mirada.y) * 2.8 * a.u
                x: (60 + (der ? a.ex : -a.ex)) * a.u + dx
                y: a.ey * a.u + dy
                Behavior on x { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
                Behavior on y { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

                readonly property string forma: a.parpadea ? "cerrado"
                    : ({ feliz: "arco", comiendo: "arco", festeja: "arco", dormido: "cerrado", cansado: "medio", enamorado: "corazon",
                         mareado: "flecha", concentrado: "medio", enojado: "enojado", sorpresa: "grande" })[a.animo] ?? "abierto"

                // ojo abierto (pixel / redondo / brillante)
                Rectangle {
                    visible: ["abierto", "grande", "medio", "enojado"].includes(ojo.forma)
                    readonly property real s: ojo.forma === "grande" ? 1.3 : 1
                    anchors.centerIn: parent
                    width: (a.ojos === "pixel" ? 13 : a.ojos === "kawaii" ? 19 : 12) * a.u * s
                    height: (a.ojos === "pixel" ? 15 : a.ojos === "kawaii" ? 22 : 14) * a.u * s * (ojo.forma === "medio" ? 0.55 : 1)
                    radius: a.ojos === "pixel" ? 2.2 * a.u : width / 2
                    color: a.colorOjos
                    Behavior on height { NumberAnimation { duration: 90 } }
                    Rectangle {          // brillo
                        x: parent.width * (a.ojos === "pixel" ? 0.52 : a.ojos === "kawaii" ? 0.46 : 0.5); y: parent.height * 0.16
                        width: parent.width * (a.ojos === "pixel" ? 0.3 : a.ojos === "kawaii" ? 0.42 : 0.34); height: width
                        radius: a.ojos === "pixel" ? 0.6 * a.u : width / 2
                        color: "white"
                        visible: ojo.forma !== "medio"
                    }
                    Rectangle {
                        visible: (a.ojos === "brillantes" || a.ojos === "kawaii") && ojo.forma !== "medio"
                        x: parent.width * 0.2; y: parent.height * 0.62
                        width: parent.width * (a.ojos === "kawaii" ? 0.24 : 0.18); height: width; radius: width / 2
                        color: Qt.rgba(1, 1, 1, 0.8)
                    }
                }
                // cejas (enojado / concentrado)
                Rectangle {
                    visible: ojo.forma === "enojado" || a.animo === "concentrado"
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: (a.ojos === "kawaii" ? -15 : -12) * a.u
                    width: 13 * a.u; height: 2.8 * a.u; radius: height / 2
                    color: a.colorOjos
                    rotation: (ojo.der ? -1 : 1) * (a.animo === "concentrado" ? 10 : 24)
                }
                // ^ ^ feliz / cerrado / flechas > <
                Shape {
                    visible: ["arco", "cerrado", "flecha"].includes(ojo.forma)
                    preferredRendererType: Shape.CurveRenderer
                    ShapePath {
                        strokeColor: a.colorOjos
                        strokeWidth: 3 * a.u
                        fillColor: "transparent"
                        capStyle: ShapePath.RoundCap
                        joinStyle: ShapePath.RoundJoin
                        startX: ojo.forma === "flecha" ? (ojo.der ? 5 : -5) * a.u : -6 * a.u
                        startY: ojo.forma === "arco" ? 2 * a.u : ojo.forma === "flecha" ? -5 * a.u : 0
                        PathQuad {
                            controlX: ojo.forma === "flecha" ? (ojo.der ? -5 : 5) * a.u : 0
                            controlY: ojo.forma === "arco" ? -7 * a.u : ojo.forma === "flecha" ? 0 : 3 * a.u
                            x: ojo.forma === "flecha" ? (ojo.der ? 5 : -5) * a.u : 6 * a.u
                            y: ojo.forma === "arco" ? 2 * a.u : ojo.forma === "flecha" ? 5 * a.u : 0
                        }
                    }
                }
                // corazón
                Shape {
                    visible: ojo.forma === "corazon"
                    preferredRendererType: Shape.CurveRenderer
                    scale: 1 + a.respira * 0.12
                    ShapePath {
                        strokeWidth: 0
                        strokeColor: "transparent"
                        fillColor: "#e11d48"
                        startX: 0; startY: 6 * a.u
                        PathCubic { control1X: -9 * a.u; control1Y: 0; control2X: -6 * a.u; control2Y: -8 * a.u; x: 0; y: -3 * a.u }
                        PathCubic { control1X: 6 * a.u; control1Y: -8 * a.u; control2X: 9 * a.u; control2Y: 0; x: 0; y: 6 * a.u }
                    }
                }
            }
        }

        // Arañita: dos ojitos más arriba y colmillitos
        Repeater {
            model: a.arana ? 2 : 0
            delegate: Rectangle {
                id: ojito
                required property int index
                readonly property bool cerrado: a.parpadea || a.animo === "dormido"
                x: ((index ? 71 : 49) + a.mirada.x * 1.4) * a.u - width / 2
                y: (22 + a.mirada.y) * a.u - height / 2
                width: (cerrado ? 7 : 8.4) * a.u; height: (cerrado ? 2 : 8.4) * a.u; radius: height / 2
                color: a.colorOjos
                Rectangle {
                    visible: !ojito.cerrado
                    x: 4 * a.u; y: 1.3 * a.u
                    width: 3 * a.u; height: width; radius: width / 2
                    color: "white"
                }
            }
        }
        Repeater {
            model: a.arana && !["dormido", "sorpresa", "escucha", "festeja", "feliz", "mareado"].includes(a.animo) ? 2 : 0
            delegate: Rectangle {
                required property int index
                x: (index ? 62.7 : 54.3) * a.u; y: 61.2 * a.u
                width: 3 * a.u; height: 4.4 * a.u; radius: 1.5 * a.u
                color: "white"
            }
        }

        // Boca
        Item {
            id: boca
            x: 60 * a.u; y: 58 * a.u
            readonly property string forma: ({ sorpresa: "o", festeja: "abierta", feliz: "abierta", enamorado: "sonrisa",
                                               dormido: "chica", cansado: "plana", concentrado: "plana", sudando: "ondulada",
                                               mareado: "ondulada", enojado: "triste", escucha: "o", pensando: "chica",
                                               triste: "triste", comiendo: a.ondea > 0 ? "abierta" : "chica" })[a.animo] ?? "sonrisa"
            Shape {
                visible: ["sonrisa", "plana", "ondulada", "triste", "chica"].includes(boca.forma)
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: a.colorOjos
                    strokeWidth: 2.6 * a.u
                    fillColor: "transparent"
                    capStyle: ShapePath.RoundCap
                    startX: (boca.forma === "chica" ? -4 : -9) * a.u
                    startY: boca.forma === "triste" ? 3 * a.u : 0
                    PathQuad {
                        controlX: boca.forma === "ondulada" ? -4.5 * a.u : 0
                        controlY: boca.forma === "sonrisa" ? (a.arana ? 7 : 10) * a.u : boca.forma === "triste" ? -3 * a.u
                                  : boca.forma === "ondulada" ? 4 * a.u : boca.forma === "chica" ? 2.5 * a.u : 0
                        x: boca.forma === "ondulada" ? 0 : (boca.forma === "chica" ? 4 : 9) * a.u
                        y: boca.forma === "triste" ? 3 * a.u : 0
                    }
                    PathQuad {
                        controlX: boca.forma === "ondulada" ? 4.5 * a.u : 9 * a.u
                        controlY: boca.forma === "ondulada" ? -4 * a.u : boca.forma === "triste" ? 3 * a.u : 0
                        x: (boca.forma === "chica" ? 4 : 9) * a.u
                        y: boca.forma === "triste" ? 3 * a.u : 0
                    }
                }
            }
            Rectangle {       // boca abierta (feliz)
                visible: boca.forma === "abierta"
                x: -8 * a.u; y: -1 * a.u
                width: 16 * a.u; height: 9 * a.u
                radius: 1.5 * a.u
                bottomLeftRadius: 8 * a.u; bottomRightRadius: 8 * a.u
                color: a.colorOjos
                clip: true
                Rectangle {
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: parent.height * 0.45
                    width: parent.width * 0.6; height: parent.height; radius: width / 2
                    color: "#f45d8a"
                }
            }
            Rectangle {       // boca en «o»
                visible: boca.forma === "o"
                x: -width / 2; y: -1 * a.u
                width: (a.animo === "escucha" ? 6 : 8) * a.u; height: (a.animo === "escucha" ? 6 : 10) * a.u; radius: width / 2
                color: a.colorOjos
            }
            // puntadas de calavera
            Repeater {
                model: a.accesorio === "calavera" ? 3 : 0
                delegate: Rectangle {
                    required property int index
                    x: (-6 + index * 6) * a.u - width / 2; y: -2 * a.u
                    width: 1.6 * a.u; height: 7 * a.u
                    color: a.colorOjos
                    opacity: 0.7
                }
            }
        }

        // ---------- accesorios ----------
        // Banda de foco
        Rectangle {
            visible: a.accesorio === "banda"
            x: (a.arana ? 21 : 25) * a.u; y: (a.arana ? 22 : 25) * a.u
            width: (a.arana ? 78 : 70) * a.u; height: 7 * a.u
            radius: 2 * a.u
            color: Qt.darker(a.branquias, 1.35)
            Rectangle {
                x: parent.width - 4 * a.u; y: 2 * a.u
                width: 12 * a.u; height: 4 * a.u; radius: 2 * a.u
                color: parent.color; rotation: 30; transformOrigin: Item.Left
            }
        }
        // Audífonos
        Item {
            visible: a.accesorio === "audifonos"
            anchors.fill: parent
            Shape {
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    strokeColor: Qt.darker(a.colorOjos, 0.6)
                    strokeWidth: 5 * a.u
                    fillColor: "transparent"
                    capStyle: ShapePath.RoundCap
                    startX: 22 * a.u; startY: 40 * a.u
                    PathCubic { control1X: 22 * a.u; control1Y: -6 * a.u; control2X: 98 * a.u; control2Y: -6 * a.u; x: 98 * a.u; y: 40 * a.u }
                }
            }
            Repeater {
                model: 2
                delegate: Rectangle {
                    required property int index
                    x: (index ? 92 : 14) * a.u; y: 32 * a.u
                    width: 14 * a.u; height: 20 * a.u; radius: 5 * a.u
                    color: Appearance.m3colors.m3primary
                    border.width: 1.5 * a.u
                    border.color: Qt.darker(Appearance.m3colors.m3primary, 1.4)
                }
            }
        }
        // Gorro navideño
        Item {
            visible: a.accesorio === "gorro"
            Shape {
                preferredRendererType: Shape.CurveRenderer
                ShapePath {
                    fillColor: "#dc2626"
                    strokeColor: "transparent"
                    startX: 34 * a.u; startY: 22 * a.u
                    PathQuad { controlX: 55 * a.u; controlY: -14 * a.u; x: 104 * a.u; y: 6 * a.u }
                    PathQuad { controlX: 82 * a.u; controlY: 4 * a.u; x: 88 * a.u; y: 22 * a.u }
                }
            }
            Rectangle { x: 30 * a.u; y: 17 * a.u; width: 62 * a.u; height: 10 * a.u; radius: 5 * a.u; color: "#f8fafc" }
            Rectangle { x: 99 * a.u; y: 1 * a.u; width: 11 * a.u; height: 11 * a.u; radius: width / 2; color: "#f8fafc" }
        }
        // Sombrero (15 y 16 de septiembre)
        Item {
            visible: a.accesorio === "sombrero"
            Rectangle { x: 6 * a.u; y: 10 * a.u; width: 108 * a.u; height: 14 * a.u; radius: height / 2; color: "#e9c46a"
                        border.width: 1.4 * a.u; border.color: "#b08a2e" }
            Rectangle { x: 40 * a.u; y: -8 * a.u; width: 40 * a.u; height: 24 * a.u; radius: 12 * a.u; color: "#e9c46a"
                        border.width: 1.4 * a.u; border.color: "#b08a2e" }
            Row {
                x: 40 * a.u; y: 9 * a.u
                Rectangle { width: 13.3 * a.u; height: 4 * a.u; color: "#15803d" }
                Rectangle { width: 13.4 * a.u; height: 4 * a.u; color: "#f8fafc" }
                Rectangle { width: 13.3 * a.u; height: 4 * a.u; color: "#dc2626" }
            }
        }
        // Café de olla (taza de barro)
        Item {
            visible: a.accesorio === "cafe"
            x: 86 * a.u; y: 70 * a.u
            Rectangle { width: 18 * a.u; height: 17 * a.u; radius: 4 * a.u; color: "#b45309"; border.width: 1.2 * a.u; border.color: "#7c2d12" }
            Rectangle { x: 16 * a.u; y: 4 * a.u; width: 7 * a.u; height: 9 * a.u; radius: 4 * a.u; color: "transparent"
                        border.width: 2 * a.u; border.color: "#7c2d12" }
            Rectangle { x: 2 * a.u; y: 2 * a.u; width: 14 * a.u; height: 3 * a.u; radius: 1.5 * a.u; color: "#3f1d0b" }
            Repeater {
                model: 2
                delegate: Rectangle {
                    required property int index
                    x: (4 + index * 7) * a.u; y: (-8 - a.respira * 3) * a.u
                    width: 2 * a.u; height: 6 * a.u; radius: a.u
                    color: Qt.rgba(1, 1, 1, 0.55 - a.respira * 0.3)
                }
            }
        }
        // Taco al pastor
        Item {
            visible: a.accesorio === "taco"
            x: 84 * a.u; y: 68 * a.u
            Rectangle { width: 24 * a.u; height: 14 * a.u; radius: 7 * a.u; color: "#facc15"; border.width: 1.2 * a.u; border.color: "#ca8a04"
                        bottomLeftRadius: 12 * a.u; bottomRightRadius: 12 * a.u }
            Rectangle { x: 4 * a.u; y: -2 * a.u; width: 6 * a.u; height: 5 * a.u; radius: 2 * a.u; color: "#c2410c" }
            Rectangle { x: 10 * a.u; y: -3 * a.u; width: 5 * a.u; height: 5 * a.u; radius: 2 * a.u; color: "#16a34a" }
            Rectangle { x: 15 * a.u; y: -2 * a.u; width: 5 * a.u; height: 4 * a.u; radius: 2 * a.u; color: "#fde047" }
        }
        // Chela (viernes en la tarde)
        Item {
            visible: a.accesorio === "chela"
            x: 86 * a.u; y: 64 * a.u
            Rectangle { y: 4 * a.u; width: 16 * a.u; height: 22 * a.u; radius: 3 * a.u; color: "#f59e0b"; opacity: 0.92
                        border.width: 1.2 * a.u; border.color: "#b45309" }
            Rectangle { x: 14 * a.u; y: 9 * a.u; width: 7 * a.u; height: 11 * a.u; radius: 3 * a.u; color: "transparent"
                        border.width: 2 * a.u; border.color: "#b45309" }
            Row {
                y: 0
                Repeater { model: 3; delegate: Rectangle { width: 6 * a.u; height: 6 * a.u; radius: 3 * a.u; color: "#fff7ed" } }
            }
        }
        // Gotas de sudor
        Repeater {
            model: a.animo === "sudando" ? 2 : 0
            delegate: Rectangle {
                required property int index
                x: (index ? 96 : 20) * a.u; y: (20 + index * 6 + a.respira * 4) * a.u
                width: 6 * a.u; height: 9 * a.u
                radius: 3 * a.u; topLeftRadius: 0.5 * a.u
                rotation: 45
                color: "#7dd3fc"
            }
        }
    }

    // Detalles que flotan (zzz, notas, corazones, destellos, «…»)
    Repeater {
        model: ({ dormido: 3, musica: 2, enamorado: 3, festeja: 5, pensando: 3 })[a.animo] ?? 0
        delegate: Text {
            id: d
            required property int index
            property real fase: 0
            NumberAnimation on fase {
                running: a.visible
                from: 0; to: 1
                duration: 1800 + d.index * 300
                loops: Animation.Infinite
            }
            readonly property real t: (fase + d.index / 3) % 1
            text: ({ dormido: "z", musica: "♪", enamorado: "♥", festeja: "✦", pensando: "•" })[a.animo] ?? ""
            color: a.animo === "enamorado" ? "#e11d48" : a.animo === "festeja" ? ["#facc15", Appearance.m3colors.m3primary, "#38bdf8"][d.index % 3]
                 : a.animo === "pensando" ? a.colorOjos : Appearance.m3colors.m3primary
            font.pixelSize: (a.animo === "pensando" ? 16 : 10 + d.index * 2) * a.u
            font.bold: true
            x: a.animo === "pensando" ? (96 + d.index * 7) * a.u
               : a.animo === "festeja" ? (60 + Math.cos(d.index * 1.3) * 58 * (0.6 + t * 0.5)) * a.u
               : (92 + d.index * 6 + Math.sin(t * 6.28) * 4) * a.u
            y: a.animo === "pensando" ? (8 - d.index * 3) * a.u
               : a.animo === "festeja" ? (40 + Math.sin(d.index * 1.3) * 40 * (0.6 + t * 0.5)) * a.u
               : (20 - t * 26) * a.u
            opacity: a.animo === "pensando" ? (Math.floor(fase * 3) >= d.index ? 1 : 0.2) : 1 - t
        }
    }
}
