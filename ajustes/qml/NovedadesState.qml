pragma Singleton

import qs
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris
import Quickshell.Wayland

// Actualizaciones de la colección. El trabajo lo hace novedades.py en un proceso aparte (sobrevive a que Quickshell se recargue);
// aquí solo se le llama y se lee lo que dejó escrito.
Singleton {
    id: root

    readonly property string base: (Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")) + "/lalo-widgets"
    readonly property bool windows: Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE") === "windows"
    property string modo: "apagado"
    property var datos: ({})
    property bool ocupado: false
    readonly property bool hay: datos.hay === true
    readonly property real nacida: Date.now()

    function correr(que) {
        ocupado = true
        espera.restart()
        Quickshell.execDetached(["python3", base + "/novedades.py", que])
    }
    function ponerModo(m) {
        modo = m
        Quickshell.execDetached(["python3", base + "/novedades.py", "modo", m])
    }

    Timer { id: espera; interval: 90000; onTriggered: root.ocupado = false }

    // Al iniciar y cada hora. «A mano»: no sale a internet, solo repara una instalación que se haya cortado; en los otros, cada 6 horas
    Timer {
        interval: 45000
        running: true
        repeat: true
        onTriggered: { interval = 3600000; Quickshell.execDetached(["python3", root.base + "/novedades.py", "ciclo"]) }
    }

    // Herramientas de seguridad: después de actualizar, su menú se abre una sola vez (seguridad.py lleva la cuenta), con la pantalla libre
    Timer {
        interval: 90000
        running: true
        repeat: true
        onTriggered: {
            if (GlobalStates.screenLocked || ToplevelManager.activeToplevel?.fullscreen) return
            repeat = false
            Quickshell.execDetached(["python3", root.base + "/seguridad.py", "ofrecer"])
        }
    }

    IpcHandler {
        target: "novedades"
        function nacida(): string { return String(Math.floor(root.nacida)) }
        function bloqueada(): string { return GlobalStates.screenLocked ? "si" : "no" }
        // Vacío = buen momento para recargar la interfaz
        function ocupada(): string {
            if (GlobalStates.screenLocked) return "la pantalla está bloqueada"
            if (ToplevelManager.activeToplevel?.fullscreen) return "hay algo en pantalla completa"
            if (Mpris.players.values.some(p => p.isPlaying)) return "está sonando algo"
            return ""
        }
        function recargar(): void { Quickshell.reload(false) }
    }

    FileView {
        path: root.base + "/novedades.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: { try { root.modo = JSON.parse(text()).modo ?? root.modo } catch (e) {} }
    }
    FileView {
        id: estado
        path: root.base + "/novedades-estado.json"
        watchChanges: true
        onFileChanged: reload()
        onLoaded: {
            try { root.datos = JSON.parse(text()) } catch (e) { return }
            if (!String(root.datos.situacion ?? "").startsWith("Instalando")) root.ocupado = false
        }
        onLoadFailed: relee.start()
    }
    Timer { id: relee; interval: 60000; onTriggered: estado.reload() }     // la primera vez todavía no existe
}
