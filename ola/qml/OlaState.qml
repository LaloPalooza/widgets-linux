pragma Singleton
pragma ComponentBehavior: Bound

import qs.services
import qs.modules.common
import qs.modules.ii.lalo
import QtQuick
import Quickshell
import Quickshell.Io

// Ola pegada a la barra que se mueve con el audio. cava solo corre si la ola está activa (y, si así se
// pide, solo mientras suena algo).
Singleton {
    id: root

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property alias ajustes: saved
    readonly property bool sonando: MprisController.activePlayer?.isPlaying ?? false
    readonly property bool escuchando: saved.activa && !Config.options.bar.vertical && (!saved.soloMusica || sonando)
    property var niveles: []           // 0..1, ya suavizados

    function poner(clave, valor) {
        saved[clave] = valor
        guardar.restart()
    }

    Timer { id: guardar; interval: 400; onTriggered: file.writeAdapter() }

    // Sin audio: la ola baja despacio a su forma de reposo
    Timer {
        running: !root.escuchando && root.niveles.some(v => v > 0.002)
        interval: 33
        repeat: true
        onTriggered: root.niveles = root.niveles.map(v => v * 0.85)
    }

    // Interruptor «Modo rendimiento»: cava toma su configuración (cuadros por segundo) solo al arrancar
    Connections {
        target: Modo
        function onOptimizadoChanged() {
            if (!cava.running) return
            cava.running = false
            Qt.callLater(() => cava.running = Qt.binding(() => root.escuchando))
        }
    }

    Process {
        id: cava
        running: root.escuchando
        command: ["cava", "-p", root.base + (Modo.optimizado ? "/lalo-widgets/ola-cava.conf" : "/lalo-widgets/ola-cava-normal.conf")]
        stdout: SplitParser {
            onRead: data => {
                const crudos = data.split(";").filter(p => p.length).map(p => Math.min(1, saved.sensibilidad * parseFloat(p) / 1000))
                const antes = root.niveles
                const s = saved.suavidad * saved.suavidad      // a 30 cuadros/s: misma sensación que «suavidad» a 60
                const nuevos = crudos.map((v, i) => isNaN(v) ? 0 : (antes[i] ?? 0) * s + v * (1 - s))
                // Sin cambio visible (silencio, pausa entre pistas): no redibujar la barra
                if (nuevos.length === antes.length && nuevos.every((v, i) => Math.abs(v - antes[i]) < 0.004)) return
                root.niveles = nuevos
            }
        }
    }

    FileView {
        id: file
        path: root.base + "/lalo-widgets/ola.json"
        watchChanges: true
        onFileChanged: reload()
        onLoadFailed: error => { if (error === FileViewError.FileNotFound) writeAdapter() }
        JsonAdapter {
            id: saved
            property bool activa: true
            property real altura: 46          // px debajo de la barra
            property real sensibilidad: 1.2
            property real suavidad: 0.55      // 0 = nerviosa, 0.9 = muy lenta
            property real opacidad: 0.7
            property string color: "barra"    // barra | acento | blanco
            property bool simetrica: true     // graves al centro
            property bool soloMusica: true    // cava solo mientras suena algo
        }
    }
}
