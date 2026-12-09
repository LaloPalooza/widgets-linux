pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Effects
import QtQuick.Layouts
import QtMultimedia
import Quickshell
import Quickshell.Wayland

// Interfaz «Abanico» de la app Fondos: pantalla completa; las tarjetas forman un arco abajo y la elegida sube al centro
// con la paleta que tendría el tema. Detrás, el fondo elegido desenfocado. Teclado: ← → recorren, ↑ ↓/Tab cambian de
// fuente, Enter aplica, Espacio da un vistazo sin la interfaz, R al azar, F favorito, D descarga, / busca, Esc cierra.
PanelWindow {
    id: w
    required property var app

    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "lalo-fondos-abanico"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    readonly property real u: Math.max(0.6, height / 1080)          // unidad: 1 px a 1080p
    function dur(ms) { return app.ajustes.animaciones ? ms : Math.round(ms * 0.35) }

    // ---------------------------------------------------------------- datos
    property string filtro: ""
    readonly property var items: {
        const todos = app.itemsDe(app.fuente)
        if (app.fuente < 2 || !filtro) return todos
        const f = filtro.toLowerCase()
        return todos.filter(e => ((e.titulo ?? "") + " " + (e.nombre ?? "")).toLowerCase().includes(f))
    }
    property int actual: 0
    property real posicion: 0
    property bool saltando: false
    Behavior on posicion { enabled: !w.saltando; NumberAnimation { duration: w.dur(460); easing.type: Easing.OutCubic } }
    readonly property var elegido: items[actual] ?? null
    onElegidoChanged: app.elegido = elegido
    // El fondo sigue a la elegida; la miniatura de un video descargado llega después (paleta.py la saca)
    readonly property string imagenFondo: elegido && !elegido.shader ? app.miniaturaDe(elegido) : ""
    onImagenFondoChanged: cambiarFondo(imagenFondo)

    // Cada tarjeta lee su fondo por número: al llegar más resultados solo se agregan tarjetas (no se rehacen todas)
    ListModel { id: indices }
    property var primero: null
    function sincronizar() {
        const n = items.length
        if (n < indices.count || (n && items[0] !== primero)) indices.clear()
        primero = n ? items[0] : null
        for (let k = indices.count; k < n; k++) indices.append({ i: k })
        if (actual >= n) ir(Math.max(0, n - 1), true)
        app.pedirPaletas(items, actual, 10)
    }
    onItemsChanged: sincronizar()
    onActualChanged: app.pedirPaletas(items, actual, 10)

    function ir(i, sinAnimar) {
        if (!items.length) { actual = 0; return }
        actual = Math.max(0, Math.min(items.length - 1, i))
        saltando = !!sinAnimar
        posicion = actual
        saltando = false
        if (app.fuente < 2 && app.hayMas && !app.buscando && actual >= items.length - 6) app.mas()
    }
    function mover(n) { ir(actual + n) }
    function azar() {
        if (items.length < 2) return
        let k = actual
        while (k === actual) k = Math.floor(Math.random() * items.length)
        ir(k)
    }
    readonly property var ordenFuentes: [3, 4, 0, 1, 2]       // como se ven las pestañas
    function fuente(f) {
        if (f === app.fuente) return
        filtro = ""
        campo.text = ""
        app.cambiarFuente(f, "")
        ir(0, true)
    }
    function fuenteRel(n) {
        const k = ordenFuentes.indexOf(app.fuente)
        fuente(ordenFuentes[(k + n + ordenFuentes.length) % ordenFuentes.length])
    }
    function esActual(e) {
        const a = app.activoFondo
        if (!e || !a.tipo) return false
        if (e.shader) return a.tipo === "shader" && a.ruta === e.nombre
        if (e.ruta) return a.ruta === e.ruta
        const l = app.local(e.id)
        return !!l && a.ruta === l.ruta
    }
    function necesitaDescarga(e) { return !!e && !e.shader && !e.ruta && !app.local(e.id) }

    // ---------------------------------------------------------------- entrar y salir
    property real aparecer: 0
    property bool vistazo: false
    property real ui: vistazo ? 0 : 1
    Behavior on ui { NumberAnimation { duration: w.dur(380); easing.type: Easing.OutCubic } }
    property bool ajustesAbiertos: false
    NumberAnimation { id: entrada; target: w; property: "aparecer"; from: 0; to: 1; duration: w.dur(760); easing.type: Easing.Linear }
    SequentialAnimation {
        id: salida
        NumberAnimation { target: w; property: "aparecer"; to: 0; duration: w.dur(300); easing.type: Easing.InCubic }
        ScriptAction { script: w.app.abanico = false }
    }
    function cerrar() { if (!salida.running) { entrada.stop(); salida.start() } }
    function suave(x) { x = Math.max(0, Math.min(1, x)); return 1 - Math.pow(1 - x, 3) }
    Component.onCompleted: {
        app.alAbrir()
        const k = items.findIndex(e => esActual(e))
        sincronizar()
        ir(k >= 0 ? k : 0, true)
        cambiarFondo(imagenFondo)
        entrada.start()
        teclas.forceActiveFocus()
    }

    // ---------------------------------------------------------------- fondo: el elegido, desenfocado, con fundido
    ListModel { id: capas }
    function cambiarFondo(src) {
        if (!src || (capas.count && capas.get(capas.count - 1).src === src)) return
        capas.append({ src: src })
    }
    Rectangle { anchors.fill: parent; color: w.app.base; opacity: w.suave(w.aparecer * 2) }
    Item {
        id: lienzo
        anchors.fill: parent
        visible: false
        layer.enabled: true
        Repeater {
            model: capas
            delegate: Image {
                id: capa
                required property string src
                required property int index
                anchors.fill: parent
                source: src
                fillMode: Image.PreserveAspectCrop
                asynchronous: true
                sourceSize.width: 1280
                opacity: 0
                onStatusChanged: if (status === Image.Ready) fundido.start()
                NumberAnimation {
                    id: fundido
                    target: capa; property: "opacity"; to: 1
                    duration: w.dur(520); easing.type: Easing.InOutQuad
                    onFinished: Qt.callLater(() => { const n = capas.count; if (n > 1 && capa.index === n - 1) capas.remove(0, n - 1) })
                }
            }
        }
        Loader {           // interactivos: el shader en vivo de fondo
            anchors.fill: parent
            active: !!w.elegido?.shader
            sourceComponent: ShaderFondo {
                nombre: w.elegido?.nombre ?? ""
                interactivo: false
                color1: w.app.primario; color2: w.app.terciario; fondo: w.app.base
            }
        }
    }
    MultiEffect {
        anchors.fill: parent
        source: lienzo
        opacity: w.suave(w.aparecer * 1.6)
        autoPaddingEnabled: false
        blurEnabled: true
        blurMax: 64
        blur: w.app.ajustes.desenfoque * w.ui
        brightness: -0.18 * w.ui
        saturation: -0.1 * w.ui
    }
    // Vistazo (Espacio): sin interfaz ni desenfoque; los videos y shaders se ven en vivo
    Loader {
        anchors.fill: parent
        active: w.vistazo || opacity > 0
        opacity: 1 - w.ui
        sourceComponent: Item {
            readonly property var e: w.elegido
            readonly property string video: !e ? "" : e.ruta ? "file://" + e.ruta
                                           : w.app.local(e.id) ? "file://" + w.app.local(e.id).ruta : (e.previa ?? "")
            Repeater {
                model: parent.video ? [parent.video] : []
                delegate: Video {
                    required property string modelData
                    anchors.fill: parent
                    source: modelData
                    loops: MediaPlayer.Infinite
                    muted: true
                    autoPlay: true
                    fillMode: VideoOutput.PreserveAspectCrop
                }
            }
            Loader {
                anchors.fill: parent
                active: !!parent.e?.shader
                sourceComponent: ShaderFondo {
                    nombre: w.elegido?.nombre ?? ""
                    color1: w.app.primario; color2: w.app.terciario; fondo: w.app.base
                }
            }
        }
    }
    // Rueda del ratón sobre cualquier parte: recorrer
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton
        property real acumulado: 0
        onWheel: r => {
            acumulado += (Math.abs(r.angleDelta.y) >= Math.abs(r.angleDelta.x) ? -r.angleDelta.y : r.angleDelta.x)
            while (Math.abs(acumulado) >= 120) { w.mover(acumulado > 0 ? 1 : -1); acumulado -= Math.sign(acumulado) * 120 }
        }
        onPressed: teclas.forceActiveFocus()
        onClicked: { if (w.vistazo) w.vistazo = false; else if (w.ajustesAbiertos) w.ajustesAbiertos = false }
    }

    // ---------------------------------------------------------------- teclado
    // Atajos de ventana (no dependen de qué pieza tenga el foco). Mientras se escribe en el buscador, él se queda
    // con letras, flechas y Espacio; Esc, Enter, ↑ ↓ y Tab lo sueltan.
    function accion(a) {
        if (campo.activeFocus) {
            if (a === "aplicar") campo.accepted()
            else if (["cerrar", "arriba", "abajo"].includes(a)) teclas.forceActiveFocus()
            return
        }
        if (w.vistazo && a !== "izquierda" && a !== "derecha") { w.vistazo = false; return }
        switch (a) {
        case "izquierda": w.mover(-1); break
        case "derecha": w.mover(1); break
        case "inicio": w.ir(0); break
        case "fin": w.ir(w.items.length - 1); break
        case "-10": w.mover(-10); break
        case "+10": w.mover(10); break
        case "arriba": w.fuenteRel(-1); break
        case "abajo": w.fuenteRel(1); break
        case "aplicar": w.app.aplicarElegido(); break
        case "vistazo": w.vistazo = !w.vistazo; break
        case "azar": w.azar(); break
        case "favorito": w.app.alternarFavorito(w.elegido); break
        case "descargar": if (w.necesitaDescarga(w.elegido)) w.app.descargar(w.elegido, false); break
        case "buscar": campo.forceActiveFocus(); break
        case "cerrar": if (w.ajustesAbiertos) w.ajustesAbiertos = false; else w.cerrar(); break
        }
    }
    Item {                                     // sin foco en el buscador, el foco descansa aquí
        id: teclas
        focus: true
        // Por si el compositor no deja activa la ventana para los atajos: las mismas teclas por foco
        Keys.onPressed: ev => {
            const mapa = { [Qt.Key_Left]: "izquierda", [Qt.Key_Right]: "derecha", [Qt.Key_Home]: "inicio", [Qt.Key_End]: "fin",
                [Qt.Key_PageUp]: "-10", [Qt.Key_PageDown]: "+10", [Qt.Key_Up]: "arriba", [Qt.Key_Backtab]: "arriba",
                [Qt.Key_Down]: "abajo", [Qt.Key_Tab]: "abajo", [Qt.Key_Return]: "aplicar", [Qt.Key_Enter]: "aplicar",
                [Qt.Key_Space]: "vistazo", [Qt.Key_R]: "azar", [Qt.Key_F]: "favorito", [Qt.Key_D]: "descargar",
                [Qt.Key_Slash]: "buscar", [Qt.Key_Escape]: "cerrar" }
            if (mapa[ev.key] === undefined) return
            w.accion(mapa[ev.key])
            ev.accepted = true
        }
    }
    Shortcut { sequences: ["Left"]; onActivated: w.accion("izquierda") }
    Shortcut { sequences: ["Right"]; onActivated: w.accion("derecha") }
    Shortcut { sequences: ["Home"]; onActivated: w.accion("inicio") }
    Shortcut { sequences: ["End"]; onActivated: w.accion("fin") }
    Shortcut { sequences: ["PgUp"]; onActivated: w.accion("-10") }
    Shortcut { sequences: ["PgDown"]; onActivated: w.accion("+10") }
    Shortcut { sequences: ["Up", "Shift+Tab", "Backtab"]; onActivated: w.accion("arriba") }
    Shortcut { sequences: ["Down", "Tab"]; onActivated: w.accion("abajo") }
    Shortcut { sequences: ["Return", "Enter"]; onActivated: w.accion("aplicar") }
    Shortcut { sequences: ["Space"]; onActivated: w.accion("vistazo") }
    Shortcut { sequences: ["R"]; onActivated: w.accion("azar") }
    Shortcut { sequences: ["F"]; onActivated: w.accion("favorito") }
    Shortcut { sequences: ["D"]; onActivated: w.accion("descargar") }
    Shortcut { sequences: ["/"]; onActivated: w.accion("buscar") }
    Shortcut { sequences: ["Esc"]; onActivated: w.accion("cerrar") }

    // ---------------------------------------------------------------- el abanico
    Item {
        id: arco
        anchors.fill: parent
        opacity: w.ui
        readonly property real cw: 150 * w.u                       // tarjeta normal
        readonly property real ch: 236 * w.u
        readonly property real zoom: 1.62                          // la elegida
        readonly property real levanta: 118 * w.u
        readonly property real radio: w.width * 1.5
        readonly property real paso: cw * 0.84 / radio             // radianes entre tarjetas
        readonly property real yBase: w.height * 0.865             // centro de las tarjetas del centro del arco

        Repeater {
            model: indices
            delegate: Item {
                id: t
                required property int i
                readonly property var e: w.items[i] ?? null
                readonly property real d: i - w.posicion
                readonly property real ad: Math.abs(d)
                readonly property bool cerca: Math.abs(i - w.actual) <= 12
                readonly property real s: { const x = Math.max(0, 1 - ad); return x * x * (3 - 2 * x) }    // 1 = la elegida
                readonly property real ang: (d + Math.sign(d) * 0.64 * Math.min(ad, 1)) * arco.paso
                readonly property real ent: w.suave(w.aparecer * 1.5 - 0.5 * Math.min(1, ad / 10) * (w.app.ajustes.animaciones ? 1 : 0))
                property real flota: zona.containsMouse && t.s < 0.5 ? 1 : 0
                Behavior on flota { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
                visible: ad < 12.5 && e !== null && ent > 0
                width: arco.cw
                height: arco.ch
                x: w.width / 2 + arco.radio * Math.sin(ang) - width / 2
                y: arco.yBase + arco.radio * (1 - Math.cos(ang)) - height / 2 - s * arco.levanta
                   - flota * 16 * w.u + (1 - ent) * w.height * 0.6
                rotation: ang * 180 / Math.PI
                scale: 1 + (arco.zoom - 1) * s
                z: 1000 - ad * 10
                opacity: ent

                Rectangle {        // sombra
                    anchors { fill: parent; margins: -6 * w.u; topMargin: 2 * w.u }
                    radius: 14 * w.u
                    color: "black"
                    opacity: 0.18 + 0.22 * t.s
                }
                Loader {
                    anchors.fill: parent
                    active: t.cerca && t.e !== null
                    sourceComponent: Rectangle {
                        id: tarjeta
                        readonly property var pal: w.app.paletaDe(t.e)
                        readonly property bool conPaleta: w.app.ajustes.paletas
                        radius: 9 * w.u
                        color: w.app.alfa(w.app.fondo, 0.96)
                        border.width: t.s > 0.5 ? 2 : 1
                        border.color: t.s > 0.5 ? w.app.primario : w.app.alfa(w.app.texto, 0.10)
                        clip: true

                        Column {
                            anchors { fill: parent; margins: 4 * w.u }
                            spacing: 3 * w.u
                            Rectangle {        // miniatura
                                width: parent.width
                                height: tarjeta.conPaleta ? parent.height * 0.44 : parent.height - pie.height - 3 * w.u
                                radius: 6 * w.u
                                color: w.app.capa
                                clip: true
                                Image {
                                    anchors.fill: parent
                                    visible: !t.e.shader
                                    source: w.app.miniaturaDe(t.e)
                                    sourceSize.width: 400
                                    fillMode: Image.PreserveAspectCrop
                                    asynchronous: true
                                    opacity: status === Image.Ready ? 1 : 0
                                    Behavior on opacity { NumberAnimation { duration: 260 } }
                                }
                                Repeater {     // la tarjeta del centro reproduce su video al detenerse
                                    model: t.i === w.actual && Math.abs(w.posicion - w.actual) < 0.05 && !w.vistazo
                                           && w.app.videoDe(t.e) ? [w.app.videoDe(t.e)] : []
                                    delegate: Video {
                                        required property string modelData
                                        anchors.fill: parent
                                        source: modelData
                                        loops: MediaPlayer.Infinite
                                        muted: true
                                        autoPlay: true
                                        fillMode: VideoOutput.PreserveAspectCrop
                                    }
                                }
                                Loader {
                                    anchors.fill: parent
                                    active: !!t.e.shader
                                    sourceComponent: ShaderFondo {
                                        nombre: t.e.nombre
                                        interactivo: false
                                        pausado: t.s < 0.5
                                        color1: w.app.primario; color2: w.app.terciario; fondo: w.app.base
                                    }
                                }
                                Text {
                                    anchors.centerIn: parent
                                    visible: !t.e.shader && !w.app.miniaturaDe(t.e)
                                    text: "movie"
                                    font.family: w.app.iconos
                                    font.pixelSize: 28 * w.u
                                    color: w.app.sutil
                                }
                                Rectangle {        // ✓ actual
                                    visible: w.esActual(t.e)
                                    anchors { left: parent.left; bottom: parent.bottom; margins: 4 * w.u }
                                    width: actualTxt.implicitWidth + 10 * w.u
                                    height: 15 * w.u
                                    radius: height / 2
                                    color: w.app.primario
                                    Text { id: actualTxt; anchors.centerIn: parent; text: "✓ actual"; font.pixelSize: 8 * w.u; font.weight: Font.DemiBold; color: w.app.sobrePrimario }
                                }
                                Text {             // ♥ favorito
                                    visible: w.app.esFavorito(t.e)
                                    anchors { right: parent.right; top: parent.top; margins: 4 * w.u }
                                    text: "favorite"
                                    font.family: w.app.iconos
                                    font.pixelSize: 14 * w.u
                                    color: "#ff6b8b"
                                    style: Text.Outline
                                    styleColor: "#66000000"
                                }
                            }
                            Repeater {             // paleta
                                model: tarjeta.conPaleta ? [["PRIMARIO", "primario"], ["SECUNDARIO", "secundario"], ["TERCIARIO", "terciario"],
                                                            ["CONTENEDOR", "contenedor"], ["SUPERFICIE", "superficie"]] : []
                                delegate: Rectangle {
                                    id: franja
                                    required property var modelData
                                    required property int index
                                    width: parent.width
                                    height: arco.ch * 0.068
                                    radius: 3 * w.u
                                    color: tarjeta.pal ? tarjeta.pal[modelData[1]] : w.app.alfa(w.app.texto, 0.06 + 0.02 * index)
                                    Behavior on color { ColorAnimation { duration: 300 } }
                                    readonly property color tinta: tarjeta.pal ? tarjeta.pal["sobre_" + modelData[1]] : w.app.sutil
                                    Text {
                                        anchors { left: parent.left; leftMargin: 4 * w.u; verticalCenter: parent.verticalCenter }
                                        text: franja.modelData[0]
                                        font.pixelSize: 6.2 * w.u
                                        font.weight: Font.DemiBold
                                        font.letterSpacing: 0.6 * w.u
                                        color: franja.tinta
                                    }
                                    Text {
                                        anchors { right: parent.right; rightMargin: 4 * w.u; verticalCenter: parent.verticalCenter }
                                        text: tarjeta.pal ? tarjeta.pal[franja.modelData[1]] : "···"
                                        font.pixelSize: 6.2 * w.u
                                        font.family: "monospace"
                                        color: franja.tinta
                                    }
                                }
                            }
                            Column {
                                id: pie
                                width: parent.width
                                spacing: 1
                                Text {
                                    width: parent.width
                                    text: t.e.titulo ?? t.e.nombre ?? ""
                                    elide: Text.ElideRight
                                    font.pixelSize: 9.5 * w.u
                                    font.weight: Font.DemiBold
                                    color: w.app.texto
                                }
                                Text {
                                    width: parent.width
                                    text: w.app.detalleDe(t.e)
                                    elide: Text.ElideRight
                                    font.pixelSize: 7 * w.u
                                    color: w.app.sutil
                                }
                            }
                        }
                        Rectangle {        // las lejanas, más oscuras
                            anchors.fill: parent
                            radius: parent.radius
                            color: "black"
                            opacity: Math.min(0.5, t.ad * 0.06)
                        }
                    }
                }
                MouseArea {
                    id: zona
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: { teclas.forceActiveFocus(); t.i === w.actual ? w.app.aplicarElegido() : w.ir(t.i) }
                }
            }
        }

        // Acciones sobre la elegida
        Row {
            id: acciones
            readonly property real arriba: arco.yBase - arco.levanta - arco.ch * arco.zoom / 2
            anchors.horizontalCenter: parent.horizontalCenter
            y: arriba - height - 12 * w.u + (1 - w.aparecer) * 40 * w.u
            spacing: 8 * w.u
            z: 2000
            visible: w.elegido !== null
            opacity: w.suave(w.aparecer * 1.4 - 0.4) * Math.max(0, 1 - Math.abs(w.posicion - w.actual) * 2.5)
            readonly property var e: w.elegido
            Pastilla {
                principal: true
                simbolo: w.esActual(acciones.e) ? "check" : w.app.descargando ? "hourglass_top"
                       : w.necesitaDescarga(acciones.e) ? "download" : "wallpaper"
                texto: w.esActual(acciones.e) ? "En tu escritorio" : w.app.descargando ? "Descargando…"
                     : w.necesitaDescarga(acciones.e) ? "Descargar y aplicar" : "Aplicar"
                onClicked: if (!w.esActual(acciones.e)) w.app.aplicarElegido()
            }
            Pastilla {
                simbolo: "favorite"
                lleno: w.app.esFavorito(acciones.e)
                onClicked: w.app.alternarFavorito(acciones.e)
            }
            Pastilla {
                visible: w.necesitaDescarga(acciones.e)
                simbolo: "download"
                onClicked: w.app.descargar(acciones.e, false)
            }
        }

        Rectangle {        // vacío o buscando
            anchors.centerIn: parent
            visible: w.items.length === 0
            width: vacio.implicitWidth + 48 * w.u
            height: vacio.implicitHeight + 28 * w.u
            radius: 18 * w.u
            color: w.app.alfa(w.app.fondo, 0.85)
            opacity: w.suave(w.aparecer * 1.4 - 0.4)
          Text {
            id: vacio
            anchors.centerIn: parent
            horizontalAlignment: Text.AlignHCenter
            text: w.app.buscando ? "Buscando…"
                : w.app.fuente === 4 ? "Aún no tienes favoritos\nMarca uno con F o con el corazón"
                : w.app.fuente === 3 ? (w.filtro ? "Nada con «" + w.filtro + "»" : "Aún no has descargado videos")
                : "Sin resultados"
            font.pixelSize: 18 * w.u
            color: w.app.texto
          }
        }
    }

    // ---------------------------------------------------------------- piezas
    component Pastilla: Rectangle {
        id: pa
        property string simbolo
        property string texto
        property bool principal: false
        property bool lleno: false
        signal clicked
        implicitHeight: 34 * w.u
        implicitWidth: texto ? fila.implicitWidth + 26 * w.u : implicitHeight
        radius: height / 2
        color: principal ? w.app.primario : w.app.alfa(w.app.fondo, zonaPa.containsMouse ? 0.98 : 0.82)
        border.width: principal ? 0 : 1
        border.color: w.app.alfa(w.app.texto, 0.12)
        scale: zonaPa.pressed ? 0.94 : (zonaPa.containsMouse ? 1.04 : 1)
        Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }
        Behavior on implicitWidth { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        RowLayout {
            id: fila
            anchors.centerIn: parent
            spacing: 6 * w.u
            Text {
                text: pa.simbolo
                font.family: w.app.iconos
                font.pixelSize: 18 * w.u
                font.variableAxes: ({ "FILL": pa.lleno ? 1 : 0 })
                color: pa.principal ? w.app.sobrePrimario : (pa.lleno ? "#ff6b8b" : w.app.texto)
            }
            Text {
                visible: pa.texto.length > 0
                text: pa.texto
                font.pixelSize: 13 * w.u
                font.weight: Font.DemiBold
                color: pa.principal ? w.app.sobrePrimario : w.app.texto
            }
        }
        MouseArea { id: zonaPa; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pa.clicked() }
    }

    component Pestana: Rectangle {
        id: pe
        property string simbolo
        property string texto
        property bool activo
        signal clicked
        implicitHeight: 30 * w.u
        implicitWidth: filaPe.implicitWidth + 22 * w.u
        radius: 8 * w.u
        color: activo ? w.app.primario : (zonaPe.containsMouse ? w.app.alfa(w.app.texto, 0.10) : "transparent")
        Behavior on color { ColorAnimation { duration: 180 } }
        RowLayout {
            id: filaPe
            anchors.centerIn: parent
            spacing: 6 * w.u
            Text { text: pe.simbolo; font.family: w.app.iconos; font.pixelSize: 16 * w.u; color: pe.activo ? w.app.sobrePrimario : w.app.texto }
            Text { text: pe.texto; font.pixelSize: 12 * w.u; color: pe.activo ? w.app.sobrePrimario : w.app.texto }
        }
        MouseArea { id: zonaPe; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pe.clicked() }
    }

    // ---------------------------------------------------------------- barra de arriba
    Item {
        id: arribaTodo
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 * w.u }
        height: barra.height + mapa.height + pistas.height + 26 * w.u
        opacity: w.ui * w.suave(w.aparecer * 1.6 - 0.2)
        transform: Translate { y: (1 - w.suave(w.aparecer * 1.6 - 0.2)) * -50 * w.u - (1 - w.ui) * 30 * w.u }

        Rectangle {
            id: barra
            width: parent.width
            height: 50 * w.u
            radius: 14 * w.u
            color: w.app.alfa(w.app.fondo, 0.80)
            border.width: 1
            border.color: w.app.alfa(w.app.texto, 0.08)
            RowLayout {
                anchors { fill: parent; leftMargin: 14 * w.u; rightMargin: 10 * w.u }
                spacing: 6 * w.u
                Text { text: "wallpaper"; font.family: w.app.iconos; font.pixelSize: 22 * w.u; color: w.app.primario }
                ColumnLayout {
                    spacing: 0
                    Text { text: "Fondos"; font.pixelSize: 15 * w.u; font.weight: Font.DemiBold; color: w.app.texto }
                    Text {
                        text: (w.items.length ? (w.actual + 1) + " de " + w.items.length + (w.app.hayMas && w.app.fuente < 2 ? "+" : "") : "0")
                              + " · " + w.app.nombreFuente(w.app.fuente)
                        font.pixelSize: 10.5 * w.u
                        color: w.app.sutil
                    }
                }
                Item { Layout.fillWidth: true }
                Repeater {
                    model: [[3, "folder", "Mis fondos"], [4, "favorite", "Favoritos"], [0, "movie", "MotionBGs"],
                            [1, "public", "Wikimedia"], [2, "touch_app", "Interactivos"]]
                    delegate: Pestana {
                        required property var modelData
                        simbolo: modelData[1]
                        texto: modelData[2] + (modelData[0] === 3 ? " " + w.app.locales.length
                                             : modelData[0] === 4 ? " " + w.app.ajustes.favoritos.length : "")
                        activo: w.app.fuente === modelData[0]
                        onClicked: w.fuente(modelData[0])
                    }
                }
                Item { implicitWidth: 10 * w.u }
                TextField {
                    id: campo
                    implicitWidth: 270 * w.u
                    implicitHeight: 32 * w.u
                    font.pixelSize: 12 * w.u
                    placeholderText: w.app.fuente < 2 ? "Buscar en " + w.app.nombreFuente(w.app.fuente) + " (inglés)   /" : "Filtrar   /"
                    color: w.app.texto
                    placeholderTextColor: w.app.sutil
                    leftPadding: 30 * w.u
                    background: Rectangle {
                        radius: 9 * w.u
                        color: w.app.alfa(w.app.texto, campo.activeFocus ? 0.12 : 0.06)
                        border.width: campo.activeFocus ? 1 : 0
                        border.color: w.app.primario
                        Text { x: 9 * w.u; anchors.verticalCenter: parent.verticalCenter; text: "search"; font.family: w.app.iconos; font.pixelSize: 16 * w.u; color: w.app.sutil }
                    }
                    onAccepted: {
                        if (w.app.fuente < 2) { w.app.buscar(text); w.ir(0, true) }
                        else w.filtro = text
                        teclas.forceActiveFocus()
                    }
                    onTextChanged: if (w.app.fuente >= 2) w.filtro = text
                    Keys.onEscapePressed: teclas.forceActiveFocus()
                    Keys.onUpPressed: teclas.forceActiveFocus()
                    Keys.onDownPressed: teclas.forceActiveFocus()
                }
                Pastilla { simbolo: "tune"; lleno: w.ajustesAbiertos; onClicked: w.ajustesAbiertos = !w.ajustesAbiertos }
                Pastilla { simbolo: "visibility"; onClicked: w.vistazo = true }
                Pastilla { simbolo: "close"; onClicked: w.cerrar() }
            }
        }

        // Mapa: una marca por fondo con su color primario; clic para saltar
        Item {
            id: mapa
            anchors { top: barra.bottom; topMargin: 10 * w.u; left: parent.left; right: parent.right; leftMargin: 8 * w.u; rightMargin: 8 * w.u }
            height: 4 * w.u
            readonly property real ancho: indices.count ? width / indices.count : width
            Rectangle { anchors.fill: parent; radius: height / 2; color: w.app.alfa(w.app.texto, 0.10) }
            Repeater {
                model: indices.count <= 400 ? indices : 0
                delegate: Rectangle {
                    required property int i
                    readonly property var pal: w.app.paletaDe(w.items[i])
                    visible: !!pal
                    x: i * mapa.ancho
                    width: Math.max(1, mapa.ancho - 1)
                    height: parent.height
                    color: pal ? pal.primario : "transparent"
                    opacity: 0.9
                }
            }
            Rectangle {
                width: Math.max(10 * w.u, mapa.ancho)
                height: 10 * w.u
                radius: 3 * w.u
                anchors.verticalCenter: parent.verticalCenter
                x: w.posicion * mapa.ancho + mapa.ancho / 2 - width / 2
                color: w.app.texto
                border.width: 2 * w.u
                border.color: w.app.fondo
            }
            MouseArea {
                anchors { fill: parent; topMargin: -8 * w.u; bottomMargin: -8 * w.u }
                cursorShape: Qt.PointingHandCursor
                onClicked: m => w.ir(Math.floor(m.x / mapa.ancho))
            }
        }

        Rectangle {        // ayuda de teclas
            id: pistas
            anchors { top: mapa.bottom; topMargin: 12 * w.u; horizontalCenter: parent.horizontalCenter }
            width: filaPistas.implicitWidth + 24 * w.u
            height: 26 * w.u
            radius: height / 2
            color: w.app.alfa(w.app.fondo, 0.62)
            Row {
                id: filaPistas
                anchors.centerIn: parent
                spacing: 14 * w.u
                Repeater {
                    model: [["← →", "recorrer"], ["↑ ↓", "fuente"], ["Enter", "aplicar"], ["Espacio", "vistazo"], ["R", "al azar"],
                            ["F", "favorito"], ["D", "descargar"], ["/", "buscar"], ["Esc", "cerrar"]]
                    delegate: Row {
                        required property var modelData
                        spacing: 5 * w.u
                        Text { text: modelData[0]; font.pixelSize: 11 * w.u; font.weight: Font.DemiBold; color: w.app.texto }
                        Text { text: modelData[1]; font.pixelSize: 11 * w.u; color: w.app.sutil }
                    }
                }
            }
        }

        Rectangle {        // avisos
            anchors { top: pistas.bottom; topMargin: 10 * w.u; horizontalCenter: parent.horizontalCenter }
            width: Math.min(parent.width * 0.6, aviso.implicitWidth + 28 * w.u)
            height: aviso.implicitHeight + 14 * w.u
            radius: 12 * w.u
            color: w.app.error ? w.app.rojo : w.app.alfa(w.app.fondo, 0.9)
            opacity: w.app.mensaje ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: 250 } }
            Text {
                id: aviso
                anchors.centerIn: parent
                width: Math.min(implicitWidth, parent.parent.width * 0.6 - 28 * w.u)
                text: w.app.mensaje
                wrapMode: Text.Wrap
                font.pixelSize: 12 * w.u
                color: w.app.error ? "white" : w.app.texto
            }
        }
    }

    // ---------------------------------------------------------------- ajustes
    AjustesFondos {
        app: w.app
        u: w.u
        anchors { right: parent.right; rightMargin: 24 * w.u; top: parent.top; topMargin: 72 * w.u }
        z: 3000
        visible: opacity > 0
        opacity: w.ajustesAbiertos && !w.vistazo ? 1 : 0
        scale: w.ajustesAbiertos ? 1 : 0.94
        transformOrigin: Item.TopRight
        Behavior on opacity { NumberAnimation { duration: w.dur(200) } }
        Behavior on scale { NumberAnimation { duration: w.dur(260); easing.type: Easing.OutCubic } }
    }
}
