//@ pragma UseQApplication
pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtMultimedia
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

// Fondos animados e interactivos: app independiente (qs -c lalo-fondos), sin parches a end-4.
// Dos interfaces (se elige en sus ajustes): «Abanico» (Abanico.qml, pantalla completa con las tarjetas en arco y la
// paleta de cada fondo) y «Clásica» (ventana con rejilla, aquí abajo). Atajo: Super+Shift+W (abrir.sh alternar).
// - Motor: una capa detrás de las ventanas (Bottom) en cada pantalla que reproduce un video en bucle o un shader
//   interactivo (responde al ratón cuando está sobre el escritorio). Tapa el fondo y los widgets de escritorio de end-4.
// - Fuentes: MotionBGs y Wikimedia Commons (videos, fondos.py) y shaders propios incluidos (shaders/*.frag.qsb).
// - Colores: al aplicar se captura un cuadro y se pasa a switchwall.sh de end-4, que regenera el tema.
// Estado en ~/.config/lalo-widgets/fondo-animado.json. Con LALO_FONDOS_OCULTO=1 arranca sin ventana (inicio de sesión).
ShellRoot {
    id: root

    readonly property string home: Quickshell.env("HOME")
    readonly property string cfg: Quickshell.env("XDG_CONFIG_HOME") || home + "/.config"
    function ruta(url) { return decodeURIComponent(url.toString().replace("file://", "")) }
    readonly property string script: ruta(Qt.resolvedUrl("fondos.py"))
    readonly property string switchwall: cfg + "/quickshell/ii/scripts/colors/switchwall.sh"
    readonly property string python: (Quickshell.env("ILLOGICAL_IMPULSE_VIRTUAL_ENV") || home + "/.local/state/quickshell/.venv") + "/bin/python"
    readonly property string cache: (Quickshell.env("XDG_CACHE_HOME") || home + "/.cache") + "/lalo-fondos"
    readonly property string iconos: "Material Symbols Rounded"
    readonly property bool oculto: Quickshell.env("LALO_FONDOS_OCULTO") === "1"
    readonly property var shaders: [
        { nombre: "aurora", titulo: "Aurora", info: "Cortinas de luz; se apartan y brillan donde pasa el ratón" },
        { nombre: "fluido", titulo: "Fluido", info: "Tinta en movimiento que gira alrededor del ratón" },
        { nombre: "estrellas", titulo: "Estrellas", info: "Campo de estrellas con paralaje según el ratón" },
        { nombre: "ondas", titulo: "Ondas", info: "Agua del color del tema; el ratón deja ondas" }
    ]

    // ---------------------------------------------------------------- colores de end-4 (en vivo)
    property var c: ({})
    function col(n, d) { return c[n] ?? d }
    readonly property color fondo: col("surface_container_low", "#f4f3fa")
    readonly property color capa: col("surface_container_high", "#e8e7ef")
    readonly property color texto: col("on_surface", "#1a1b21")
    readonly property color sutil: col("on_surface_variant", "#45464f")
    readonly property color primario: col("primary", "#4a5c92")
    readonly property color sobrePrimario: col("on_primary", "#ffffff")
    readonly property color secundario: col("secondary_container", "#dce2f9")
    readonly property color sobreSecundario: col("on_secondary_container", "#141b2c")
    readonly property color terciario: col("tertiary", "#745470")
    readonly property color base: col("background", "#121318")
    readonly property color rojo: col("error", "#ba1a1a")
    readonly property bool oscuro: base.r * 0.299 + base.g * 0.587 + base.b * 0.114 < 0.5
    function alfa(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }
    FileView {
        path: (Quickshell.env("XDG_STATE_HOME") || root.home + "/.local/state") + "/quickshell/user/generated/colors.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { try { root.c = JSON.parse(text()) } catch (e) {} }
    }

    // ---------------------------------------------------------------- fondo activo (persistente)
    FileView {
        id: archivoActivo
        path: root.cfg + "/lalo-widgets/fondo-animado.json"
        onLoadFailed: error => { if (error === FileViewError.FileNotFound) writeAdapter(); root.cargado = true }
        onLoaded: root.cargado = true
        JsonAdapter {
            id: activo
            property string tipo: ""        // "video" | "shader" | ""
            property string ruta: ""        // archivo de video o nombre del shader
            property string titulo: ""
        }
    }
    property bool cargado: false
    readonly property var activoFondo: activo

    // ---------------------------------------------------------------- ajustes de la app (los dos tipos de interfaz)
    FileView {
        id: archivoAjustes
        path: root.cfg + "/lalo-widgets/fondos-app.json"
        onLoadFailed: error => { if (error === FileViewError.FileNotFound) writeAdapter(); root.ajustesListos = true }
        onLoaded: root.ajustesListos = true
        JsonAdapter {
            id: ajustesJson
            property string interfaz: "abanico"      // "abanico" | "clasica"
            property real desenfoque: 0.8
            property bool paletas: true
            property bool animaciones: true
            property var favoritos: []
        }
    }
    readonly property var ajustes: ajustesJson
    property bool ajustesListos: false
    onAjustesListosChanged: if (ajustesListos && !oculto) abrir()
    function ponerAjuste(nombre, valor) { ajustesJson[nombre] = valor; archivoAjustes.writeAdapter() }
    function ponerInterfaz(i) {
        if (ajustesJson.interfaz === i) return
        const estaba = root.abierta || root.abanico
        ponerAjuste("interfaz", i)
        if (!estaba) return
        if (i === "abanico") { root.abierta = false; root.abanico = true }
        else { cargaAbanico.item?.cerrar(); root.abierta = true }
    }
    readonly property var atajos: [["Super + Shift + W", "abrir o cerrar Fondos"], ["← → · rueda", "recorrer fondos"],
        ["↑ ↓ · Tab", "cambiar de fuente (abanico)"], ["Enter", "aplicar"], ["Espacio", "vistazo sin la interfaz (abanico)"],
        ["R", "uno al azar"], ["F", "favorito"], ["D", "descargar"], ["/", "buscar"], ["Esc", "cerrar"]]

    // Favoritos: copias de los fondos (de cualquier fuente) en fondos-app.json
    function clave(e) { return !e ? "" : e.shader ? "shader:" + e.nombre : e.ruta ? "archivo:" + e.ruta : "web:" + e.id }
    function esFavorito(e) { const k = clave(e); return !!k && ajustesJson.favoritos.some(f => clave(f) === k) }
    function alternarFavorito(e) {
        if (!e) return
        const k = clave(e)
        if (esFavorito(e)) {
            ponerAjuste("favoritos", ajustesJson.favoritos.filter(f => clave(f) !== k))
            avisar("Quitado de favoritos: " + (e.titulo ?? e.nombre), false)
        } else {
            ponerAjuste("favoritos", ajustesJson.favoritos.concat([JSON.parse(JSON.stringify(e))]))
            avisar("En favoritos: " + (e.titulo ?? e.nombre), false)
        }
    }

    // Paletas: las de Material You que end-4 sacaría de cada fondo (paleta.py con el python de end-4)
    readonly property string paletaPy: ruta(Qt.resolvedUrl("paleta.py"))
    property var paletas: ({})                // fuente -> {miniatura, paleta} (null: no se pudo)
    property var colaPaletas: []
    onOscuroChanged: paletas = ({})
    function fuentePaleta(e) { return !e || e.shader ? "" : (e.miniatura || e.ruta || "") }
    function miniaturaDe(e) {
        if (!e || e.shader) return ""
        if (e.miniatura) return e.miniatura
        const m = paletas[e.ruta]?.miniatura
        return m ? "file://" + m : ""
    }
    function paletaDe(e) {
        if (!e) return null
        if (e.shader) return { primario: col("primary", "#4a5c92"), sobre_primario: col("on_primary", "#fff"),
            secundario: col("secondary", "#5a5d72"), sobre_secundario: col("on_secondary", "#fff"),
            terciario: col("tertiary", "#745470"), sobre_terciario: col("on_tertiary", "#fff"),
            contenedor: col("primary_container", "#dbe1ff"), sobre_contenedor: col("on_primary_container", "#00174b"),
            superficie: col("surface", "#faf8ff"), sobre_superficie: col("on_surface", "#1a1b21") }
        return paletas[fuentePaleta(e)]?.paleta ?? null
    }
    function pedirPaletas(listaFondos, centro, radio) {
        const orden = []
        for (let k = 0; k <= radio; k++) {
            for (const j of (k ? [centro + k, centro - k] : [centro])) {
                const f = fuentePaleta(listaFondos[j])
                if (f && paletas[f] === undefined && !orden.includes(f)) orden.push(f)
            }
        }
        if (!orden.length) return
        colaPaletas = orden.concat(colaPaletas.filter(f => !orden.includes(f))).slice(0, 80)
        if (!trabajador.running) siguientesPaletas()
    }
    function siguientesPaletas() {
        const lote = colaPaletas.slice(0, 6)
        if (!lote.length) return
        colaPaletas = colaPaletas.slice(6)
        trabajador.command = [root.python, root.paletaPy, "--cache", root.cache, "--modo", root.oscuro ? "dark" : "light"].concat(lote)
        trabajador.running = true
    }
    Process {
        id: trabajador
        stdout: SplitParser {
            onRead: linea => {
                let d
                try { d = JSON.parse(linea) } catch (e) { return }
                if (!d.clave) return
                const n = Object.assign({}, root.paletas)
                n[d.clave] = d.error ? null : d
                root.paletas = n
            }
        }
        onRunningChanged: if (!running) Qt.callLater(root.siguientesPaletas)
    }
    function poner(tipo, valor, titulo) {
        activo.tipo = tipo
        activo.ruta = valor
        activo.titulo = titulo
        archivoActivo.writeAdapter()
        avisar("Fondo animado: " + titulo + ". Ajustando colores…", false)
        capturar.restart()
    }
    function quitarAnimado() {
        activo.tipo = ""
        archivoActivo.writeAdapter()
        avisar("Fondo animado quitado: queda la imagen de end-4", false)
    }

    // Colores: un cuadro del fondo animado -> switchwall.sh
    Timer {
        id: capturar
        interval: 2500
        onTriggered: {
            const capa = motor.instances[0]?.contenido
            if (!capa) return
            capa.grabToImage(r => {
                const archivo = root.cache + "/cuadro-" + Date.now() + ".png"
                if (!r.saveToFile(archivo)) { root.avisar("No se pudo capturar un cuadro para los colores", true); return }
                aplicador.command = ["sh", "-c", 'mkdir -p "$1"; ls -t "$1"/cuadro-*.png 2>/dev/null | tail -n +4 | xargs -r rm -f; exec "$2" --image "$3"',
                                     "sh", root.cache, root.switchwall, archivo]
                aplicador.running = true
            })
        }
    }
    Process { id: vidrio }
    Process {
        id: preparar
        running: true
        command: ["mkdir", "-p", root.cache]
    }
    Process {
        id: aplicador
        stderr: StdioCollector { id: errAplicar }
        onExited: code => root.avisar(code === 0 ? "Listo: fondo y colores aplicados"
                                                 : "switchwall.sh falló (" + code + "): " + errAplicar.text.slice(-160), code !== 0)
    }

    // ---------------------------------------------------------------- piezas comunes
    // Shader con los colores del tema (ShaderFondo.qml)
    component Shader: ShaderFondo { color1: root.primario; color2: root.terciario; fondo: root.base }

    // ---------------------------------------------------------------- pausa cuando las ventanas tapan el escritorio
    readonly property real umbralPausa: 0.5           // fracción de la pantalla tapada a partir de la cual se pausa
    property var tapado: ({})                         // {"eDP-1": 0.8, ...}
    Process {
        running: root.cargado && activo.tipo !== ""
        command: ["python3", root.script, "vigilar"]
        stdout: SplitParser {
            onRead: linea => {
                let dato
                try { dato = JSON.parse(linea) } catch (e) { return }
                if (dato === "encima") remontarTarde.restart()
                else root.tapado = dato
            }
        }
        onRunningChanged: if (!running) root.tapado = ({})
    }

    // ---------------------------------------------------------------- mantener el fondo animado encima del de end-4
    // El fondo de end-4 y el nuestro comparten la capa Bottom y el compositor pone encima la superficie más nueva.
    // Al iniciar sesión las dos apps arrancan a la vez y, si la de end-4 termina después, su fondo (un cuadro fijo
    // del video) tapa al animado: «se queda estático». Lo mismo al reiniciar end-4 o al reconectar la pantalla.
    // Remontar = ocultar y volver a mostrar la capa, que así se crea de nuevo, encima.
    property bool remontando: false
    function remontar() {
        if (!activo.tipo) return
        root.remontando = true
        Qt.callLater(() => root.remontando = false)
    }
    Timer { id: remontarTarde; interval: 1500; onTriggered: root.remontar() }
    Connections {
        target: Quickshell
        function onScreensChanged() { remontarTarde.restart() }
    }
    // Inicio de sesión: end-4 puede tardar más que nosotros en poner su fondo; remontar cuando ya esté
    Timer {
        running: root.oculto && root.cargado
        interval: 4000
        onTriggered: root.remontar()
    }

    // ---------------------------------------------------------------- motor: capa de fondo en cada pantalla
    Variants {
        id: motor
        model: root.cargado && activo.tipo ? Quickshell.screens : []
        PanelWindow {
            id: capa
            required property var modelData
            // Pausa si las ventanas tapan la mayor parte de esta pantalla (no gasta CPU/GPU en lo que no se ve)
            readonly property bool pausado: (root.tapado[modelData.name] ?? 0) > root.umbralPausa
            // Al taparse: el cuadro que quedó visible pasa a ser el "vidrio" desenfocado de los paneles
            onPausadoChanged: if (pausado && modelData === Quickshell.screens[0]) contenido.grabToImage(r => {
                const archivo = root.cache + "/cuadro-pausa.png"
                if (!r.saveToFile(archivo)) return
                vidrio.command = [root.python, root.cfg + "/lalo-widgets/desenfoque.py", archivo]
                vidrio.running = true
            })
            property alias contenido: contenido
            screen: modelData
            visible: !root.remontando
            WlrLayershell.layer: WlrLayer.Bottom
            WlrLayershell.namespace: "lalo-fondos"
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            exclusionMode: ExclusionMode.Ignore
            anchors { top: true; bottom: true; left: true; right: true }
            color: "black"
            Item {
                id: contenido
                anchors.fill: parent
                // Un reproductor nuevo por cada video: cambiar "source" a uno que ya corre lo dejaba en negro
                Repeater {
                    model: activo.tipo === "video" ? [activo.ruta] : []
                    delegate: Video {
                        required property string modelData
                        anchors.fill: parent
                        source: "file://" + modelData
                        loops: MediaPlayer.Infinite
                        muted: true
                        autoPlay: !capa.pausado
                        readonly property bool pausado: capa.pausado
                        onPausadoChanged: pausado ? pause() : play()
                        fillMode: VideoOutput.PreserveAspectCrop
                        onErrorOccurred: (codigo, texto) => root.avisar("No se pudo reproducir el video: " + texto
                            + ". ¿Falta qt6-multimedia-ffmpeg?", true)
                    }
                }
                Loader {
                    anchors.fill: parent
                    active: activo.tipo === "shader"
                    sourceComponent: Shader { nombre: activo.ruta; pausado: capa.pausado }
                }
            }
        }
    }

    // ---------------------------------------------------------------- datos de la app
    property var resultados: []
    property var locales: []
    property string consulta: ""
    property int pagina: 0
    property bool hayMas: false
    property bool buscando: false
    property bool anexando: false          // se agregan resultados al final (no volver al inicio de la rejilla)
    property string descargando: ""
    property bool aplicarAlTerminar: false
    property string mensaje: ""
    property bool error: false
    property int fuente: 0                 // 0 MotionBGs, 1 Wikimedia, 2 Interactivos, 3 Mis fondos, 4 Favoritos
    readonly property var fuentes: ["motionbgs", "commons"]
    property var elegido: null

    function avisar(t, e) { mensaje = t; error = e; olvidar.restart() }
    function itemsDe(f) {
        return f < 2 ? resultados : f === 2 ? shaders.map(s => Object.assign({ shader: true }, s))
             : f === 3 ? locales : ajustesJson.favoritos
    }
    function nombreFuente(f) { return ["MotionBGs", "Wikimedia", "Interactivos", "Mis fondos", "Favoritos"][f] ?? "" }
    function detalleDe(e) {
        if (!e) return ""
        if (e.shader) return "Interactivo · colores del tema"
        if (e.ruta) return "Video descargado · " + mb(e.peso)
        return (local(e.id) ? "Descargado · " : "") + (e.fuente ?? "") + (e.info ? " · " + e.info : "")
    }
    function cambiarFuente(f, texto) {
        fuente = f
        elegido = null
        if (f < 2) buscar(texto ?? "")
        else if (f === 3) lista.running = true
    }
    function alAbrir() {
        lista.running = true
        if (fuente < 2 && !resultados.length && !busqueda.running) buscar("")
    }
    function buscar(t) { consulta = t; resultados = []; pagina = 0; hayMas = false; elegido = null; mas() }
    function mas() {
        if (busqueda.running || fuente > 1) return
        buscando = true
        busqueda.command = ["python3", script, "buscar", fuentes[fuente], consulta, String(pagina + 1)]
        busqueda.running = true
    }
    function descargar(item, aplicar) {
        if (descarga.running) return
        descargando = item.id
        aplicarAlTerminar = aplicar
        descarga.titulo = item.titulo
        descarga.command = ["python3", script, "instalar", item.id]
        descarga.running = true
        avisar("Descargando " + item.titulo + "…", false)
    }
    // Video que mueve la vista previa (archivo descargado o la previa del sitio); "" si no es video
    function videoDe(e) {
        if (!e || e.shader) return ""
        if (e.ruta) return "file://" + e.ruta
        const l = local(e.id)
        return l ? "file://" + l.ruta : (e.previa ?? "")
    }
    function local(id) { if (!id) return undefined; return locales.find(l => l.nombre.startsWith(id.replace(/[^A-Za-z0-9._-]+/g, "-").replace(/\.[a-z0-9]+$/, ""))) }
    function mb(b) { return ((b ?? 0) / 1048576).toFixed(1) + " MB" }
    function aplicarElegido() {
        const e = elegido
        if (!e) return
        if (e.shader) poner("shader", e.nombre, e.titulo)
        else if (e.ruta) poner("video", e.ruta, e.nombre)
        else if (local(e.id)) poner("video", local(e.id).ruta, e.titulo)
        else descargar(e, true)
    }

    Process {
        id: busqueda
        stdout: StdioCollector {
            onStreamFinished: {
                root.buscando = false
                try {
                    const d = JSON.parse(text)
                    if (d.error) { root.avisar(d.error, true); return }
                    const vistos = new Set(root.resultados.map(r => r.id))
                    root.anexando = root.resultados.length > 0     // la rejilla conserva dónde ibas
                    root.resultados = root.resultados.concat(d.resultados.filter(r => !vistos.has(r.id)))
                    root.pagina = d.pagina
                    root.hayMas = d.hay_mas
                } catch (e) { root.avisar("Respuesta ilegible de fondos.py", true) }
            }
        }
    }
    Process {
        id: descarga
        property string titulo
        stdout: StdioCollector {
            onStreamFinished: {
                root.descargando = ""
                try {
                    const d = JSON.parse(text)
                    if (d.error) { root.avisar(d.error, true); return }
                    lista.running = true
                    if (root.aplicarAlTerminar) root.poner("video", d.ruta, descarga.titulo)
                    else root.avisar("Descargado en " + d.ruta, false)
                } catch (e) { root.avisar("Respuesta ilegible de fondos.py", true) }
            }
        }
    }
    Process {
        id: lista
        running: true
        command: ["python3", root.script, "locales"]
        stdout: StdioCollector { onStreamFinished: { try { root.locales = JSON.parse(text).locales ?? [] } catch (e) {} } }
    }
    Timer { id: olvidar; interval: 9000; onTriggered: root.mensaje = "" }

    property bool abanico: false
    function abrir() {
        if (ajustesJson.interfaz === "abanico") { root.abierta = false; root.abanico = true }
        else root.abierta = true
    }
    function alternar() {
        if (root.abanico) cargaAbanico.item?.cerrar()
        else if (root.abierta) root.abierta = false
        else abrir()
    }
    LazyLoader {
        id: cargaAbanico
        active: root.abanico
        Abanico { app: root }
    }
    IpcHandler {
        target: "fondos"
        function open(): void { root.abrir() }
        function toggle(): void { root.alternar() }
        function quitar(): void { root.quitarAnimado() }
        function video(ruta: string): void { root.poner("video", ruta, ruta.split("/").pop()) }
    }

    // ---------------------------------------------------------------- interfaz
    component Boton: Rectangle {
        id: b
        property string simbolo
        property string texto
        property bool activo: false
        signal clicked
        implicitHeight: 36
        implicitWidth: fila.implicitWidth + 26
        radius: height / 2
        color: activo ? root.primario : (zona.containsMouse ? Qt.darker(root.secundario, 1.06) : root.secundario)
        opacity: enabled ? 1 : 0.45
        RowLayout {
            id: fila
            anchors.centerIn: parent
            spacing: 6
            Text { visible: b.simbolo.length > 0; text: b.simbolo; font.family: root.iconos; font.pixelSize: 18; color: b.activo ? root.sobrePrimario : root.sobreSecundario }
            Text { visible: b.texto.length > 0; text: b.texto; font.pixelSize: 13; color: b.activo ? root.sobrePrimario : root.sobreSecundario }
        }
        MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: if (b.enabled) b.clicked() }
    }

    property bool abierta: false
    LazyLoader {
    active: root.abierta
    FloatingWindow {
        id: ventana
        title: "Fondos de pantalla"
        implicitWidth: 1150
        implicitHeight: 700
        color: root.fondo
        // Al cerrar: si hay fondo animado la app sigue (es el motor); si no, termina
        onClosed: root.abierta = false        // la app sigue en segundo plano (sin fondo animado no gasta CPU)
        Component.onCompleted: { root.alAbrir(); rejilla.forceActiveFocus() }

        RowLayout {
            anchors { fill: parent; margins: 14 }
            spacing: 14

            // ---------------- selector
            ColumnLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                spacing: 10

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Repeater {
                        model: [["movie", "MotionBGs"], ["public", "Wikimedia"], ["touch_app", "Interactivos"], ["folder", "Mis fondos"],
                                ["favorite", "Favoritos"]]
                        delegate: Boton {
                            required property var modelData
                            required property int index
                            simbolo: modelData[0]
                            texto: modelData[1] + (index === 3 ? " (" + root.locales.length + ")"
                                                 : index === 4 ? " (" + root.ajustes.favoritos.length + ")" : "")
                            activo: root.fuente === index
                            onClicked: { root.cambiarFuente(index, campo.text); rejilla.currentIndex = -1; rejilla.forceActiveFocus() }
                        }
                    }
                    Item { Layout.fillWidth: true }
                    Boton {
                        simbolo: "tune"
                        activo: ajustesClasica.visible
                        onClicked: ajustesClasica.visible ? ajustesClasica.close() : ajustesClasica.open()
                        Popup {
                            id: ajustesClasica
                            y: parent.height + 8
                            x: parent.width - width
                            padding: 0
                            background: null
                            AjustesFondos { app: root }
                            enter: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 160 } }
                            exit: Transition { NumberAnimation { property: "opacity"; to: 0; duration: 120 } }
                        }
                    }
                }
                RowLayout {
                    visible: root.fuente < 2
                    Layout.fillWidth: true
                    spacing: 8
                    TextField {
                        id: campo
                        Layout.fillWidth: true
                        implicitHeight: 36
                        placeholderText: root.fuente === 0 ? "Buscar en MotionBGs (en inglés: rain, space, city, anime…). Vacío: lo más reciente"
                                                            : "Buscar en Wikimedia Commons (en inglés: ocean, clouds, timelapse…). Vacío: timelapse"
                        color: root.texto
                        placeholderTextColor: root.sutil
                        background: Rectangle { radius: 18; color: root.capa }
                        leftPadding: 14
                        onAccepted: { root.buscar(text); rejilla.forceActiveFocus() }
                        Keys.onEscapePressed: rejilla.forceActiveFocus()
                    }
                    Boton { simbolo: "search"; texto: "Buscar"; onClicked: root.buscar(campo.text) }
                }

                GridView {
                    id: rejilla
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    cellWidth: width / Math.max(1, Math.floor(width / 220))
                    cellHeight: cellWidth * 9 / 16
                    model: root.itemsDe(root.fuente)
                    boundsBehavior: Flickable.StopAtBounds
                    // Teclado: flechas para elegir, Enter aplica, F favorito, D descarga, / buscar
                    focus: true
                    keyNavigationEnabled: true
                    currentIndex: -1
                    onCurrentIndexChanged: if (currentIndex >= 0 && model[currentIndex]) {
                        root.elegido = model[currentIndex]
                        root.pedirPaletas(model, currentIndex, 6)
                        positionViewAtIndex(currentIndex, GridView.Contain)
                    }
                    onCountChanged: root.pedirPaletas(model, Math.max(0, currentIndex), 24)
                    Keys.onPressed: ev => {
                        if (ev.key === Qt.Key_Return || ev.key === Qt.Key_Enter) root.aplicarElegido()
                        else if (ev.key === Qt.Key_F) root.alternarFavorito(root.elegido)
                        else if (ev.key === Qt.Key_D && root.elegido && !root.elegido.shader && !root.elegido.ruta
                                 && !root.local(root.elegido.id)) root.descargar(root.elegido, false)
                        else if (ev.key === Qt.Key_Slash) campo.forceActiveFocus()
                        else if (ev.key === Qt.Key_Escape) root.abierta = false
                        else if ((ev.key === Qt.Key_Right || ev.key === Qt.Key_Down || ev.key === Qt.Key_Left || ev.key === Qt.Key_Up)
                                 && currentIndex < 0 && count) currentIndex = 0
                        else return
                        ev.accepted = true
                    }
                    ScrollBar.vertical: ScrollBar {}
                    onAtYEndChanged: if (atYEnd && root.fuente < 2 && count > 0 && root.hayMas) root.mas()
                    // Cambiar el arreglo del modelo regresa la vista al inicio: al anexar, volver a donde estaba
                    property real yGuardada: 0
                    onContentYChanged: if (!root.anexando) yGuardada = contentY
                    onModelChanged: if (root.anexando) Qt.callLater(() => { contentY = yGuardada; root.anexando = false })
                    delegate: Item {
                        id: celda
                        required property var modelData
                        required property int index
                        width: rejilla.cellWidth
                        height: rejilla.cellHeight
                        readonly property bool elegida: !!root.elegido && root.clave(root.elegido) === root.clave(modelData)
                        Rectangle {
                            anchors { fill: parent; margins: 4 }
                            radius: 10
                            color: root.capa
                            border.width: celda.elegida ? 3 : 0
                            border.color: root.primario
                            clip: true
                            Image {
                                visible: !!root.miniaturaDe(celda.modelData)
                                anchors { fill: parent; margins: celda.elegida ? 3 : 0 }
                                source: root.miniaturaDe(celda.modelData)
                                sourceSize.width: 440
                                fillMode: Image.PreserveAspectCrop
                                asynchronous: true
                            }
                            Repeater {      // videos: se mueven con el ratón encima o al elegirlos
                                model: (sobre.containsMouse || celda.elegida) && root.videoDe(celda.modelData)
                                       ? [root.videoDe(celda.modelData)] : []
                                delegate: Video {
                                    required property string modelData
                                    anchors { fill: parent; margins: celda.elegida ? 3 : 0 }
                                    source: modelData
                                    loops: MediaPlayer.Infinite
                                    muted: true
                                    autoPlay: true
                                    fillMode: VideoOutput.PreserveAspectCrop
                                }
                            }
                            Loader {        // shaders: miniatura viva (sin ratón)
                                anchors { fill: parent; margins: celda.elegida ? 3 : 0 }
                                active: !!celda.modelData.shader
                                sourceComponent: Shader { nombre: celda.modelData.nombre; interactivo: false }
                            }
                            Text {          // videos descargados sin miniatura todavía: solo nombre
                                visible: !!celda.modelData.ruta && !root.miniaturaDe(celda.modelData)
                                anchors { fill: parent; margins: 10 }
                                text: "movie\n" + (celda.modelData.nombre ?? "")
                                wrapMode: Text.Wrap
                                font.pixelSize: 12
                                color: root.texto
                            }
                            Rectangle {
                                anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
                                height: 22
                                color: "#99000000"
                                Text {
                                    anchors { fill: parent; leftMargin: 8 }
                                    verticalAlignment: Text.AlignVCenter
                                    text: (root.esFavorito(celda.modelData) ? "♥ " : "") + (celda.modelData.titulo ?? celda.modelData.nombre ?? "")
                                    elide: Text.ElideRight
                                    font.pixelSize: 11
                                    color: "white"
                                }
                            }
                            MouseArea {
                                id: sobre
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: { rejilla.currentIndex = celda.index; root.elegido = celda.modelData; rejilla.forceActiveFocus() }
                                onDoubleClicked: { rejilla.currentIndex = celda.index; root.elegido = celda.modelData; root.aplicarElegido() }
                            }
                        }
                    }
                }

                Text {
                    Layout.fillWidth: true
                    text: root.buscando ? "Buscando…"
                        : root.fuente < 2 ? `${root.resultados.length} resultados` + (root.hayMas ? " · baja para ver más" : "")
                        : root.fuente === 2 ? "Shaders incluidos: usan los colores del tema y responden al ratón sobre el escritorio"
                        : root.fuente === 4 ? (root.ajustes.favoritos.length ? "Tus favoritos de todas las fuentes" : "Aún no tienes favoritos (F o el corazón)")
                        : root.locales.length ? "En ~/Vídeos/Fondos animados" : "Aún no has descargado videos"
                    font.pixelSize: 12
                    color: root.sutil
                }
            }

            // ---------------- vista previa
            ColumnLayout {
                Layout.preferredWidth: 440
                Layout.maximumWidth: 440
                Layout.fillHeight: true
                spacing: 10

                Rectangle {
                    id: previa
                    Layout.fillWidth: true
                    Layout.preferredHeight: width * 9 / 16
                    radius: 14
                    color: root.capa
                    clip: true
                    readonly property var e: root.elegido
                    Image {
                        anchors.fill: parent
                        visible: !!root.miniaturaDe(previa.e)
                        source: root.miniaturaDe(previa.e)
                        fillMode: Image.PreserveAspectCrop
                        asynchronous: true
                    }
                    // Video: la vista previa del sitio o el archivo descargado. Un reproductor nuevo por cada uno
                    // (cambiar "source" a uno que ya corre lo dejaba sin cargar, igual que en el fondo)
                    Repeater {
                        model: previa.e?.ruta ? ["file://" + previa.e.ruta] : previa.e?.previa ? [previa.e.previa] : []
                        delegate: Video {
                            required property string modelData
                            anchors.fill: parent
                            source: modelData
                            onErrorOccurred: (codigo, texto) => root.avisar("No se pudo cargar la vista previa: " + texto, true)
                            loops: MediaPlayer.Infinite
                            muted: true
                            autoPlay: true
                            fillMode: VideoOutput.PreserveAspectCrop
                        }
                    }
                    Loader {        // shader: interactivo también aquí
                        anchors.fill: parent
                        active: !!previa.e?.shader
                        sourceComponent: Shader { nombre: previa.e.nombre }
                    }
                    Text {
                        visible: !previa.e
                        anchors.centerIn: parent
                        text: "Elige un fondo para verlo aquí"
                        color: root.sutil
                    }
                }

                Text {
                    Layout.fillWidth: true
                    visible: !!root.elegido
                    wrapMode: Text.Wrap
                    text: !root.elegido ? "" : root.elegido.shader ? `${root.elegido.titulo}\n${root.elegido.info}`
                        : root.elegido.ruta ? `${root.elegido.nombre}\n${root.mb(root.elegido.peso)}`
                        : `${root.elegido.titulo}\n${root.elegido.fuente} · ${root.elegido.info}` + (root.local(root.elegido.id) ? "\nYa descargado" : "")
                    color: root.texto
                }

                // Paleta que tendría el tema con este fondo
                RowLayout {
                    id: paletaPrevia
                    Layout.fillWidth: true
                    visible: !!root.elegido && root.ajustes.paletas
                    spacing: 4
                    readonly property var pal: root.paletaDe(root.elegido)
                    Repeater {
                        model: [["Primario", "primario"], ["Secundario", "secundario"], ["Terciario", "terciario"],
                                ["Contenedor", "contenedor"], ["Superficie", "superficie"]]
                        delegate: Rectangle {
                            id: muestra
                            required property var modelData
                            Layout.fillWidth: true
                            implicitHeight: 46
                            radius: 8
                            color: paletaPrevia.pal ? paletaPrevia.pal[modelData[1]] : root.capa
                            Behavior on color { ColorAnimation { duration: 300 } }
                            readonly property color tinta: paletaPrevia.pal ? paletaPrevia.pal["sobre_" + modelData[1]] : root.sutil
                            Column {
                                anchors { left: parent.left; bottom: parent.bottom; margins: 6 }
                                Text { text: muestra.modelData[0]; font.pixelSize: 10; font.weight: Font.DemiBold; color: muestra.tinta }
                                Text { text: paletaPrevia.pal ? paletaPrevia.pal[muestra.modelData[1]] : "···"; font.pixelSize: 9; font.family: "monospace"; color: muestra.tinta }
                            }
                        }
                    }
                }

                Item { Layout.fillHeight: true }

                Text {
                    Layout.fillWidth: true
                    text: activo.tipo ? "Fondo animado actual: " + activo.titulo : "Sin fondo animado (se ve la imagen de end-4)"
                    wrapMode: Text.Wrap
                    font.pixelSize: 12
                    color: root.sutil
                }
                Text {
                    Layout.fillWidth: true
                    visible: root.mensaje.length > 0
                    wrapMode: Text.Wrap
                    text: root.mensaje
                    font.pixelSize: 12
                    color: root.error ? root.rojo : root.texto
                }

                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Boton {
                        visible: root.fuente < 2 || (!!root.elegido && !root.elegido.shader && !root.elegido.ruta)
                        enabled: !!root.elegido && !root.local(root.elegido.id) && !root.descargando
                        simbolo: "download"
                        texto: root.descargando && !root.aplicarAlTerminar ? "Descargando…" : "Descargar"
                        onClicked: root.descargar(root.elegido, false)
                    }
                    Boton {
                        visible: !!root.elegido
                        simbolo: "favorite"
                        activo: root.esFavorito(root.elegido)
                        onClicked: root.alternarFavorito(root.elegido)
                    }
                    Boton {
                        visible: !!activo.tipo
                        simbolo: "hide_image"
                        texto: "Quitar animado"
                        onClicked: root.quitarAnimado()
                    }
                    Item { Layout.fillWidth: true }
                    Boton {
                        enabled: !!root.elegido && !root.descargando
                        activo: true
                        simbolo: "wallpaper"
                        texto: root.descargando && root.aplicarAlTerminar ? "Descargando…" : "Aplicar"
                        onClicked: root.aplicarElegido()
                    }
                }
            }
        }
    }
    }
}
