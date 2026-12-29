pragma Singleton
pragma ComponentBehavior: Bound

import qs
import qs.services
import qs.modules.common
import qs.modules.common.widgets
import qs.modules.ii.lalo
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris

// Estado de la mascota: ajustes (~/.config/lalo-widgets/mascota.json), datos (pendientes, recordatorios,
// hábitos y foco en ~/.local/share/lalo-widgets/mascota/datos.json, los escribe mascota.py), ánimo y avisos.
Singleton {
    id: root

    readonly property string base: Quickshell.env("XDG_CONFIG_HOME") || (Quickshell.env("HOME") + "/.config")
    readonly property string datosDir: (Quickshell.env("XDG_DATA_HOME") || (Quickshell.env("HOME") + "/.local/share")) + "/lalo-widgets/mascota"
    readonly property string script: base + "/lalo-widgets/mascota.py"

    // ---------- ajustes ----------
    readonly property var defecto: ({
        personaje: "arana", nombre: "Axo", nombreArana: "Teji", ojosArana: "kawaii", variedad: "tema", cuerpo: "#f7b6cf", branquias: "#e8608f", ojos: "brillantes", contorno: true,
        tamano: 1.15, hilo: 70, tipoHilo: "cadena", abrirAlPasar: true, columpio: true, seguirMouse: true, chisme: "normal", sincronizar: false,
        musica: true, sistema: true, avisos: true, festividades: true, dormir: true, carpeta: ""
    })
    property var guardados: ({})
    readonly property var ajustes: Object.assign({}, defecto, guardados)
    // Personaje que cuelga de la barra. Cada uno guarda su nombre y sus ojos.
    readonly property var personajes: [{ id: "arana", tipo: "Arañita" }, { id: "ajolote", tipo: "Ajolote" }]
    readonly property bool arana: ajustes.personaje !== "ajolote"
    readonly property string personaje: arana ? "arana" : "ajolote"
    readonly property string ojos: ojosDe(personaje)
    readonly property string nombre: nombreDe(personaje)
    // la arañita baja en su hilo de seda, salvo que hayas elegido otra cosa
    readonly property string tipoHilo: guardados.tipoHilo ?? (arana ? "hilo" : "cadena")
    function ojosDe(quien) { return quien === "arana" ? ajustes.ojosArana : ajustes.ojos }
    function nombreDe(quien) {
        const n = String((quien === "arana" ? ajustes.nombreArana : ajustes.nombre) || "").trim()
        return n || (quien === "arana" ? "Teji" : "Axo")
    }
    function ponerOjos(v) { ajustar(arana ? "ojosArana" : "ojos", v) }
    function ponerNombre(v) { if (v.trim()) ajustar(arana ? "nombreArana" : "nombre", v.trim()) }
    function ajustar(clave, valor) {
        const g = Object.assign({}, guardados)
        g[clave] = valor
        guardados = g
        guardarAjustes.restart()
    }
    Timer { id: guardarAjustes; interval: 400; onTriggered: archivoAjustes.setText(JSON.stringify(root.guardados, null, 1)) }
    FileView {
        id: archivoAjustes
        path: root.base + "/lalo-widgets/mascota.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: { try { root.guardados = JSON.parse(text()) } catch (e) {} }
    }

    // ---------- colores ----------
    // Variedades de ajolote. «tema» sigue el color de end-4 en vivo (cambia con el fondo o el selector de colores).
    readonly property var variedades: [
        { id: "tema", nombre: "Tema", cuerpo: "", branquias: "" },
        { id: "leucistico", nombre: "Leucístico", cuerpo: "#fde4ec", branquias: "#f0679a" },
        { id: "rosa", nombre: "Rosa", cuerpo: "#f7b6cf", branquias: "#e8608f" },
        { id: "dorado", nombre: "Dorado", cuerpo: "#f8dc8c", branquias: "#f08a4b" },
        { id: "lavanda", nombre: "Lavanda", cuerpo: "#dccaf4", branquias: "#9d6fe0" },
        { id: "menta", nombre: "Menta", cuerpo: "#c8f0de", branquias: "#3fb68b" },
        { id: "melanico", nombre: "Melánico", cuerpo: "#4b4458", branquias: "#8d7bb5" },
        { id: "propio", nombre: "Propio", cuerpo: "", branquias: "" }
    ]
    function tonoDe(c, s, l) { return Qt.hsla(Math.max(0, c.hslHue), s, l, 1) }
    readonly property color temaBase: Appearance.m3colors.m3primaryFixedDim
    readonly property color colorCuerpo: ajustes.variedad === "tema" ? Appearance.m3colors.m3primaryFixed
        : ajustes.variedad === "propio" ? ajustes.cuerpo
        : (variedades.find(v => v.id === ajustes.variedad)?.cuerpo ?? "#f7b6cf")
    readonly property color colorBranquias: ajustes.variedad === "tema"
        ? tonoDe(temaBase, Math.min(1, temaBase.hslSaturation * 1.25 + 0.2), Math.max(0.42, temaBase.hslLightness * 0.78))
        : ajustes.variedad === "propio" ? ajustes.branquias
        : (variedades.find(v => v.id === ajustes.variedad)?.branquias ?? "#e8608f")
    readonly property color colorMejillas: tonoDe(colorBranquias, Math.min(1, colorBranquias.hslSaturation + 0.1),
                                                  Math.min(0.75, colorBranquias.hslLightness + 0.12))
    readonly property color colorOjos: colorCuerpo.hslLightness < 0.45 ? "#f5eef8" : "#2a1720"

    // ---------- datos ----------
    property var datos: ({ pendientes: [], recordatorios: [], habitos: [], foco: null })
    readonly property var pendientes: (datos.pendientes ?? []).filter(p => !p.hecho)
    readonly property var recordatorios: (datos.recordatorios ?? []).slice().sort((x, y) => x.cuando - y.cuando)
    readonly property var habitos: datos.habitos ?? []
    readonly property var foco: datos.foco ?? null
    FileView {
        id: archivoDatos
        path: root.datosDir + "/datos.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: { try { root.datos = JSON.parse(text()) } catch (e) {} }
    }

    function hoy() { return Qt.formatDate(new Date(), "yyyy-MM-dd") }
    function hechoHoy(h) { return h.dias?.[hoy()] ?? 0 }
    function hora(ts) {
        const d = new Date(ts * 1000), n = new Date()
        const hm = Qt.formatTime(d, "HH:mm")
        if (d.toDateString() === n.toDateString()) return "hoy " + hm
        const m = new Date(n.getTime() + 86400000)
        if (d.toDateString() === m.toDateString()) return "mañana " + hm
        return Qt.locale("es_MX").toString(d, "ddd d MMM") + " " + hm
    }

    // ---------- órdenes a mascota.py (una a la vez, en fila) ----------
    property var fila: []
    signal respuesta(var r, var args)
    function ejecutar(args) {
        fila = [...fila, args]
        if (!proceso.running) siguiente()
    }
    function siguiente() {
        if (!fila.length) return
        proceso.args = fila[0]
        fila = fila.slice(1)
        proceso.command = ["python3", script, ...proceso.args]
        proceso.running = true
    }
    Process {
        id: proceso
        property var args: []
        stdout: StdioCollector {
            onStreamFinished: {
                let r = {}
                try { r = JSON.parse(text) } catch (e) {}
                root.respuesta(r, proceso.args)
                root.alResponder(r, proceso.args)
            }
        }
        onExited: root.siguiente()
    }
    function alResponder(r, args) {
        archivoDatos.reload()            // mascota.py reemplaza el archivo de un jalón: se vuelve a leer siempre
        if (args[0] === "decir") {
            if (r.respuesta) decirGlobo(r.respuesta, 6000)
            sentir(r.animo === "feliz" ? "feliz" : r.animo || "feliz", 2500)
        } else if (args[0] === "habito-sumar" && r.cumplido) {
            decirGlobo(r.racha > 1 ? "¡Meta cumplida! Racha de " + r.racha + " días" : "¡Meta de hoy cumplida!", 5000)
            sentir("festeja", 3500)
        } else if (args[0] === "disparar" && r.texto) {
            decirGlobo("Te recuerdo: " + r.texto, 15000)
            sentir("sorpresa", 4000)
        } else if (args[0] === "vida") alVivir(r, args)
        if (args[0] !== "vida" && r.premio?.length) { decirGlobo("Ganaste: " + r.premio.join(" y "), 4500); archivoVida.reload() }
        if (r.nuevos?.length) { nuevoAdorno.cual = r.nuevos[0]; nuevoAdorno.restart() }
    }

    // ---------- vida: hambre, energía, cariño, despensa, casa y personalidad (vida.json, lo escribe mascota_vida.py) ----------
    property var vida: ({})
    property var catalogo: ({ comidas: [], adornos: [], chile: [] })
    readonly property var despensa: vida.resumen?.despensa ?? ({})
    readonly property var desbloqueados: vida.resumen?.desbloqueados ?? ["alga"]
    readonly property string personalidad: vida.resumen?.personalidad ?? "tranquilo"
    readonly property string textoPersonalidad: ({ dormilon: "Dormilón", chismoso: "Chismoso", jugueton: "Juguetón", grunon: "Gruñón" })[personalidad] ?? "Tranquilo"
    FileView {
        id: archivoVida
        path: root.datosDir + "/vida.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: { try { root.vida = JSON.parse(text()) } catch (e) {} }
    }
    FileView {
        path: root.base + "/lalo-widgets/mascota-catalogo.json"
        onLoaded: { try { root.catalogo = JSON.parse(text()) } catch (e) {} }
    }
    function nivel(k) {                  // igual que nivel() en mascota_vida.py
        const b = vida.barras?.[k]
        if (!b) return k === "carino" ? 60 : 70
        if (!b.t) return b.v
        const ritmo = k === "energia" && vida.luz?.v === false ? 25 : -({ comida: 1.5, energia: 1.2, carino: 1 })[k]
        return Math.max(10, Math.min(100, b.v + ritmo * Math.max(0, ahora - b.t) / 3600))
    }
    readonly property bool dormida: vida.luz?.v === false && nivel("energia") < 100
    readonly property string falta: ["comida", "energia", "carino"].filter(k => nivel(k) < 25).sort((x, y) => nivel(x) - nivel(y))[0] ?? ""
    function llevas(k) { return (k === "atrapar" || k === "columpio" ? vida.record?.[k] : vida.resumen?.cuentas?.[k]) ?? 0 }
    function adorno(lugar) { const id = vida.casa ? vida.casa[lugar]?.id : lugar === "izq" ? "alga" : ""; return catalogo.adornos.find(x => x.id === id)?.capas ?? [] }
    function vivir(...args) { ejecutar(["vida", ...args.map(String)]) }
    property real ultimaCaricia: 0
    function acariciar() { if (Date.now() - ultimaCaricia > 5000) { ultimaCaricia = Date.now(); vivir("caricia") } }
    Timer { id: nuevoAdorno; property string cual; interval: 3000; onTriggered: root.decirGlobo("¡Adorno nuevo para su casa: " + cual + "!", 6000) }
    function alVivir(r, args) {
        archivoVida.reload()
        if (args[1] === "dar" && r.texto) { sentir(r.animo, 2400); decirGlobo(r.texto, 3000) }
        else if (args[1] === "dia" && r.premio?.length) decirGlobo("Regalo de hoy: " + r.premio.join(" y "), 5000)
        else if (args[1] === "luz" && args[2] === "off" && nivel("energia") >= 100) decirGlobo("¡Pero si no tengo sueño!", 3000)
    }
    Component.onCompleted: vivir("dia")
    readonly property string fecha: Qt.formatDate(reloj, "yyyy-MM-dd")
    onFechaChanged: vivir("dia")

    // Repite lo que dices con su voz. El micrófono se abre solo con el botón y nada se guarda.
    property string eco: ""
    function repetir() { if (loro.running) { loro.running = false; eco = "" } else { loro.running = true; vivir("rasgo", "chismoso") } }
    Process {
        id: loro
        command: ["python3", root.script, "vida", "eco"]
        stdout: SplitParser {
            onRead: l => {
                let e = ""
                try { e = JSON.parse(l).eco } catch (x) { return }
                root.eco = e === "oyendo" || e === "hablando" ? e : ""
                if (e === "silencio") root.decirGlobo("No te oí…", 2500)
                else if (e === "sinmicro") root.decirGlobo("No pude usar el micrófono", 3000)
            }
        }
        onExited: root.eco = ""
    }
    // La misma mascota en el celular: atiende a la Capa en la wifi, solo si se activa en Estilo
    property string codigoEnlace: ""
    property bool puertoOcupado: false
    property real ultimoEnlace: 0
    Process {
        id: enlace
        command: ["python3", root.script, "vida", "servir"]
        running: root.ajustes.sincronizar === true
        stdout: SplitParser {
            onRead: l => { try { const m = JSON.parse(l); if (m.codigo) { root.codigoEnlace = m.codigo; root.puertoOcupado = false } if (m.ocupado) root.puertoOcupado = true; if (m.enlace) { root.ultimoEnlace = m.enlace; archivoVida.reload() } } catch (e) {} }
        }
    }

    function decir(texto) { if (texto.trim()) { sentir("pensando", 8000); ejecutar(["decir", texto.trim()]) } }

    // ---------- foco ----------
    property real ahora: Date.now() / 1000
    Timer {             // reloj: cada segundo con foco o panel abierto; si no, cada 20 s (recordatorios)
        interval: root.foco || root.panelAbierto ? 1000 : 20000
        running: true
        repeat: true
        triggeredOnStart: true
        onTriggered: { root.ahora = Date.now() / 1000; root.revisar() }
    }
    property bool panelAbierto: false
    readonly property int restante: foco ? Math.max(0, Math.round(foco.fin - (foco.pausado || ahora))) : 0
    function mmss(s) { return String(Math.floor(s / 60)).padStart(2, "0") + ":" + String(s % 60).padStart(2, "0") }
    readonly property string textoFoco: foco ? mmss(Math.max(0, restante)) : "25:00"
    readonly property bool descanso: foco?.etiqueta === "descanso"

    property var avisados: ({})          // ids ya mandados a disparar (evita repetir mientras mascota.py responde)
    function revisar() {
        if (foco && !foco.pausado && restante <= 0 && !avisados["foco" + foco.inicio]) {
            avisados["foco" + foco.inicio] = true
            ejecutar(["foco-fin"])
            decirGlobo(descanso ? "¡Se acabó el descanso!" : "¡Foco terminado! Toca descanso de 5", 10000)
            sentir("festeja", 4000)
        }
        for (const r of recordatorios) {
            const clave = r.id + "@" + r.cuando
            if (r.cuando <= ahora && !avisados[clave]) {
                avisados[clave] = true
                ejecutar(["disparar", r.id])
            }
        }
        const hm = Qt.formatTime(new Date(), "HH:mm")
        for (const h of habitos) {
            if (h.hora && hm >= h.hora && h.avisado !== hoy() && !avisados[h.id + hoy()]) {
                avisados[h.id + hoy()] = true
                ejecutar(["habito-avisar", h.id])
                if (hechoHoy(h) < h.meta) { decirGlobo(h.nombre + ": llevas " + hechoHoy(h) + " de " + h.meta, 10000); sentir("sorpresa", 3000) }
            }
        }
    }

    // ---------- globo de diálogo ----------
    property string globo: ""
    function decirGlobo(texto, ms) { globo = texto; quitarGlobo.interval = ms || 5000; quitarGlobo.restart() }
    Timer { id: quitarGlobo; onTriggered: root.globo = "" }

    // ---------- ánimo ----------
    property string pasajero: ""          // ánimo por unos segundos (festeja, sorpresa, enamorado…)
    function sentir(animo, ms) { pasajero = animo; quitarPasajero.interval = ms || 2500; quitarPasajero.restart() }
    Timer { id: quitarPasajero; onTriggered: root.pasajero = "" }

    property real temperatura: 0
    Process {
        id: termometro
        command: ["sh", "-c", "cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null"]
        stdout: StdioCollector {
            onStreamFinished: {
                const v = text.split("\n").map(Number).filter(n => n > 0 && n < 130000)
                root.temperatura = v.length ? Math.max(...v) / 1000 : 0
            }
        }
    }
    Timer {
        interval: Modo.optimizado ? 40000 : 20000
        running: root.ajustes.sistema
        repeat: true
        triggeredOnStart: true
        onTriggered: termometro.running = true
    }

    readonly property bool musicaSonando: ajustes.musica && Mpris.players.values.some(p => p.isPlaying)
    property date reloj: new Date()
    Timer { interval: 60000; running: true; repeat: true; onTriggered: root.reloj = new Date() }
    readonly property int horaDia: reloj.getHours()
    readonly property bool deNoche: ajustes.dormir && (personalidad === "dormilon" ? horaDia < 8 || horaDia === 23 : horaDia >= 1 && horaDia < 6)
    readonly property bool bateriaBaja: ajustes.sistema && Battery.available && Battery.isLowAndNotCharging
    readonly property bool caliente: ajustes.sistema && temperatura >= 88

    readonly property string animo: pasajero !== "" ? pasajero
        : foco && !foco.pausado && !descanso ? "concentrado"
        : dormida ? "dormido"
        : caliente ? "sudando"
        : bateriaBaja ? "cansado"
        : deNoche ? "dormido"
        : musicaSonando ? "musica"
        : falta !== "" ? "triste"
        : "normal"

    // Festividades y antojos (México)
    readonly property string accesorio: {
        if (animo === "concentrado") return "banda"
        if (animo === "musica") return "audifonos"
        if (!ajustes.festividades) return ""
        const m = reloj.getMonth() + 1, d = reloj.getDate(), dia = reloj.getDay(), h = horaDia
        if ((m === 10 && d === 31) || (m === 11 && d <= 2)) return "calavera"
        if (m === 9 && (d === 15 || d === 16)) return "sombrero"
        if (m === 12 || (m === 1 && d <= 6)) return "gorro"
        if (dia === 5 && h >= 18) return "chela"
        if (h >= 7 && h < 10) return "cafe"
        if ((h === 13 && reloj.getMinutes() >= 30) || h === 14) return "taco"
        return ""
    }
    readonly property string leyenda: ({
        concentrado: "Foco" + (foco?.etiqueta ? ": " + foco.etiqueta : ""), sudando: "¡Qué calor! " + Math.round(temperatura) + " °C",
        cansado: "Batería baja…", dormido: "Zzz…", musica: "¡Buena rola!", festeja: "¡Bien!", sorpresa: "¡Ey!",
        enamorado: "♥", pensando: "A ver…", escucha: "Te escucho", mareado: "Todo da vueltas…", enojado: "¡Oye!", comiendo: "¡Ñam, ñam!",
        triste: ({ comida: "Tengo hambrita…", energia: "Me falta dormir…" })[falta] ?? "¿Un cariñito?"
    })[animo] ?? ({ cafe: "Un cafecito de olla", taco: "Hora del taco", chela: "Viernes de chelas", calavera: "Día de Muertos",
                     sombrero: "¡Viva México!", gorro: "¡Felices fiestas!" })[accesorio]
        ?? ({ dormilon: "Cinco minutitos más…", chismoso: "¿Ya supiste?", jugueton: "¿Jugamos?", grunon: "Hmm…" })[personalidad] ?? "Todo listo"

    // Reacciona a las notificaciones (incluye las del celular de PozolPhone)
    Connections {
        target: Notifications
        enabled: root.ajustes.avisos
        function onNotify(n) {
            if (n?.appName === "Ajolote") return
            root.sentir("sorpresa", 2200)
        }
    }

    // qs -c ii ipc call mascota decir "recuérdame…" | festejar | estado
    IpcHandler {
        target: "mascota"
        function decir(texto: string): void { root.decir(texto) }
        function festejar(): void { root.sentir("festeja", 3500) }
        function sentir(animo: string): void { root.sentir(animo, 4000) }
        function globo(texto: string): void { root.decirGlobo(texto, 6000) }
    }
}
