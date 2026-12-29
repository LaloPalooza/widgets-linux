package mx.lalo.capa

import java.text.Normalizer
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime
import java.time.ZoneId

/** Lo que Axo entendió de una frase (misma lógica que entender() de mascota/mascota.py). */
data class Entendido(
    val tipo: String,                 // foco, orden, habito, recordatorio, pendiente, duda, saludo, gracias, charla, nada
    val minutos: Int = 0, val etiqueta: String = "",
    val nombre: String = "", val meta: Int = 1, val hora: String = "",
    val texto: String = "", val cuando: Long = 0, val repetir: String? = null,
    val respuesta: String = "",
)

object Entender {
    private val NUMEROS = mapOf("un" to 1, "una" to 1, "uno" to 1, "dos" to 2, "tres" to 3, "cuatro" to 4, "cinco" to 5,
        "seis" to 6, "siete" to 7, "ocho" to 8, "nueve" to 9, "diez" to 10, "once" to 11, "doce" to 12, "trece" to 13,
        "catorce" to 14, "quince" to 15, "veinte" to 20, "media" to 30, "treinta" to 30, "cuarenta" to 40,
        "cuarenta y cinco" to 45, "sesenta" to 60)
    private val DIAS = mapOf("lunes" to 0, "martes" to 1, "miercoles" to 2, "jueves" to 3, "viernes" to 4, "sabado" to 5, "domingo" to 6)
    private const val NUM = "(\\d+|un|una|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|quince|veinte|media|treinta|cuarenta y cinco|cuarenta|sesenta)"

    fun plano(t: String): String =
        Normalizer.normalize(t.lowercase(), Normalizer.Form.NFD).replace(Regex("\\p{Mn}+"), "").trim()

    fun numero(txt: String?): Int? {
        val t = txt?.trim() ?: return null
        return t.toIntOrNull() ?: NUMEROS[t]
    }

    private fun r(p: String) = Regex(p)
    private fun MatchResult.g(i: Int): String? = groups[i]?.value

    fun horaDe(t: String): Pair<Int, Int>? {
        if (r("\\b(al )?medio ?dia\\b").containsMatchIn(t)) return 12 to 0
        if (r("\\bmedia ?noche\\b").containsMatchIn(t)) return 0 to 0
        val m = r("\\b(?:a las?|alas|tipo|como a las)\\s+(\\d{1,2}|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)" +
            "(?:[:.](\\d{2})| y (media|cuarto))?\\s*(am|a\\.m\\.|pm|p\\.m\\.|de la manana|de la tarde|de la noche|hrs|horas|h)?\\b").find(t) ?: return null
        var h = numero(m.g(1)) ?: return null
        val mi = m.g(2)?.toInt() ?: when (m.g(3)) { "media" -> 30; "cuarto" -> 15; else -> 0 }
        val suf = m.g(4) ?: ""
        if (suf.startsWith("p") || "tarde" in suf || "noche" in suf) { if (h < 12) h += 12 }
        else if ((suf.startsWith("a") || "manana" in suf) && h == 12) h = 0
        else if (suf.isEmpty() && h in 1..6) h += 12          // «a las 6» sin más: casi siempre es de la tarde
        return (h % 24) to mi
    }

    private data class Cuando(val cuando: LocalDateTime?, val repetir: String?, val resto: String)

    private fun cuandoDe(t: String, ahora: LocalDateTime): Cuando {
        var repetir: String? = null
        var resto = t
        r("\\ben $NUM (minutos?|mins?|horas?|hrs?|segundos?)\\b").find(t)?.let { m ->
            val n = (numero(m.g(1)) ?: 0).toLong(); val u = m.g(2)!!
            val c = if (u.startsWith("h")) ahora.plusHours(n) else if (u.startsWith("s")) ahora.plusSeconds(n) else ahora.plusMinutes(n)
            return Cuando(c, null, t.replace(m.value, " "))
        }
        r("\\ben (?:una )?(media hora|hora y media|una hora)\\b").find(t)?.let { m ->
            val min = mapOf("media hora" to 30L, "hora y media" to 90L, "una hora" to 60L)[m.g(1)]!!
            return Cuando(ahora.plusMinutes(min), null, t.replace(m.value, " "))
        }
        val diario = r("\\b(todos los dias|diario|cada dia|diariamente)\\b")
        if (diario.containsMatchIn(t)) { repetir = "diario"; resto = diario.replace(resto, " ") }
        var dia: LocalDate = ahora.toLocalDate()
        var explicito = false
        if (r("\\bpasado manana\\b").containsMatchIn(t)) {
            dia = dia.plusDays(2); explicito = true; resto = r("\\bpasado manana\\b").replace(resto, " ")
        } else if (r("\\bmanana\\b(?! en la)(?!\\s*$)|\\bmanana\\b$").containsMatchIn(t) &&
            !r("\\bde la manana\\b").containsMatchIn(t.replace("pasado manana", ""))) {
            dia = dia.plusDays(1); explicito = true; resto = r("\\bmanana\\b").replaceFirst(resto, " ")
        } else {
            val m = r("\\b(?:el |este |el proximo )?(lunes|martes|miercoles|jueves|viernes|sabado|domingo)\\b").find(t)
            if (m != null) {
                val hoyN = ahora.dayOfWeek.value - 1
                val dias = ((DIAS[m.g(1)]!! - hoyN) % 7 + 7) % 7
                dia = dia.plusDays((if (dias == 0) 7 else dias).toLong()); explicito = true
                resto = resto.replace(m.value, " ")
            } else if (r("\\bhoy\\b").containsMatchIn(t)) {
                resto = r("\\bhoy\\b").replace(resto, " "); explicito = true
            }
        }
        var hm = horaDe(t)
        if (hm != null) {
            resto = r("\\b(?:a las?|alas|tipo|como a las)\\s+\\S+(?:[:.]\\d{2}| y (?:media|cuarto))?\\s*(am|a\\.m\\.|pm|p\\.m\\.|de la manana|de la tarde|" +
                "de la noche|hrs|horas|h)?\\b|\\b(al )?medio ?dia\\b|\\bmedia ?noche\\b").replaceFirst(resto, " ")
        } else if (explicito) hm = 9 to 0                // «mañana» sin hora: a las 9
        else return Cuando(null, null, t)
        var cuando = LocalDateTime.of(dia, LocalTime.of(hm.first, hm.second))
        if (!cuando.isAfter(ahora)) cuando = cuando.plusDays(1)   // «a las 9» cuando ya pasaron: mañana
        return Cuando(cuando, repetir, resto)
    }

    /** Recupera el texto con sus mayúsculas y acentos tal como lo escribió Lalo. */
    private fun recuperar(texto: String, original: String): String {
        val o = Normalizer.normalize(original, Normalizer.Form.NFC)
        val p = plano(o)
        if (p.length == o.length) {
            val i = p.indexOf(texto)
            if (i >= 0) return o.substring(i, i + texto.length)
        }
        return texto
    }

    fun limpiar(texto: String, original: String): String {
        var t = r("^\\s*(que\\s+)?(tengo que|hay que|debo|necesito)\\s+").replace(texto, "")
        t = r("^\\s*(de\\s+)?(que\\s+)").replace(t, "")
        t = recuperar(r("\\s+").replace(t, " ").trim(' ', ',', '.', ';', ':'), original)
        return t.replaceFirstChar { it.uppercase() }
    }

    fun entender(frase: String, ahora: LocalDateTime = LocalDateTime.now()): Entendido {
        val original = frase.trim()
        val t = r("[¿?¡!]").replace(plano(frase), "")
        if (t.isEmpty()) return Entendido("nada")
        fun limpia(s: String) = limpiar(s, original)

        // Foco
        r("^(?:inicia(?:r)? |pon(?:me)? |empieza |arranca )?(?:un )?(foco|pomodoro|concentrar(?:me)?|enfocar(?:me)?|estudiar)" +
            "(?: de| por| durante)? ?$NUM? ?(?:minutos?|mins?|min)?(?: (?:en|para|de) (.+))?$").find(t)?.let { m ->
            val minutos = numero(m.g(2)) ?: 25
            val etiqueta = (m.g(3) ?: if (m.g(1) == "estudiar") "estudiar" else "").trim()
            return Entendido("foco", minutos = minutos.coerceIn(1, 240), etiqueta = etiqueta)
        }
        if (r("^(descanso|pausa|break)(?: de)? ?(\\d+)? ?(min|minutos)?$").containsMatchIn(t)) {
            val n = r("\\d+").find(t)?.value?.toInt() ?: 5
            return Entendido("foco", minutos = n, etiqueta = "descanso")
        }
        // Orden
        if (r("^(ordena|acomoda|organiza|limpia)(r)?( (mis|las|los|la|el))? ?(descargas|archivos|carpeta|escritorio)?$").containsMatchIn(t))
            return Entendido("orden")

        // Hábito
        val m = r("^(?:habito |nuevo habito |racha )?$NUM (vasos? de agua|vasos?|veces? .+|.+?)(?: al dia| diarios?| por dia)?(?: a las? .+)?$").find(t)
        val m2 = r("^(?:habito |nuevo habito |racha )?(.+?) $NUM veces?(?: al dia| por dia| diarias?)?(?: a las? .+)?$").find(t)
        val esHabito = t.startsWith("habito") || t.startsWith("nuevo habito") || t.startsWith("racha") ||
            r("\\b(veces|vasos?)\\b").containsMatchIn(t) || r("\\b(al dia|por dia)\\b").containsMatchIn(t)
        if (esHabito && (m != null || m2 != null) && !r("\\brecuerda").containsMatchIn(t)) {
            var nombre: String; val meta: Int?
            if (m2 != null && (m == null || !m2.g(1).isNullOrEmpty())) { nombre = m2.g(1)!!; meta = numero(m2.g(2)) }
            else { meta = numero(m!!.g(1)); nombre = m.g(2)!! }
            nombre = r("^(habito|nuevo habito|racha)\\s+").replace(nombre, "")
            if (r("^vasos?( de agua)?$").matches(nombre)) nombre = "tomar agua"
            nombre = r("\\b(al dia|por dia|diarios?|veces?)\\b").replace(nombre, "").trim()
            val hm = horaDe(t)
            return Entendido("habito", nombre = limpia(nombre), meta = (meta ?: 1).coerceIn(1, 50),
                hora = hm?.let { "%02d:%02d".format(it.first, it.second) } ?: "")
        }
        if (t.startsWith("habito ") || t.startsWith("nuevo habito ")) {
            var nombre = r("^(nuevo )?habito\\s+").replace(t, "")
            val hm = horaDe(nombre)
            nombre = r("\\b(todos los dias|diario|a las? .+)$").replace(nombre, "").trim()
            return Entendido("habito", nombre = limpia(nombre), meta = 1, hora = hm?.let { "%02d:%02d".format(it.first, it.second) } ?: "")
        }

        // Recordatorio
        val pideRe = r("^(recuerdame|recordame|recuerdeme|acuerdame|avisame|aviseme|recordatorio|no me dejes olvidar)\\s*(que\\s+|de\\s+)?")
        val pide = pideRe.containsMatchIn(t)
        val c = cuandoDe(t, ahora)
        if (pide || c.cuando != null) {
            val texto = limpia(pideRe.replace(c.resto.trim(), ""))
            if (texto.isEmpty()) return Entendido("duda", respuesta = "¿Qué te recuerdo?")
            var cuando = c.cuando
            if (cuando == null) {
                if (c.repetir != null) {
                    cuando = ahora.withHour(9).withMinute(0).withSecond(0).withNano(0)
                    if (!cuando.isAfter(ahora)) cuando = cuando.plusDays(1)
                } else return Entendido("duda", respuesta = "¿A qué hora te recuerdo «$texto»? Ej.: «… mañana a las 9» o «… en 20 minutos».")
            }
            return Entendido("recordatorio", texto = texto, cuando = cuando!!.atZone(ZoneId.systemDefault()).toEpochSecond(), repetir = c.repetir)
        }

        // Pendiente
        r("^(anota(?:me)?|apunta(?:me)?|pendiente|agrega|tengo que|hay que|debo|no olvidar)\\s*(que\\s+)?(.+)$").find(t)?.let {
            return Entendido("pendiente", texto = limpia(it.g(3)!!))
        }
        if (r("^(hola|que onda|buenas|buenos dias|buenas tardes|buenas noches|hey)\\b").containsMatchIn(t)) return Entendido("saludo")
        if (r("^(gracias|grax|muchas gracias)\\b").containsMatchIn(t)) return Entendido("gracias")
        return Entendido("charla", texto = original)
    }

    fun fechaBonita(ts: Long): String {
        val d = LocalDateTime.ofEpochSecond(ts, 0, ZoneId.systemDefault().rules.getOffset(java.time.Instant.ofEpochSecond(ts)))
        val hoy = LocalDate.now()
        val h = "%02d:%02d".format(d.hour, d.minute)
        val dias = listOf("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
        return when {
            d.toLocalDate() == hoy -> "hoy $h"
            d.toLocalDate() == hoy.plusDays(1) -> "mañana $h"
            d.toLocalDate().toEpochDay() - hoy.toEpochDay() < 7 -> "${dias[d.dayOfWeek.value - 1]} $h"
            else -> "%02d/%02d %s".format(d.dayOfMonth, d.monthValue, h)
        }
    }

    @Suppress("unused") private val lunes = DayOfWeek.MONDAY
}
