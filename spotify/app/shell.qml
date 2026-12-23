//@ pragma UseQApplication
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Effects
import QtQuick.Layouts
import QtMultimedia
import Quickshell
import Quickshell.Io
import Quickshell.Widgets
import Quickshell.Services.Mpris

// «Música»: app aparte (qs -c lalo-musica). Reproductor a pantalla completa: detrás, el video oficial de la canción
// (YouTube, mudo y sincronizado); reloj grande, fila y playlists en vidrio a la izquierda, letras al centro y una barra
// de controles flotante con búsqueda en Spotify, YouTube Music, YouTube y SoundCloud.
// Spotify suena en su app (oculta); lo demás en mpv (musica.py). Los controles van por MPRIS.
ShellRoot {
    id: root

    readonly property string home: Quickshell.env("HOME")
    readonly property string config: Quickshell.env("XDG_CONFIG_HOME") || home + "/.config"
    readonly property string lw: config + "/lalo-widgets"
    readonly property string iconos: "Material Symbols Rounded"

    // ---------------------------------------------------------------- colores de end-4 (en vivo)
    property var c: ({})
    function col(n, d) { return c[n] ?? d }
    readonly property color primario: col("primary", "#b0c6ff")
    readonly property color sobrePrimario: col("on_primary", "#152e60")
    readonly property color superficie: col("surface_container_low", "#1a1b21")
    readonly property color rojo: col("error", "#ffb4ab")
    readonly property color blanco: "#ffffff"
    readonly property color tenue: Qt.rgba(1, 1, 1, 0.62)
    FileView {
        path: (Quickshell.env("XDG_STATE_HOME") || root.home + "/.local/state") + "/quickshell/user/generated/colors.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { try { root.c = JSON.parse(text()) } catch (e) {} }
    }

    // ---------------------------------------------------------------- modo (normal / optimizado) y ajustes
    property bool optimizado: false
    FileView {
        path: root.lw + "/modo"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: root.optimizado = text().trim() === "optimizado"
        onLoadFailed: root.optimizado = false
    }
    property var ajustes: ({ video: true, letras: true, origen: "todos" })
    property bool ajustesListos: false
    function ajuste(k, v) { const a = Object.assign({}, ajustes); a[k] = v; ajustes = a; archivoAjustes.setText(JSON.stringify(a)) }
    FileView {
        id: archivoAjustes
        path: root.lw + "/musica.json"
        onLoaded: { try { root.ajustes = Object.assign({}, root.ajustes, JSON.parse(text())) } catch (e) {} root.ajustesListos = true }
        onLoadFailed: root.ajustesListos = true
    }
    readonly property bool conVideo: ajustes.video !== false
    readonly property bool conLetras: ajustes.letras !== false
    readonly property bool conCaratulas: ajustes.caratulas !== false
    readonly property bool conVidrio: !optimizado            // en la ASUS: paneles opacos, sin desenfoque en vivo

    // ---------------------------------------------------------------- reproductor (MPRIS: Spotify o mpv)
    function esSpotify(p) { return !!p && ((p.identity ?? "") + (p.dbusName ?? "")).toLowerCase().includes("spotify") }
    // el mpv de la app (otros mpv, p. ej. un video local, no cuentan): reproduce YouTube o SoundCloud
    function esMpv(p) {
        return !!p && ((p.identity ?? "") + (p.dbusName ?? "")).toLowerCase().includes("mpv")
               && /youtube\.com|youtu\.be|soundcloud\.com|sndcdn\.com/.test(String(p.metadata?.["xesam:url"] ?? ""))
    }
    property string preferido: "spotify"                     // el último origen que se usó desde la app
    readonly property MprisPlayer jugador: {
        const ps = Mpris.players.values.filter(p => esSpotify(p) || esMpv(p))
        return ps.find(p => p.isPlaying) ?? ps.find(p => preferido === "spotify" ? esSpotify(p) : esMpv(p)) ?? ps[0] ?? null
    }
    readonly property bool enSpotify: esSpotify(jugador)
    readonly property string titulo: actualMpv?.titulo || jugador?.trackTitle || ""
    readonly property string artista: actualMpv?.artista || jugador?.trackArtist || ""
    readonly property string portada: (enSpotify ? jugador?.trackArtUrl : actualMpv?.imagen || jugador?.trackArtUrl) || ""
    readonly property real largo: jugador?.length > 0 ? jugador.length : (actualMpv?.ms ?? 0) / 1000
    readonly property string uriSpotify: {
        const id = String(jugador?.metadata?.["mpris:trackid"] ?? "")
        const m = id.match(/track[\/:]([A-Za-z0-9]+)/)
        return enSpotify && m ? "spotify:track:" + m[1] : ""
    }
    // en mpv, la canción de la fila (con artista y portada buenos); el título de MPRIS es el del video
    readonly property var actualMpv: esMpv(jugador) && filaMpv.fila && filaMpv.fila.length ? filaMpv.fila[filaMpv.actual] ?? null : null
    readonly property string claveCancion: (artista + "|" + titulo).toLowerCase()
    Timer {
        running: root.jugador?.isPlaying ?? false
        interval: 500; repeat: true
        onTriggered: root.jugador.positionChanged()
    }

    // ---------------------------------------------------------------- procesos
    property string aviso: ""
    property bool avisoError: false
    function avisar(t, e) { aviso = t; avisoError = !!e; olvidar.restart() }
    Timer { id: olvidar; interval: 6000; onTriggered: root.aviso = "" }
    function py(nombre) { return root.lw + "/" + nombre }
    function legible(e) {
        if (/confirm you.re not a bot|Sign in to/i.test(e)) return "YouTube pidió comprobar que no eres un robot; intenta en un momento"
        if (/Video unavailable|not available/i.test(e)) return "Ese video no está disponible"
        return e.replace(/^ERROR: (\[[^\]]*\] )*/, "")
    }

    component Orden: Process {
        id: o
        property var alTerminar: null
        property var siguiente: null              // si llega otra mientras corre, se lanza al terminar
        property bool silenciosa: false           // sus errores no se avisan (p. ej. el video: lo dice su etiqueta)
        function lanzar(cmd, f) { if (running) { siguiente = [cmd, f]; return } alTerminar = f; command = cmd; running = true }
        stdout: StdioCollector {
            onStreamFinished: {
                let r = null
                try { r = JSON.parse(text) } catch (e) { r = { error: "Respuesta ilegible" } }
                if (r && r.error && !o.silenciosa) root.avisar(root.legible(r.error), true)
                if (o.alTerminar) o.alTerminar(r ?? {})
                if (o.siguiente) { const s = o.siguiente; o.siguiente = null; Qt.callLater(() => o.lanzar(s[0], s[1])) }
            }
        }
    }
    Orden { id: pBuscar }
    Orden { id: pAccion }
    Orden { id: pFila }
    Orden { id: pListas }
    Orden { id: pVideo; silenciosa: true }
    Orden { id: pLetras; silenciosa: true }
    Orden { id: pGusta; silenciosa: true }

    // búsqueda
    property string texto: ""
    property var resultados: null                // {spotify: [...], ytmusic: [...], ...}
    property var erroresBusqueda: ({})
    property bool buscando: false
    readonly property var origenes: [
        { id: "todos", nombre: "Automático", simbolo: "auto_awesome", color: "#ffffff" },
        { id: "spotify", nombre: "Spotify", simbolo: "graphic_eq", color: "#1ed760" },
        { id: "ytmusic", nombre: "YouTube Music", simbolo: "album", color: "#ff3d3d" },
        { id: "youtube", nombre: "YouTube", simbolo: "smart_display", color: "#ff0033" },
        { id: "soundcloud", nombre: "SoundCloud", simbolo: "cloud", color: "#ff7700" }]
    function origen(id) { return origenes.find(o => o.id === id) ?? origenes[0] }
    function buscar(t) {
        texto = t.trim()
        if (!texto) { resultados = null; return }
        buscando = true
        pBuscar.lanzar(["python3", py("musica.py"), "buscar", texto, ajustes.origen ?? "todos"], r => {
            root.buscando = false
            root.resultados = r.resultados ?? null
            root.erroresBusqueda = r.errores ?? {}
        })
    }
    function reproducir(cancion) {
        preferido = cancion.origen === "spotify" ? "spotify" : "mpv"
        avisar("Reproduciendo «" + cancion.titulo + "»…")
        pAccion.lanzar(["python3", py("musica.py"), "reproducir", cancion.uri, JSON.stringify(cancion)], r => {
            if (r.fila) root.filaMpv = { fila: r.fila, actual: 0 }
            refrescarFila.restart()
        })
    }
    function encolar(cancion) {
        pAccion.lanzar(["python3", py("musica.py"), "encolar", cancion.uri, JSON.stringify(cancion)], r => {
            if (!r.error) root.avisar("En la fila: «" + cancion.titulo + "»")
            refrescarFila.restart()
        })
    }
    function reproducirSpotify(uri, contexto) {
        preferido = "spotify"
        pAccion.lanzar(["python3", py("musica.py"), "mpv", "pausa"], () =>
            pAccion.lanzar(["python3", py("spotify.py"), "reproducir", uri, contexto ?? ""], () => refrescarFila.restart()))
    }

    // fila: la de Spotify (API) o la de mpv (musica.py)
    property var filaSpotify: []
    property var filaMpv: ({ fila: [], actual: 0 })
    function cargarFila() {
        if (enSpotify) pFila.lanzar(["python3", py("spotify.py"), "fila"], r => root.filaSpotify = r.fila ?? [])
        else pFila.lanzar(["python3", py("musica.py"), "fila"], r => { if (r.fila) root.filaMpv = r })
    }
    Timer { id: refrescarFila; interval: 1500; onTriggered: root.cargarFila() }
    onClaveCancionChanged: { refrescarFila.restart(); cargarVideo(); cargarLetras(); gusta = false; leerGusta.restart() }
    onEnSpotifyChanged: refrescarFila.restart()
    // mpv cambió de canción (siguiente, anterior o terminó): leer en qué lugar de la fila va
    readonly property string pistaMpris: String(jugador?.metadata?.["xesam:url"] ?? "") + "|" + (jugador?.trackTitle ?? "")
    onPistaMprisChanged: if (!enSpotify) Qt.callLater(cargarFila)

    // carátulas de la lista que suena (carrusel 3D): la actual al centro, las que siguen a la derecha
    readonly property var caratulas: {
        if (enSpotify)
            return titulo ? [{ titulo: titulo, artista: artista, imagen: portada, uri: uriSpotify }].concat(filaSpotify) : []
        return esMpv(jugador) ? (filaMpv.fila ?? []) : []
    }
    readonly property int caratulaActual: enSpotify ? 0 : Math.max(0, filaMpv.actual ?? 0)
    function irA(i) {
        const n = i - caratulaActual
        if (n === 0) return
        if (enSpotify) { if (n > 0) pAccion.lanzar(["python3", py("spotify.py"), "saltar", String(n)], () => refrescarFila.restart()) }
        else pAccion.lanzar(["python3", py("musica.py"), "mpv", "ir", String(i)], () => cargarFila())
    }

    // playlists de Spotify
    property var listas: []
    property var listaAbierta: null              // {id, nombre, canciones}
    function cargarListas() { pListas.lanzar(["python3", py("spotify.py"), "playlists"], r => root.listas = r.playlists ?? []) }
    function abrirLista(l) {
        listaAbierta = { id: l.id, uri: l.uri, nombre: l.nombre, canciones: [], cargando: true }
        pListas.lanzar(["python3", py("spotify.py"), "playlist", l.id], r => {
            if (root.listaAbierta && root.listaAbierta.id === l.id)
                root.listaAbierta = Object.assign({}, root.listaAbierta, { canciones: r.canciones ?? [], cargando: false })
        })
    }

    // me gusta (solo Spotify)
    property bool gusta: false
    Timer {
        id: leerGusta; interval: 1200
        onTriggered: if (root.uriSpotify) pGusta.lanzar(["python3", py("spotify.py"), "gusta", root.uriSpotify],
                                                        r => root.gusta = !!(r.gusta ?? r.si))
    }
    function alternarGusta() {
        if (!uriSpotify) return
        gusta = !gusta
        pGusta.lanzar(["python3", py("spotify.py"), "megusta", uriSpotify, gusta ? "1" : "0"], () => {})
    }

    // ---------------------------------------------------------------- video oficial de fondo
    property string videoUrl: ""
    property string videoClave: ""
    property string videoEstado: ""              // "", buscando, sin, listo, error
    function cargarVideo() {
        videoUrl = ""
        if (!conVideo || !titulo) { videoEstado = ""; return }
        videoEstado = "buscando"
        const clave = claveCancion
        const uri = actualMpv?.uri ?? ""
        pVideo.lanzar(["python3", py("musica.py"), "video", artista, titulo, String(Math.round(largo * 1000)), uri], r => {
            if (clave !== root.claveCancion) return
            root.videoClave = clave
            root.videoUrl = r.url ?? ""
            root.videoEstado = r.url ? "listo" : (r.error ? "error" : "sin")
        })
    }
    onConVideoChanged: cargarVideo()

    // ---------------------------------------------------------------- letras (LRCLIB; copia de lyrics.py de Multimedia)
    property var lineas: []
    property int lineaActual: -1
    function cargarLetras() {
        lineas = []; lineaActual = -1
        if (!conLetras || !titulo) return
        const clave = claveCancion
        pLetras.lanzar(["python3", py("musica-letras.py"), "--title=" + titulo, "--artist=" + artista,
                        "--album=" + (jugador?.trackAlbum ?? ""), "--player=" + (enSpotify ? "spotify" : "mpv"),
                        "--duration=" + Math.round(largo), "--key=" + clave], r => {
            if (r.key === root.claveCancion) root.lineas = r.synced ?? []
        })
    }
    onConLetrasChanged: cargarLetras()
    Timer {
        running: root.lineas.length > 0 && ventana.visible
        interval: 200; repeat: true
        onTriggered: {
            const t = (root.jugador?.position ?? 0) + 0.25
            let i = -1
            while (i + 1 < root.lineas.length && root.lineas[i + 1][0] <= t) i++
            root.lineaActual = i
        }
    }

    IpcHandler {
        target: "musica"
        function abrir(): void { ventana.visible = true }
        function buscar(t: string): void { ventana.visible = true; root.buscar(t) }
    }

    function tiempo(s) { s = Math.max(0, Math.floor(s)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0") }

    // ---------------------------------------------------------------- piezas
    component Simbolo: Text {
        font.family: root.iconos
        font.pixelSize: 22
        color: root.blanco
    }
    component BotonRedondo: Rectangle {
        id: b
        property string simbolo
        property int tam: 40
        property bool activo: false
        property bool relleno: false
        signal clicked
        implicitWidth: tam; implicitHeight: tam
        radius: tam / 2
        color: activo ? root.primario : zona.containsMouse ? Qt.rgba(1, 1, 1, 0.16) : relleno ? Qt.rgba(1, 1, 1, 0.1) : "transparent"
        opacity: enabled ? 1 : 0.4
        Simbolo {
            anchors.centerIn: parent
            text: b.simbolo
            font.pixelSize: b.tam * 0.55
            color: b.activo ? root.sobrePrimario : root.blanco
            font.variableAxes: ({ FILL: b.activo || b.relleno ? 1 : 0 })
        }
        MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (b.enabled) b.clicked() }
        scale: zona.pressed ? 0.92 : 1
        Behavior on scale { NumberAnimation { duration: 90 } }
    }
    // Vidrio: lo que hay detrás desenfocado + capa oscura translúcida + borde claro (como en la barra)
    component Vidrio: Item {
        id: v
        property real radio: 24
        property real tinte: root.conVidrio ? 0.38 : 0.82
        Item {
            anchors.fill: parent
            visible: root.conVidrio
            layer.enabled: root.conVidrio
            layer.effect: MultiEffect {
                maskEnabled: true
                maskSource: mascara
            }
            ShaderEffectSource {
                id: trozo
                anchors.fill: parent
                sourceItem: root.conVidrio ? fondo : null
                sourceRect: root.conVidrio ? Qt.rect(v.mapToItem(fondo, 0, 0).x, v.mapToItem(fondo, 0, 0).y, v.width, v.height) : Qt.rect(0, 0, 0, 0)
                visible: false
                live: true
            }
            MultiEffect {
                anchors.fill: parent
                source: trozo
                blurEnabled: true
                blur: 1
                blurMax: 48
                saturation: 0.2
            }
        }
        Item {
            id: mascara
            anchors.fill: parent
            visible: false
            layer.enabled: true
            Rectangle { anchors.fill: parent; radius: v.radio; color: "black" }
        }
        Rectangle {
            anchors.fill: parent
            radius: v.radio
            color: Qt.rgba(0.04 + root.primario.r * 0.06, 0.04 + root.primario.g * 0.06, 0.05 + root.primario.b * 0.06, v.tinte)
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, 0.14)
        }
    }
    component Portada: ClippingRectangle {
        id: p
        property string fuente
        property real radio: 8
        radius: radio
        color: Qt.rgba(1, 1, 1, 0.08)
        Image {
            id: imagenPortada
            anchors.fill: parent
            source: p.fuente
            fillMode: Image.PreserveAspectCrop
            asynchronous: true
            sourceSize.width: 320
        }
        Simbolo { anchors.centerIn: parent; visible: imagenPortada.status !== Image.Ready; text: "music_note"; color: root.tenue }
    }
    // Fila de canción para la fila y las playlists
    component FilaCancion: Rectangle {
        id: f
        property var cancion
        property bool sonando: false
        signal elegir
        width: ListView.view ? ListView.view.width : 300
        height: 54
        radius: 12
        color: sonando ? Qt.rgba(1, 1, 1, 0.18) : zf.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
        RowLayout {
            anchors { fill: parent; leftMargin: 8; rightMargin: 10 }
            spacing: 10
            Portada { fuente: f.cancion?.imagen ?? ""; implicitWidth: 40; implicitHeight: 40; radio: 6 }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                Text { Layout.fillWidth: true; text: f.cancion?.titulo ?? ""; color: root.blanco; font.pixelSize: 13; font.weight: Font.Medium; elide: Text.ElideRight }
                Text { Layout.fillWidth: true; text: f.cancion?.artista ?? ""; color: root.tenue; font.pixelSize: 11; elide: Text.ElideRight }
            }
            Simbolo { visible: f.sonando; text: "graphic_eq"; font.pixelSize: 18; color: root.primario }
        }
        MouseArea { id: zf; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: f.elegir() }
    }

    // ================================================================ ventana
    FloatingWindow {
        id: ventana
        visible: true
        title: "Música"
        color: "black"
        implicitWidth: 1500
        implicitHeight: 880
        onVisibleChanged: if (!visible) Qt.quit()

        Component.onCompleted: { root.cargarFila(); root.cargarListas() }

        Item {
            id: escena
            anchors.fill: parent
            focus: true
            Keys.onPressed: e => {
                if (e.key === Qt.Key_Escape) { if (root.resultados) root.resultados = null; else if (root.listaAbierta) root.listaAbierta = null }
                else if (e.key === Qt.Key_Space && !campo.activeFocus) { root.jugador?.togglePlaying(); e.accepted = true }
                else if (e.key === Qt.Key_Slash || (e.key === Qt.Key_F && (e.modifiers & Qt.ControlModifier))) { campo.forceActiveFocus(); e.accepted = true }
            }

            // ------------------------------------------------ fondo: video oficial o portada
            Item {
                id: fondo
                anchors.fill: parent

                Image {      // portada desenfocada, con un movimiento lento (si no hay video)
                    id: portadaFondo
                    anchors.centerIn: parent
                    width: parent.width * 1.15; height: parent.height * 1.15
                    source: root.portada
                    fillMode: Image.PreserveAspectCrop
                    asynchronous: true
                    sourceSize.width: 640
                    opacity: video.visible ? 0 : 1
                    layer.enabled: true
                    layer.effect: MultiEffect { blurEnabled: true; blur: 1; blurMax: 64; saturation: 0.25; brightness: -0.15 }
                    SequentialAnimation on scale {
                        running: !root.optimizado && !video.visible && ventana.visible
                        loops: Animation.Infinite
                        NumberAnimation { from: 1; to: 1.08; duration: 14000; easing.type: Easing.InOutSine }
                        NumberAnimation { from: 1.08; to: 1; duration: 14000; easing.type: Easing.InOutSine }
                    }
                }

                MediaPlayer {
                    id: reproductorVideo
                    source: root.videoUrl
                    videoOutput: video
                    loops: MediaPlayer.Infinite
                    // sin audioOutput: el video va mudo, el sonido es el de Spotify o mpv
                    onMediaStatusChanged: if (mediaStatus === MediaPlayer.LoadedMedia || mediaStatus === MediaPlayer.BufferedMedia) sync.ajustar(true)
                    onErrorOccurred: (e, t) => { root.videoEstado = "error"; console.log("video:", t) }
                }
                VideoOutput {
                    id: video
                    anchors.fill: parent
                    fillMode: VideoOutput.PreserveAspectCrop
                    visible: root.conVideo && root.videoUrl !== "" && reproductorVideo.hasVideo
                             && reproductorVideo.playbackState !== MediaPlayer.StoppedState
                    opacity: visible ? 1 : 0
                    Behavior on opacity { NumberAnimation { duration: 600 } }
                }
                Timer {     // el video sigue a la canción: misma posición (±1.2 s) y pausa con ella
                    id: sync
                    running: root.videoUrl !== "" && ventana.visible
                    interval: 2000; repeat: true
                    onTriggered: ajustar(false)
                    function ajustar(forzar) {
                        const sonando = root.jugador?.isPlaying ?? false
                        if (!sonando) { if (reproductorVideo.playbackState === MediaPlayer.PlayingState) reproductorVideo.pause(); return }
                        if (reproductorVideo.playbackState !== MediaPlayer.PlayingState) reproductorVideo.play()
                        const dur = reproductorVideo.duration
                        let meta = (root.jugador?.position ?? 0) * 1000
                        if (dur > 0) meta = meta % dur
                        if (forzar || Math.abs(reproductorVideo.position - meta) > 1200) reproductorVideo.position = meta
                    }
                }
                Connections {
                    target: root.jugador
                    function onIsPlayingChanged() { sync.ajustar(false) }
                }

                // oscurecer arriba y abajo para que se lea el texto
                Rectangle {
                    anchors.fill: parent
                    gradient: Gradient {
                        GradientStop { position: 0; color: Qt.rgba(0, 0, 0, 0.55) }
                        GradientStop { position: 0.3; color: Qt.rgba(0, 0, 0, 0.1) }
                        GradientStop { position: 0.7; color: Qt.rgba(0, 0, 0, 0.15) }
                        GradientStop { position: 1; color: Qt.rgba(0, 0, 0, 0.7) }
                    }
                }
            }

            // ------------------------------------------------ reloj
            Column {
                anchors { top: parent.top; topMargin: 26; horizontalCenter: parent.horizontalCenter }
                spacing: -6
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: Qt.locale("es_MX").toString(reloj.ahora, "dddd d 'de' MMMM")
                    color: root.tenue
                    font.pixelSize: 15
                    font.weight: Font.Medium
                }
                Text {
                    id: hora
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: Qt.formatTime(reloj.ahora, "h:mm")
                    color: root.blanco
                    font.pixelSize: Math.min(170, escena.height * 0.19)
                    font.weight: Font.DemiBold
                    font.letterSpacing: -4
                    transform: Scale { origin.x: hora.width / 2; xScale: 0.68 }     // letra alta y angosta
                    layer.enabled: true
                    layer.effect: MultiEffect { shadowEnabled: true; shadowBlur: 0.8; shadowOpacity: 0.5 }
                }
                QtObject {
                    id: reloj
                    property date ahora: new Date()
                }
                Timer { interval: 5000; running: true; repeat: true; onTriggered: reloj.ahora = new Date() }
            }

            // ------------------------------------------------ letras al centro
            Item {
                id: letras
                anchors { left: panel.right; right: parent.right; top: parent.top; bottom: carrusel.visible ? carrusel.top : barra.top
                          leftMargin: 40; rightMargin: 60; topMargin: escena.height * (carrusel.visible ? 0.22 : 0.3) }
                visible: root.conLetras && root.lineas.length > 0 && !root.resultados
                Column {
                    anchors.centerIn: parent
                    width: parent.width
                    spacing: 14
                    Repeater {
                        model: carrusel.visible ? [0] : [-1, 0, 1]
                        Text {
                            id: linea
                            required property int modelData
                            readonly property int indice: root.lineaActual + modelData
                            width: parent.width
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.WordWrap
                            text: indice >= 0 && indice < root.lineas.length ? root.lineas[indice][1] : ""
                            color: root.blanco
                            opacity: modelData === 0 ? 1 : 0.35
                            font.pixelSize: modelData === 0 ? Math.min(carrusel.visible ? 44 : 64, escena.width * (carrusel.visible ? 0.024 : 0.035)) : 24
                            font.weight: modelData === 0 ? Font.Black : Font.DemiBold
                            layer.enabled: modelData === 0
                            layer.effect: MultiEffect { shadowEnabled: true; shadowBlur: 1; shadowOpacity: 0.7; blurEnabled: false }
                            Behavior on text {
                                enabled: !root.optimizado
                                SequentialAnimation {
                                    ParallelAnimation {
                                        NumberAnimation { target: linea; property: "opacity"; to: 0; duration: 120 }
                                        NumberAnimation { target: linea; property: "scale"; to: 0.94; duration: 120 }
                                    }
                                    PropertyAction {}
                                    ParallelAnimation {
                                        NumberAnimation { target: linea; property: "opacity"; to: linea.modelData === 0 ? 1 : 0.35; duration: 260 }
                                        NumberAnimation { target: linea; property: "scale"; from: 1.06; to: 1; duration: 320; easing.type: Easing.OutBack }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // ------------------------------------------------ carátulas de la lista, una tras otra (carrusel 3D)
            PathView {
                id: carrusel
                anchors { left: panel.right; right: parent.right; bottom: barra.top; leftMargin: 10; rightMargin: 10; bottomMargin: 34 }
                height: Math.min(330, escena.height * 0.33)
                visible: root.conCaratulas && root.caratulas.length > 1 && !root.resultados
                opacity: visible ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 300 } }
                model: root.caratulas
                pathItemCount: root.optimizado ? 5 : 7
                preferredHighlightBegin: 0.5
                preferredHighlightEnd: 0.5
                highlightRangeMode: PathView.StrictlyEnforceRange
                highlightMoveDuration: 550
                snapMode: PathView.SnapToItem
                interactive: count > 1
                readonly property real lado: height * 0.66          // tamaño de la carátula del centro
                // la lista sigue a la canción; si la mueves (rueda o arrastre) vuelve sola a la que suena
                property bool tocado: false
                onMovementStarted: { tocado = true; volver.restart() }
                // al llegar la lista (o cambiar) se coloca en la que suena sin animar; al cambiar de canción, se desliza
                function centrar() { if (!tocado && count > 0) positionViewAtIndex(Math.min(root.caratulaActual, count - 1), PathView.Center) }
                onCountChanged: Qt.callLater(centrar)
                Component.onCompleted: Qt.callLater(centrar)
                Connections {
                    target: root
                    function onCaratulaActualChanged() { if (!carrusel.tocado) carrusel.currentIndex = root.caratulaActual }
                    function onCaratulasChanged() { Qt.callLater(carrusel.centrar) }
                }
                Timer { id: volver; interval: 5000; onTriggered: { carrusel.tocado = false; carrusel.currentIndex = root.caratulaActual } }
                WheelHandler {
                    onWheel: e => { carrusel.tocado = true; volver.restart(); e.angleDelta.y + e.angleDelta.x < 0 ? carrusel.incrementCurrentIndex() : carrusel.decrementCurrentIndex() }
                }
                // juntas: las de los lados se enciman un poco, como en la referencia
                path: Path {
                    startX: carrusel.width / 2 - carrusel.lado * 2; startY: carrusel.height / 2
                    PathAttribute { name: "escala"; value: 0.62 }
                    PathAttribute { name: "giro"; value: 48 }
                    PathAttribute { name: "capa"; value: 0 }
                    PathLine { x: carrusel.width / 2 - carrusel.lado * 0.72; y: carrusel.height / 2 }
                    PathPercent { value: 0.357 }
                    PathAttribute { name: "escala"; value: 0.82 }
                    PathAttribute { name: "giro"; value: 32 }
                    PathAttribute { name: "capa"; value: 5 }
                    PathLine { x: carrusel.width / 2; y: carrusel.height / 2 }
                    PathPercent { value: 0.5 }
                    PathAttribute { name: "escala"; value: 1 }
                    PathAttribute { name: "giro"; value: 0 }
                    PathAttribute { name: "capa"; value: 10 }
                    PathLine { x: carrusel.width / 2 + carrusel.lado * 0.72; y: carrusel.height / 2 }
                    PathPercent { value: 0.643 }
                    PathAttribute { name: "escala"; value: 0.82 }
                    PathAttribute { name: "giro"; value: -32 }
                    PathAttribute { name: "capa"; value: 5 }
                    PathLine { x: carrusel.width / 2 + carrusel.lado * 2; y: carrusel.height / 2 }
                    PathAttribute { name: "escala"; value: 0.62 }
                    PathAttribute { name: "giro"; value: -48 }
                    PathAttribute { name: "capa"; value: 0 }
                }
                delegate: Item {
                    id: tarjetaLista
                    required property var modelData
                    required property int index
                    readonly property bool suena: index === root.caratulaActual
                    readonly property bool alCentro: PathView.isCurrentItem
                    width: carrusel.lado
                    height: carrusel.lado + 62
                    scale: PathView.escala ?? 0.6
                    z: PathView.capa ?? 0
                    opacity: 0.35 + 0.65 * Math.max(0, ((PathView.escala ?? 0.6) - 0.6) / 0.4)
                    transform: Rotation {
                        origin.x: tarjetaLista.width / 2; origin.y: tarjetaLista.height / 2
                        axis { x: 0; y: 1; z: 0 }
                        angle: tarjetaLista.PathView.giro ?? 0
                    }
                    ClippingRectangle {
                        id: marco
                        anchors.fill: parent
                        radius: 18
                        color: Qt.rgba(0.06, 0.06, 0.08, 0.9)
                        border.width: tarjetaLista.suena ? 2 : 1
                        border.color: tarjetaLista.suena ? root.primario : Qt.rgba(1, 1, 1, 0.18)
                        Image {
                            id: caratula
                            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
                            height: width
                            source: tarjetaLista.modelData.imagen ?? ""
                            fillMode: Image.PreserveAspectCrop
                            asynchronous: true
                            sourceSize.width: 400
                            layer.enabled: true
                            layer.effect: MultiEffect { maskEnabled: true; maskSource: mascaraCaratula }
                        }
                        Item {
                            id: mascaraCaratula
                            anchors.fill: caratula
                            visible: false
                            layer.enabled: true
                            Rectangle { anchors.fill: parent; radius: 12 }
                        }
                        Simbolo { anchors.centerIn: caratula; visible: caratula.status !== Image.Ready; text: "music_note"; font.pixelSize: 40; color: root.tenue }
                        Rectangle {     // franja de abajo con el color del tema, como en la referencia
                            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                            height: 54
                            gradient: Gradient {
                                GradientStop { position: 0; color: Qt.rgba(root.primario.r * 0.45, root.primario.g * 0.45, root.primario.b * 0.6, 0.55) }
                                GradientStop { position: 1; color: Qt.rgba(root.primario.r * 0.3, root.primario.g * 0.3, root.primario.b * 0.5, 0.95) }
                            }
                            Column {
                                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 12 }
                                spacing: 1
                                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: tarjetaLista.modelData.titulo ?? ""; color: "white"; font.pixelSize: 13; font.weight: Font.DemiBold; elide: Text.ElideRight }
                                Text { width: parent.width; horizontalAlignment: Text.AlignHCenter; text: tarjetaLista.suena ? "Sonando" : (tarjetaLista.modelData.artista ?? ""); color: Qt.rgba(1, 1, 1, 0.7); font.pixelSize: 11; elide: Text.ElideRight }
                            }
                        }
                    }
                    Rectangle {     // brillo de la que suena
                        visible: tarjetaLista.suena && !root.optimizado
                        anchors.fill: parent
                        anchors.margins: -6
                        z: -1
                        radius: 24
                        color: "transparent"
                        border.width: 6
                        border.color: Qt.rgba(root.primario.r, root.primario.g, root.primario.b, 0.25)
                    }
                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        // tocar una de los lados la trae al centro; tocar la del centro la reproduce
                        onClicked: tarjetaLista.alCentro ? root.irA(tarjetaLista.index)
                                                        : (carrusel.tocado = true, volver.restart(), carrusel.currentIndex = tarjetaLista.index)
                        onDoubleClicked: root.irA(tarjetaLista.index)
                    }
                }
            }

            // ------------------------------------------------ panel izquierdo: fila y playlists
            Vidrio {
                id: panel
                anchors { left: parent.left; top: parent.top; bottom: barra.top; leftMargin: 28; topMargin: 90; bottomMargin: 18 }
                width: Math.min(360, escena.width * 0.26)
                property int pestana: 0

                ColumnLayout {
                    anchors { fill: parent; margins: 14 }
                    spacing: 10
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Repeater {
                            model: [["queue_music", "Sonando"], ["library_music", "Playlists"]]
                            Rectangle {
                                id: pest
                                required property var modelData
                                required property int index
                                Layout.fillWidth: true
                                implicitHeight: 34
                                radius: 17
                                color: panel.pestana === index ? Qt.rgba(1, 1, 1, 0.2) : zp.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                                RowLayout {
                                    anchors.centerIn: parent
                                    spacing: 6
                                    Simbolo { text: pest.modelData[0]; font.pixelSize: 18 }
                                    Text { text: pest.modelData[1]; color: root.blanco; font.pixelSize: 13; font.weight: Font.Medium }
                                }
                                MouseArea {
                                    id: zp; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: { panel.pestana = pest.index; if (pest.index === 1 && !root.listas.length) root.cargarListas(); if (pest.index === 0) root.cargarFila() }
                                }
                            }
                        }
                    }

                    // Sonando: la actual y lo que sigue
                    ListView {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        visible: panel.pestana === 0
                        clip: true
                        spacing: 2
                        model: root.enSpotify ? root.filaSpotify : root.filaMpv.fila ?? []
                        delegate: FilaCancion {
                            required property var modelData
                            required property int index
                            cancion: modelData
                            sonando: !root.enSpotify && root.filaMpv.mpv && index === root.filaMpv.actual
                            onElegir: root.enSpotify ? root.reproducirSpotify(modelData.uri, "")
                                      : root.filaMpv.mpv ? pAccion.lanzar(["python3", root.py("musica.py"), "mpv", "ir", String(index)], () => root.cargarFila())
                                      : root.reproducir(modelData)          // fila de antes (mpv cerrado): empieza de nuevo
                        }
                        header: Column {
                            width: ListView.view.width
                            bottomPadding: 8
                            Text { text: root.enSpotify ? "A continuación en Spotify" : root.filaMpv.mpv ? "Fila" : "Última fila (toca una para seguir)"; color: root.tenue; font.pixelSize: 12; leftPadding: 6 }
                        }
                        Text {
                            anchors.centerIn: parent
                            visible: parent.count === 0
                            text: root.jugador ? "La fila está vacía" : "Busca algo abajo para empezar"
                            color: root.tenue; font.pixelSize: 13
                        }
                    }

                    // Playlists (Spotify)
                    ListView {
                        id: vistaListas
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        visible: panel.pestana === 1 && !root.listaAbierta
                        clip: true
                        spacing: 2
                        model: root.listas
                        delegate: FilaCancion {
                            required property var modelData
                            cancion: ({ titulo: modelData.nombre, artista: modelData.total + " canciones", imagen: modelData.imagen })
                            onElegir: root.abrirLista(modelData)
                        }
                        Text {
                            anchors.centerIn: parent
                            visible: parent.count === 0
                            width: parent.width - 20
                            horizontalAlignment: Text.AlignHCenter
                            wrapMode: Text.WordWrap
                            text: "Conecta Spotify en Ajustes → Spotify para ver tus playlists"
                            color: root.tenue; font.pixelSize: 13
                        }
                    }
                    ColumnLayout {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        visible: panel.pestana === 1 && !!root.listaAbierta
                        spacing: 6
                        RowLayout {
                            Layout.fillWidth: true
                            BotonRedondo { simbolo: "arrow_back"; tam: 32; onClicked: root.listaAbierta = null }
                            Text { Layout.fillWidth: true; text: root.listaAbierta?.nombre ?? ""; color: root.blanco; font.pixelSize: 15; font.weight: Font.DemiBold; elide: Text.ElideRight }
                            BotonRedondo { simbolo: "play_arrow"; tam: 32; relleno: true; onClicked: root.reproducirSpotify(root.listaAbierta.uri, "") }
                        }
                        ListView {
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            spacing: 2
                            model: root.listaAbierta?.canciones ?? []
                            delegate: FilaCancion {
                                required property var modelData
                                cancion: modelData
                                sonando: modelData.uri === root.uriSpotify
                                onElegir: root.reproducirSpotify(modelData.uri, root.listaAbierta.uri)
                            }
                            BusyIndicator { anchors.centerIn: parent; running: root.listaAbierta?.cargando ?? false; visible: running }
                        }
                    }
                }
            }

            // ------------------------------------------------ resultados de búsqueda
            Vidrio {
                id: busqueda
                anchors { left: panel.right; right: parent.right; top: parent.top; bottom: barra.top; leftMargin: 22; rightMargin: 28; topMargin: 90; bottomMargin: 18 }
                visible: !!root.resultados || root.buscando
                opacity: visible ? 1 : 0
                Behavior on opacity { NumberAnimation { duration: 200 } }

                RowLayout {
                    id: cabeza
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
                    Text { Layout.fillWidth: true; text: root.buscando ? "Buscando «" + root.texto + "»…" : "Resultados de «" + root.texto + "»"; color: root.blanco; font.pixelSize: 17; font.weight: Font.DemiBold; elide: Text.ElideRight }
                    BotonRedondo { simbolo: "close"; tam: 34; onClicked: root.resultados = null }
                }
                BusyIndicator { anchors.centerIn: parent; running: root.buscando && !root.resultados; visible: running }
                Flickable {
                    anchors { left: parent.left; right: parent.right; top: cabeza.bottom; bottom: parent.bottom; margins: 16; topMargin: 8 }
                    clip: true
                    contentHeight: secciones.implicitHeight
                    ScrollBar.vertical: ScrollBar {}
                    Column {
                        id: secciones
                        width: parent.width
                        spacing: 18
                        Repeater {
                            model: root.resultados ? root.origenes.filter(o => o.id !== "todos" && root.resultados[o.id] !== undefined) : []
                            Column {
                                id: seccion
                                required property var modelData
                                readonly property var lista: root.resultados[modelData.id] ?? []
                                width: secciones.width
                                spacing: 8
                                RowLayout {
                                    spacing: 8
                                    Rectangle { implicitWidth: 10; implicitHeight: 10; radius: 5; color: seccion.modelData.color }
                                    Text { text: seccion.modelData.nombre; color: root.blanco; font.pixelSize: 15; font.weight: Font.DemiBold }
                                    Text {
                                        text: root.erroresBusqueda[seccion.modelData.id] ? "— " + root.erroresBusqueda[seccion.modelData.id]
                                              : seccion.lista.length ? "" : "— sin resultados"
                                        color: root.erroresBusqueda[seccion.modelData.id] ? root.rojo : root.tenue
                                        font.pixelSize: 12
                                        elide: Text.ElideRight
                                        Layout.maximumWidth: secciones.width - 200
                                    }
                                }
                                ListView {
                                    width: parent.width
                                    height: seccion.lista.length ? 218 : 0
                                    orientation: ListView.Horizontal
                                    spacing: 14
                                    clip: true
                                    model: seccion.lista
                                    ScrollBar.horizontal: ScrollBar { policy: ScrollBar.AsNeeded }
                                    delegate: Item {
                                        id: tarjeta
                                        required property var modelData
                                        width: 160; height: 210
                                        Column {
                                            spacing: 6
                                            Item {
                                                width: 160; height: 160
                                                Portada {
                                                    anchors.fill: parent
                                                    fuente: tarjeta.modelData.imagen
                                                    radio: 12
                                                    scale: zt.containsMouse ? 1.04 : 1
                                                    Behavior on scale { NumberAnimation { duration: 140 } }
                                                }
                                                Rectangle {     // avance de 30 s (SoundCloud)
                                                    visible: !!tarjeta.modelData.avance
                                                    anchors { left: parent.left; top: parent.top; margins: 8 }
                                                    width: avanceTxt.implicitWidth + 12; height: 20; radius: 10; color: Qt.rgba(0, 0, 0, 0.6)
                                                    Text { id: avanceTxt; anchors.centerIn: parent; text: "30 s"; color: "white"; font.pixelSize: 11 }
                                                }
                                                Row {
                                                    anchors { right: parent.right; bottom: parent.bottom; margins: 8 }
                                                    spacing: 6
                                                    visible: zt.containsMouse
                                                    BotonRedondo { simbolo: "playlist_add"; tam: 34; relleno: true; onClicked: root.encolar(tarjeta.modelData) }
                                                    BotonRedondo { simbolo: "play_arrow"; tam: 40; activo: true; onClicked: root.reproducir(tarjeta.modelData) }
                                                }
                                            }
                                            Text { width: 160; text: tarjeta.modelData.titulo; color: root.blanco; font.pixelSize: 13; font.weight: Font.Medium; elide: Text.ElideRight }
                                            Text { width: 160; text: tarjeta.modelData.artista + (tarjeta.modelData.ms ? " · " + root.tiempo(tarjeta.modelData.ms / 1000) : ""); color: root.tenue; font.pixelSize: 11; elide: Text.ElideRight }
                                        }
                                        MouseArea {
                                            id: zt
                                            anchors.fill: parent
                                            hoverEnabled: true
                                            acceptedButtons: Qt.NoButton
                                        }
                                        TapHandler { onDoubleTapped: root.reproducir(tarjeta.modelData) }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // ------------------------------------------------ barra de controles
            Vidrio {
                id: barra
                anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 26 }
                width: Math.min(1240, escena.width - 56)
                height: 76
                radio: 38

                RowLayout {
                    anchors { fill: parent; leftMargin: 14; rightMargin: 18 }
                    spacing: 10

                    // origen de la búsqueda
                    BotonRedondo {
                        id: botonOrigen
                        simbolo: root.origen(root.ajustes.origen ?? "todos").simbolo
                        relleno: true
                        onClicked: menuOrigen.visible = !menuOrigen.visible
                        Rectangle { anchors.right: parent.right; anchors.bottom: parent.bottom; width: 10; height: 10; radius: 5; color: root.origen(root.ajustes.origen ?? "todos").color; border.width: 2; border.color: "#00000060" }
                    }
                    // buscar
                    Rectangle {
                        Layout.preferredWidth: 230
                        implicitHeight: 40
                        radius: 20
                        color: Qt.rgba(1, 1, 1, campo.activeFocus ? 0.18 : 0.1)
                        RowLayout {
                            anchors { fill: parent; leftMargin: 12; rightMargin: 8 }
                            spacing: 6
                            Simbolo { text: "search"; font.pixelSize: 20; color: root.tenue }
                            TextField {
                                id: campo
                                Layout.fillWidth: true
                                background: null
                                color: root.blanco
                                placeholderText: "Buscar en " + root.origen(root.ajustes.origen ?? "todos").nombre.replace("Automático", "todo")
                                placeholderTextColor: root.tenue
                                font.pixelSize: 13
                                onAccepted: { root.buscar(text); escena.forceActiveFocus() }
                                Keys.onEscapePressed: { text = ""; escena.forceActiveFocus() }
                            }
                        }
                    }

                    Item { implicitWidth: 6 }
                    BotonRedondo { simbolo: "skip_previous"; enabled: root.jugador?.canGoPrevious ?? false; onClicked: root.jugador.previous() }
                    BotonRedondo {
                        simbolo: root.jugador?.isPlaying ? "pause" : "play_arrow"
                        tam: 48; activo: true
                        enabled: !!root.jugador
                        onClicked: root.jugador.togglePlaying()
                    }
                    BotonRedondo { simbolo: "skip_next"; enabled: root.jugador?.canGoNext ?? false; onClicked: root.jugador.next() }
                    Item { implicitWidth: 6 }

                    // canción actual + progreso
                    Portada { fuente: root.portada; implicitWidth: 50; implicitHeight: 50; radio: 8 }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        RowLayout {
                            spacing: 8
                            Text { Layout.fillWidth: true; text: root.titulo || "Nada sonando"; color: root.blanco; font.pixelSize: 14; font.weight: Font.DemiBold; elide: Text.ElideRight }
                            Text {
                                text: root.enSpotify ? "Spotify" : root.actualMpv ? root.origen(root.actualMpv.origen ?? "youtube").nombre : ""
                                color: root.tenue; font.pixelSize: 11
                            }
                        }
                        Text { Layout.fillWidth: true; text: root.artista; color: root.tenue; font.pixelSize: 12; elide: Text.ElideRight }
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8
                            Text { text: root.tiempo(root.jugador?.position ?? 0); color: root.tenue; font.pixelSize: 11; font.features: { "tnum": 1 } }
                            Slider {
                                id: progreso
                                Layout.fillWidth: true
                                implicitHeight: 16
                                from: 0; to: Math.max(1, root.largo)
                                value: pressed ? value : (root.jugador?.position ?? 0)
                                enabled: root.jugador?.canSeek ?? false
                                onMoved: if (root.jugador) root.jugador.position = value
                                background: Rectangle {
                                    x: progreso.leftPadding; y: progreso.topPadding + progreso.availableHeight / 2 - 2
                                    width: progreso.availableWidth; height: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.2)
                                    Rectangle { width: progreso.visualPosition * parent.width; height: 4; radius: 2; color: root.blanco }
                                }
                                handle: Rectangle {
                                    x: progreso.leftPadding + progreso.visualPosition * (progreso.availableWidth - width)
                                    y: progreso.topPadding + progreso.availableHeight / 2 - 6
                                    width: 12; height: 12; radius: 6; color: root.blanco
                                    visible: progreso.hovered || progreso.pressed
                                }
                            }
                            Text { text: root.tiempo(root.largo); color: root.tenue; font.pixelSize: 11; font.features: { "tnum": 1 } }
                        }
                    }

                    BotonRedondo { simbolo: "favorite"; visible: root.enSpotify; activo: root.gusta; onClicked: root.alternarGusta() }
                    Simbolo { text: "volume_up"; color: root.tenue; font.pixelSize: 20 }
                    Slider {
                        id: volumen
                        implicitWidth: 90
                        from: 0; to: 1
                        value: pressed ? value : (root.jugador?.volume ?? 1)
                        enabled: root.jugador?.volumeSupported ?? false
                        onMoved: if (root.jugador) root.jugador.volume = value
                        background: Rectangle {
                            x: volumen.leftPadding; y: volumen.topPadding + volumen.availableHeight / 2 - 2
                            width: volumen.availableWidth; height: 4; radius: 2; color: Qt.rgba(1, 1, 1, 0.2)
                            Rectangle { width: volumen.visualPosition * parent.width; height: 4; radius: 2; color: root.blanco }
                        }
                        handle: Rectangle {
                            x: volumen.leftPadding + volumen.visualPosition * (volumen.availableWidth - width)
                            y: volumen.topPadding + volumen.availableHeight / 2 - 6
                            width: 12; height: 12; radius: 6; color: root.blanco
                        }
                    }
                    Rectangle { implicitWidth: 1; implicitHeight: 30; color: Qt.rgba(1, 1, 1, 0.15) }
                    BotonRedondo {
                        simbolo: "movie"
                        activo: root.conVideo
                        onClicked: root.ajuste("video", !root.conVideo)
                    }
                    BotonRedondo { simbolo: "view_carousel"; activo: root.conCaratulas; onClicked: root.ajuste("caratulas", !root.conCaratulas) }
                    BotonRedondo { simbolo: "lyrics"; activo: root.conLetras; onClicked: root.ajuste("letras", !root.conLetras) }
                }
            }

            // menú de origen (sobre la barra); un clic fuera lo cierra
            MouseArea { anchors.fill: parent; visible: menuOrigen.visible; onClicked: menuOrigen.visible = false }
            Vidrio {
                id: menuOrigen
                visible: false
                x: barra.x
                anchors { bottom: barra.top; bottomMargin: 10 }
                width: 250
                height: listaOrigen.implicitHeight + 16
                radio: 18
                tinte: root.conVidrio ? 0.55 : 0.9
                Column {
                    id: listaOrigen
                    anchors { fill: parent; margins: 8 }
                    spacing: 2
                    Repeater {
                        model: root.origenes
                        Rectangle {
                            id: opcion
                            required property var modelData
                            width: listaOrigen.width
                            height: 40
                            radius: 12
                            readonly property bool elegido: (root.ajustes.origen ?? "todos") === modelData.id
                            color: elegido ? Qt.rgba(1, 1, 1, 0.16) : zo.containsMouse ? Qt.rgba(1, 1, 1, 0.08) : "transparent"
                            RowLayout {
                                anchors { fill: parent; leftMargin: 10; rightMargin: 10 }
                                spacing: 10
                                Rectangle {
                                    implicitWidth: 26; implicitHeight: 26; radius: 7
                                    color: opcion.modelData.id === "todos" ? Qt.rgba(1, 1, 1, 0.12) : opcion.modelData.color
                                    Simbolo { anchors.centerIn: parent; text: opcion.modelData.simbolo; font.pixelSize: 16 }
                                }
                                Text { Layout.fillWidth: true; text: opcion.modelData.nombre; color: root.blanco; font.pixelSize: 13 }
                                Simbolo { visible: opcion.elegido; text: "check"; font.pixelSize: 18 }
                            }
                            MouseArea {
                                id: zo; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: { root.ajuste("origen", opcion.modelData.id); menuOrigen.visible = false; if (root.texto) root.buscar(root.texto) }
                            }
                        }
                    }
                }
            }

            // estado del video y avisos (arriba a la derecha)
            Column {
                anchors { right: parent.right; top: parent.top; margins: 24 }
                spacing: 8
                Rectangle {
                    anchors.right: parent.right
                    visible: root.conVideo && root.titulo !== "" && root.videoEstado !== "listo"
                    width: estadoVideo.implicitWidth + 24; height: 30; radius: 15
                    color: Qt.rgba(0, 0, 0, 0.45)
                    Text {
                        id: estadoVideo
                        anchors.centerIn: parent
                        text: ({ buscando: "Buscando el video oficial…", sin: "Sin video oficial: se muestra la portada",
                                 error: "YouTube no dio el video: se muestra la portada" })[root.videoEstado] ?? ""
                        color: root.tenue; font.pixelSize: 12
                    }
                }
                Rectangle {
                    anchors.right: parent.right
                    visible: root.aviso !== ""
                    width: Math.min(520, textoAviso.implicitWidth + 28); height: textoAviso.implicitHeight + 16; radius: 16
                    color: root.avisoError ? Qt.rgba(0.5, 0.05, 0.05, 0.8) : Qt.rgba(0, 0, 0, 0.6)
                    Text { id: textoAviso; anchors.centerIn: parent; width: Math.min(492, implicitWidth); text: root.aviso; color: "white"; font.pixelSize: 13; wrapMode: Text.WordWrap }
                }
            }
        }
    }
}
