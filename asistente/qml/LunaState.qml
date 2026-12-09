pragma Singleton
pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Io

// Conexión con el servicio de Luna (luna.py) por su socket. Mensajes JSON, uno por línea.
Singleton {
    id: root

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property string archivoAjustes: base + "/lalo-widgets/luna.json"
    property bool conectada: socket.connected
    property string estado: "dormida"   // escuchando | oyendo | pensando | hablando | esperando | sin_microfono | solo_texto
    property bool mic: true
    property string voz: ""
    property string parcial: ""          // respuesta mientras se escribe
    property string herramienta: ""      // «Buscando: …»
    property var accion: null            // {id, comando, root, motivo} mientras espera permiso
    property var resultado: null         // {codigo, salida} del último comando
    property var ajustes: ({})
    property bool apagada: false          // apagada desde su botón: sin servicios ni modelo en memoria
    property bool despierta: false        // acaba de oír «Oye Luna» (el panel se abre solo)
    signal oyoPalabra()
    ListModel { id: mensajesModelo }
    property alias mensajes: mensajesModelo

    readonly property var textosEstado: ({
        "escuchando": "Te escucho: di «Oye Luna»", "oyendo": "Te oigo…", "pensando": "Pensando…",
        "hablando": "Hablando…", "esperando": "Esperando tu permiso", "sin_microfono": "Micrófono apagado: solo texto",
        "solo_texto": "Escucha apagada: solo texto", "dormida": "Encendiendo…"
    })

    function enviar(obj) {
        if (!socket.connected) return
        socket.write(JSON.stringify(obj) + "\n")
        socket.flush()
    }
    function preguntar(texto) { if (texto.trim()) enviar({ t: "texto", texto: texto.trim() }) }
    function confirmar(si) { if (accion) enviar({ t: "confirmar", id: accion.id, si: si }) }
    function callar() { enviar({ t: "callar" }) }
    function nueva() { enviar({ t: "nueva" }) }
    function escuchar() { enviar({ t: "escuchar" }) }
    function alternarMicrofono() {
        Quickshell.execDetached(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "toggle"])
    }
    // Apagar o encender Luna por completo (servicios de usuario y modelo de IA); ver energia.sh
    readonly property string energia: base + "/lalo-widgets/asistente/energia.sh"
    function apagar() { apagada = true; Quickshell.execDetached(["sh", energia, "apagar"]) }
    function encender() { apagada = false; Quickshell.execDetached(["sh", energia, "encender"]) }
    Process {
        running: true
        command: ["test", "-e", root.base + "/lalo-widgets/luna-apagada"]
        onExited: codigo => root.apagada = codigo === 0
    }
    function guardarAjuste(clave, valor) {
        const a = Object.assign({}, ajustes)
        a[clave] = valor
        ajustes = a
        archivo.setText(JSON.stringify(a, null, 1))
        enviar({ t: "ajustes" })
    }

    function recibir(linea) {
        let m
        try { m = JSON.parse(linea) } catch (e) { return }
        switch (m.t) {
        case "estado":
            estado = m.estado; mic = m.mic; voz = m.voz ?? ""
            if (m.estado !== "pensando") herramienta = ""
            break
        case "historial":
            mensajesModelo.clear()
            for (const x of m.mensajes) mensajesModelo.append({ rol: x.rol, texto: x.texto })
            break
        case "mensaje":
            parcial = ""; herramienta = ""
            if (m.rol === "usuario") resultado = null       // el resultado anterior no es de esta petición
            mensajesModelo.append({ rol: m.rol, texto: m.texto })
            break
        case "parcial": parcial = m.texto; break
        case "herramienta": herramienta = m.nombre + ": " + m.detalle; break
        case "accion": accion = m; resultado = null; break
        case "accion_fin": accion = null; break
        case "resultado": resultado = m; break
        case "despierta": oyoPalabra(); break
        }
    }

    Socket {
        id: socket
        path: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/lalo-luna.sock"
        connected: true
        parser: SplitParser { onRead: data => root.recibir(data) }
        onConnectedChanged: if (!connected) root.estado = "dormida"
    }
    Timer {                      // si el servicio aún no arranca o se reinició
        running: !socket.connected && !root.apagada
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
