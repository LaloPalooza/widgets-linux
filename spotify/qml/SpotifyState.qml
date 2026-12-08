pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris

// Estado del desplegable de Spotify. Lo que suena (y los botones) va por MPRIS, al instante; la fila, las playlists y la
// búsqueda, por la API web (spotify.py). Ajustes en ~/.config/lalo-widgets/spotify.json.
Singleton {
    id: root

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property string script: base + "/lalo-widgets/spotify.py"
    readonly property string archivoAjustes: base + "/lalo-widgets/spotify.json"

    // Reproductor de Spotify (app abierta o en segundo plano)
    readonly property MprisPlayer jugador: Mpris.players.values.find(p => (p.dbusName ?? "").includes("spotify")
                                                                     || (p.identity ?? "").toLowerCase() === "spotify") ?? null
    readonly property bool abierto: jugador !== null

    property var ajustes: ({})
    property bool sesion: false
    property bool conClientId: false
    property var usuario: null
    property string contexto: ""          // playlist o álbum que suena
    property var fila: []
    property var playlists: []
    property var plAbierta: null          // {id, nombre, editable, uri, canciones}
    property var resultados: ({ canciones: [], playlists: [] })
    property string vista: "fila"         // fila | playlists | buscar (una a la vez: el desplegable no cambia de tamaño)
    property string busqueda: ""
    property int cargando: 0
    property string mensaje: ""
    property bool visible: false          // el desplegable está abierto: solo entonces se consulta la API
    signal aviso(string texto)

    function poner(clave, valor) {
        const a = Object.assign({}, ajustes)
        a[clave] = valor
        ajustes = a
        archivo.setText(JSON.stringify(a, null, 1))
    }
    function avisar(t) { mensaje = t; aviso(t); olvidar.restart() }

    // Cada orden es un proceso aparte que imprime un JSON
    Component {
        id: proceso
        Process {
            id: p
            property var fin
            property bool silencioso: false
            stdout: StdioCollector {
                id: salida
                onStreamFinished: {
                    if (!p.silencioso) root.cargando = Math.max(0, root.cargando - 1)
                    let d = null
                    try { d = JSON.parse(salida.text) } catch (e) { root.avisar("Respuesta ilegible de spotify.py") }
                    if (d?.error) {
                        if (d.codigo === "sin_sesion") root.sesion = false
                        else root.avisar(d.error)
                    } else if (d && p.fin) p.fin(d)
                    p.destroy()
                }
            }
        }
    }
    function orden(args, fin, silencioso) {
        if (!silencioso) cargando++
        const p = proceso.createObject(root, { command: ["python3", script].concat(args.map(String)), fin: fin,
                                               silencioso: !!silencioso })
        p.running = true
    }

    function actualizar() {
        orden(["estado"], d => {
            sesion = d.sesion
            conClientId = d.client_id ?? true
            if (d.sesion) { usuario = d.usuario; contexto = d.contexto ?? "" }
        }, true)
        if (vista === "fila") cargarFila(true)
        else if (vista === "playlists" && !playlists.length) cargarPlaylists()
    }
    function cargarFila(silencioso) { orden(["fila"], d => { fila = d.fila; sesion = true }, silencioso) }
    function cargarPlaylists() { orden(["playlists"], d => { playlists = d.playlists; sesion = true }) }
    function abrirPlaylist(pl) {
        plAbierta = Object.assign({ canciones: [] }, pl)
        orden(["playlist", pl.id], d => { if (plAbierta?.id === d.id) plAbierta = Object.assign({}, plAbierta, { canciones: d.canciones }) })
    }
    function buscar(texto) {
        busqueda = texto
        if (!texto.trim()) { resultados = { canciones: [], playlists: [] }; return }
        orden(["buscar", texto], d => { if (busqueda === texto) resultados = d })
    }
    function reproducir(uri, contextoUri) {
        orden(contextoUri ? ["reproducir", uri, contextoUri] : ["reproducir", uri], () => refrescar.restart())
    }
    function encolar(c) { orden(["encolar", c.uri], () => { avisar("En la fila: " + c.titulo); refrescar.restart() }) }
    function saltarA(indice) { orden(["saltar", indice + 1], () => refrescar.restart()) }
    function agregar(pl, c) {
        orden(["agregar", pl.id, c.uri], () => {
            avisar("Agregada a «" + pl.nombre + "»")
            playlists = playlists.map(x => x.id === pl.id ? Object.assign({}, x, { total: x.total + 1 }) : x)
            if (plAbierta?.id === pl.id) abrirPlaylist(plAbierta)
        })
    }
    function quitar(pl, c) {
        orden(["quitar", pl.id, c.uri], () => {
            avisar("Quitada de «" + pl.nombre + "»")
            if (plAbierta?.id === pl.id)
                plAbierta = Object.assign({}, plAbierta, { canciones: plAbierta.canciones.filter(x => x.uri !== c.uri) })
            playlists = playlists.map(x => x.id === pl.id ? Object.assign({}, x, { total: Math.max(0, x.total - 1) }) : x)
        })
    }
    function crear(nombre) {
        if (!nombre.trim()) return
        orden(["crear", nombre.trim()], d => { avisar("Playlist creada: " + nombre); playlists = [d.playlist].concat(playlists) })
    }
    function entrar() { avisar("Autoriza en el navegador…"); orden(["entrar"], d => { sesion = d.sesion; usuario = d.usuario ?? null; actualizar() }) }
    function salirSesion() { orden(["salir"], () => { sesion = false; usuario = null; fila = []; playlists = [] }) }

    Timer { id: refrescar; interval: 900; onTriggered: root.actualizar() }
    Timer { id: olvidar; interval: 4000; onTriggered: root.mensaje = "" }
    Timer {                                    // sincronía con la app mientras el desplegable está abierto
        running: root.visible && root.sesion
        interval: 6000; repeat: true
        onTriggered: root.actualizar()
    }
    onVisibleChanged: if (visible) actualizar()
    onVistaChanged: if (visible) actualizar()
    Connections {                              // cambió la canción en Spotify: la fila también cambia
        target: root.jugador
        function onTrackTitleChanged() { if (root.visible) refrescar.restart() }
    }

    FileView {
        id: archivo
        path: root.archivoAjustes
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: { try { root.ajustes = JSON.parse(text()) } catch (e) {} }
    }
}
