package mx.lalo.capa

import android.os.Handler
import android.os.Looper
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.Color
import java.time.LocalDateTime

/** Estado de Axo (equivale a mascota/qml/MascotaState.qml). */
object Axo {
    private val h = Handler(Looper.getMainLooper())
    var pasajero by mutableStateOf("")
    var globo by mutableStateOf("")
    var reloj by mutableLongStateOf(System.currentTimeMillis())
    /** Pestaña de su panel (para abrirlo directo en Estilo). */
    var pestana by mutableStateOf("casa")
    var panelAbierto by mutableStateOf(false)
    /** Se sube (sin abrir su panel) mientras el menú de apps está encima. */
    var escondido by mutableStateOf(false)
    /** De chismosa: se subió y anda asomándose por las orillas del inicio (asomo = por dónde, en este momento). */
    var deChisme by mutableStateOf(false)
    var asomo by mutableStateOf<Borde?>(null)
    /** Se pidió desde Estilo: una vez en el inicio y otra en la siguiente app; cada una espera a que se pueda. */
    var pedido by mutableStateOf(false)
    var pedidoFuera by mutableStateOf(false)
    /** Qué pasó la última vez que quiso salir sobre otra app (se ve en Estilo). */
    var ultimaFuera by mutableStateOf("")
    private val quitarPasajero = Runnable { pasajero = "" }
    private val quitarGlobo = Runnable { globo = "" }

    fun sentir(animo: String, ms: Long) = h.post { pasajero = animo; h.removeCallbacks(quitarPasajero); h.postDelayed(quitarPasajero, ms) }
    fun decirGlobo(texto: String, ms: Long) = h.post { globo = texto; h.removeCallbacks(quitarGlobo); h.postDelayed(quitarGlobo, ms) }

    fun decir(frase: String): AxoDatos.Respuesta {
        val r = AxoDatos.decir(frase)
        if (r.texto.isNotEmpty()) decirGlobo(r.texto, 6000)
        sentir(if (r.animo == "feliz") "feliz" else r.animo, 2500)
        return r
    }

    val variedades = listOf(
        Triple("tema", "Tema", "" to ""), Triple("leucistico", "Leucístico", "#fde4ec" to "#f0679a"),
        Triple("rosa", "Rosa", "#f7b6cf" to "#e8608f"), Triple("dorado", "Dorado", "#f8dc8c" to "#f08a4b"),
        Triple("lavanda", "Lavanda", "#dccaf4" to "#9d6fe0"), Triple("menta", "Menta", "#c8f0de" to "#3fb68b"),
        Triple("melanico", "Melánico", "#4b4458" to "#8d7bb5"), Triple("propio", "Propio", "" to ""),
    )

    data class Colores(val cuerpo: Color, val branquias: Color, val mejillas: Color, val ojos: Color)

    /** «tema» sigue los colores del fondo en vivo (como primaryFixed en end-4). */
    @Composable
    fun colores(): Colores {
        val claro = LocalPaleta.current.claro
        val v = variedades.find { it.first == Ajustes.variedad }
        val cuerpo = when (Ajustes.variedad) {
            "tema" -> claro.primaryContainer
            "propio" -> colorDe(Ajustes.cuerpo)
            else -> colorDe(v?.third?.first ?: "#f7b6cf")
        }
        val base = claro.inversePrimary.aHsl()
        val branquias = when (Ajustes.variedad) {
            "tema" -> hsl(base[0], (base[1] * 1.25f + 0.2f).coerceAtMost(1f), maxOf(0.42f, base[2] * 0.78f))
            "propio" -> colorDe(Ajustes.branquias)
            else -> colorDe(v?.third?.second ?: "#e8608f")
        }
        val b = branquias.aHsl()
        val mejillas = hsl(b[0], (b[1] + 0.1f).coerceAtMost(1f), (b[2] + 0.12f).coerceAtMost(0.75f))
        val ojos = if (cuerpo.aHsl()[2] < 0.45f) Color(0xFFF5EEF8) else Color(0xFF2A1720)
        return Colores(cuerpo, branquias, mejillas, ojos)
    }

    val hora get() = LocalDateTime.now().hour
    val deNoche get() = Ajustes.dormir && (if (Cuidados.personalidad == "dormilon") hora in 0..7 || hora == 23 else hora in 1..5)

    /** Mismo orden de prioridad que en Linux: pasajero > concentrado > sudando > cansado > dormido > música > normal. */
    val animo: String get() {
        @Suppress("UNUSED_VARIABLE") val t = reloj
        val f = AxoDatos.datos.foco
        return when {
            pasajero.isNotEmpty() -> pasajero
            f != null && f.pausado == null && f.etiqueta != "descanso" -> "concentrado"
            Cuidados.dormida -> "dormido"
            Ajustes.sistema && Sistema.caliente -> "sudando"
            Ajustes.sistema && Sistema.bateriaBaja -> "cansado"
            deNoche -> "dormido"
            Ajustes.musica && Musica.sonando -> "musica"
            Cuidados.falta != null -> "triste"
            else -> "normal"
        }
    }

    val accesorio: String get() {
        val a = animo
        if (a == "concentrado") return "banda"
        if (a == "musica") return "audifonos"
        if (!Ajustes.festividades) return ""
        val n = LocalDateTime.now(); val m = n.monthValue; val d = n.dayOfMonth; val hh = n.hour
        return when {
            (m == 10 && d == 31) || (m == 11 && d <= 2) -> "calavera"
            m == 9 && (d == 15 || d == 16) -> "sombrero"
            m == 12 || (m == 1 && d <= 6) -> "gorro"
            n.dayOfWeek.value == 5 && hh >= 18 -> "chela"
            hh in 7..9 -> "cafe"
            (hh == 13 && n.minute >= 30) || hh == 14 -> "taco"
            else -> ""
        }
    }

    val leyenda: String get() {
        val f = AxoDatos.datos.foco
        return when (animo) {
            "concentrado" -> "Foco" + (if (!f?.etiqueta.isNullOrEmpty()) ": ${f!!.etiqueta}" else "")
            "sudando" -> "¡Qué calor! ${Sistema.temperatura.toInt()} °C"
            "cansado" -> "Batería baja…"; "dormido" -> "Zzz…"; "musica" -> "¡Buena rola!"; "festeja" -> "¡Bien!"
            "sorpresa" -> "¡Ey!"; "enamorado" -> "♥"; "pensando" -> "A ver…"; "escucha" -> "Te escucho"
            "mareado" -> "Todo da vueltas…"; "enojado" -> "¡Oye!"; "comiendo" -> "¡Ñam, ñam!"
            "triste" -> when (Cuidados.falta) { "comida" -> "Tengo hambrita…"; "energia" -> "Me falta dormir…"; else -> "¿Un cariñito?" }
            else -> mapOf("cafe" to "Un cafecito de olla", "taco" to "Hora del taco", "chela" to "Viernes de chelas",
                "calavera" to "Día de Muertos", "sombrero" to "¡Viva México!", "gorro" to "¡Felices fiestas!")[accesorio]
                ?: mapOf("dormilon" to "Cinco minutitos más…", "chismoso" to "¿Ya supiste?", "jugueton" to "¿Jugamos?", "grunon" to "Hmm…")[Cuidados.personalidad] ?: "Todo listo"
        }
    }
}
