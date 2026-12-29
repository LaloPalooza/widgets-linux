pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io

// Conexión con el servicio de PozolPhone (pozolphone.py) por su socket. Mensajes JSON, uno por línea.
// La usan el globo de la barra, su desplegable y la sección de Ajustes. La app aparte tiene su propia conexión.
Singleton {
    id: root

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property string archivoAjustes: base + "/lalo-widgets/pozolphone.json"
    property bool conectada: socket.connected
    property var estado: ({})
    property var items: []                // historial del portapapeles
    property var hilos: []                // conversaciones SMS (último mensaje de cada una)
    property var llamada: null
    property var aviso: null              // {texto, simbolo}
    property var ajustes: ({})
    property string pestana: "notificaciones"   // pestaña del desplegable
    signal avisado()

    readonly property var dispositivo: estado.dispositivo ?? null
    readonly property bool enLinea: conectada && (dispositivo?.conectado ?? false)
    readonly property int bateria: estado.bateria?.carga ?? -1
    readonly property bool cargando: estado.bateria?.cargando ?? false
    readonly property var notificaciones: estado.notificaciones ?? []
    readonly property var musica: estado.musica ?? null

    function url(ruta) { return ruta ? "file://" + ruta.split("/").map(encodeURIComponent).join("/") : "" }
    function enviar(obj) {
        if (!socket.connected) return
        socket.write(JSON.stringify(obj) + "\n")
        socket.flush()
    }
    readonly property string abrir: base + "/lalo-widgets/pozolphone/abrir.sh"
    function abrirApp() { Quickshell.execDetached(["sh", abrir]) }
    function abrirHilo(hilo) { Quickshell.execDetached(["sh", abrir, "hilo", String(hilo)]) }
    function guardarAjuste(clave, valor) {
        const a = Object.assign({}, ajustes)
        a[clave] = valor
        ajustes = a
        archivo.setText(JSON.stringify(a, null, 1))
        enviar({ t: "ajustes" })
    }
    function iconoBateria(c, cargando) {
        if (c < 0) return "battery_unknown"
        if (cargando) return "battery_charging_full"
        return c >= 95 ? "battery_full" : "battery_" + Math.max(0, Math.min(6, Math.floor(c / 14.3))) + "_bar"
    }
    function iconoSenal(f) {
        return f < 0 ? "signal_cellular_off" : "signal_cellular_" + Math.max(0, Math.min(4, f)) + "_bar"
    }
    function hace(segundos) {
        const d = Date.now() / 1000 - segundos
        if (d < 60) return "ahora"
        if (d < 3600) return "hace " + Math.floor(d / 60) + " min"
        if (d < 86400) return "hace " + Math.floor(d / 3600) + " h"
        return "hace " + Math.floor(d / 86400) + " d"
    }

    function recibir(linea) {
        let m
        try { m = JSON.parse(linea) } catch (e) { return }
        switch (m.t) {
        case "estado": delete m.t; estado = m; llamada = m.llamada ?? null; break
        case "portapapeles": items = m.items; break
        case "sms_hilos": hilos = m.hilos; break
        case "llamada": llamada = m.llamada; break
        case "aviso": aviso = m; avisado(); break
        }
    }

    Socket {
        id: socket
        path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/pozolphone.sock"
        connected: true
        parser: SplitParser { onRead: data => root.recibir(data) }
    }
    Timer {                      // si el servicio aún no arranca o se reinició
        running: !socket.connected
        interval: 3000
        repeat: true
        onTriggered: socket.connected = true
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
