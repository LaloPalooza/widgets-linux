package mx.lalo.capa

import android.content.Context
import android.os.Handler
import android.os.Looper
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.time.LocalDate
import kotlin.random.Random

/** Un dibujo del catálogo: color, trazo SVG y grosor (0 = relleno). */
data class Trozo(val color: Long, val trazo: String, val grosor: Float)
data class Comida(val id: String, val nombre: String, val llena: Int, val gusta: List<String>, val capas: List<Trozo>)
data class Adorno(val id: String, val nombre: String, val lugar: String, val ancho: Int, val pide: Map<String, Int>, val capas: List<Trozo>)

/** mascota/compartido/mascota-catalogo.json: el mismo archivo que usa Linux (Gradle lo mete a los assets). */
class Catalogo(json: String) {
    val comidas: List<Comida>; val adornos: List<Adorno>; val chile: List<Trozo>
    init {
        val o = JSONObject(json)
        fun <T> JSONArray.cada(f: (JSONObject) -> T) = (0 until length()).map { f(getJSONObject(it)) }
        fun capas(a: JSONArray) = (0 until a.length()).map { a.getJSONArray(it) }.map { Trozo(0xFF000000L or it.getString(0).drop(1).toLong(16), it.getString(1), it.optDouble(2, 0.0).toFloat()) }
        comidas = o.getJSONArray("comidas").cada { c -> Comida(c.getString("id"), c.getString("nombre"), c.getInt("llena"),
            c.getJSONArray("gusta").let { g -> (0 until g.length()).map { g.getString(it) } }, capas(c.getJSONArray("capas"))) }
        chile = capas(o.getJSONArray("chile"))
        adornos = o.getJSONArray("adornos").cada { a -> Adorno(a.getString("id"), a.getString("nombre"), a.getString("lugar"), a.optInt("ancho", 1),
            a.getJSONObject("pide").let { p -> p.keys().asSequence().associateWith { p.getInt(it) } }, capas(a.getJSONArray("capas"))) }
    }
}

data class Marca<T>(val v: T, val t: Long)
data class Trato(val ok: Boolean, val animo: String, val texto: String, val favorito: Boolean = false)

/**
 * Reglas de la vida de la mascota: gemelas de mascota/mascota_vida.py (las dos pasan mascota/prueba-vida.json; si se cambia una, se cambia
 * la otra). Lo que solo crece va por equipo y al juntar gana el número mayor; lo que se reemplaza lleva su hora y gana lo más nuevo.
 */
class Vida(var yo: String, val cat: Catalogo) {
    val barras = linkedMapOf("comida" to Marca(70.0, 0L), "energia" to Marca(70.0, 0L), "carino" to Marca(60.0, 0L))
    val cuenta = mutableMapOf<String, MutableMap<String, Int>>()
    val dias = mutableMapOf<String, MutableMap<String, MutableMap<String, Int>>>()
    val casa = mutableMapOf("izq" to Marca("alga", 0L))
    var luz = Marca(true, 0L)
    val record = mutableMapOf<String, Int>()
    var pagados = listOf<String>(); var vistos = listOf("alga"); var bano = 0L

    fun nivel(k: String, ahora: Long): Double {
        val b = barras.getValue(k); if (b.t == 0L) return b.v
        val ritmo = if (k == "energia" && !luz.v) DESCANSA else -BAJA.getValue(k)
        return (b.v + ritmo * maxOf(0, ahora - b.t) / 3600).coerceIn(10.0, 100.0)
    }
    fun mover(k: String, cuanto: Double, ahora: Long) { barras[k] = Marca(Math.round((nivel(k, ahora) + cuanto).coerceIn(10.0, 100.0) * 100) / 100.0, ahora) }
    fun dormida(ahora: Long) = !luz.v && nivel("energia", ahora) < 100
    fun despertar(ahora: Long) { if (!luz.v && !dormida(ahora)) { mover("energia", 0.0, ahora); luz = Marca(true, ahora) } }
    fun sumar(clave: String, n: Int = 1) { val c = cuenta.getOrPut(yo) { mutableMapOf() }; c[clave] = (c[clave] ?: 0) + n }
    fun total(clave: String) = cuenta.values.sumOf { it[clave] ?: 0 }
    fun despensa(): Map<String, Int> = cat.comidas.associate { it.id to total("g:" + it.id) - total("u:" + it.id) }.filterValues { it > 0 }
    fun rasgo(cual: String, n: Int, hoy: String) { val d = dias.getOrPut(hoy) { mutableMapOf() }.getOrPut(yo) { mutableMapOf() }; d[cual] = (d[cual] ?: 0) + n }
    fun personalidad(hoy: String): String {
        val desde = LocalDate.parse(hoy).minusDays(13).toString()
        val s = RASGOS.associateWith { r -> dias.filterKeys { it in desde..hoy }.values.sumOf { e -> e.values.sumOf { it[r] ?: 0 } } }
        val orden = s.values.sortedDescending()
        return if (orden[0] >= 6 && orden[0] > orden[1]) RASGOS.first { s[it] == orden[0] } else "tranquilo"
    }
    fun llevas(k: String) = if (k in JUEGOS) record[k] ?: 0 else total(k)
    fun desbloqueados() = cat.adornos.filter { a -> a.pide.all { (k, n) -> llevas(k) >= n } }.map { it.id }
    fun darComida(n: Int, azar: Random) = List(n) { cat.comidas.random(azar).also { c -> sumar("g:" + c.id) }.nombre }
    /** Premio por pendiente, foco, hábito o día nuevo. Cada cosa paga una sola vez. */
    fun ganar(tipo: String, clave: String, ahora: Long, azar: Random, minutos: Int = 25): List<String> {
        if (clave in pagados) return emptyList()
        pagados = (pagados + clave).takeLast(80)
        return when (tipo) {
            "foco" -> { mover("energia", minOf(40, 5 + minutos).toDouble(), ahora); sumar("focos"); darComida(if (minutos >= 25) 2 else 1, azar) }
            "habito" -> { mover("carino", 8.0, ahora); sumar("habitos"); darComida(1, azar) }
            "pendiente" -> { sumar("pendientes"); darComida(1, azar) }
            else -> darComida(2, azar)
        }
    }
    fun alimentar(id: String, personaje: String, ahora: Long): Trato {
        val c = cat.comidas.find { it.id == id }
        if (c == null || (despensa()[id] ?: 0) == 0) return Trato(false, "pensando", "Ya no hay. Termina un pendiente, un foco o juega para ganar comida")
        if (nivel("comida", ahora) >= 96) return Trato(false, "enojado", "¡Ya no me cabe nada!")
        sumar("u:$id"); mover("comida", c.llena.toDouble(), ahora)
        if (personaje !in c.gusta) return Trato(true, "comiendo", "¡Qué rico!")
        mover("carino", 8.0, ahora); return Trato(true, "comiendo", "¡Mi favorito! ♥", true)
    }
    fun caricia(ahora: Long): Boolean { if (ahora - barras.getValue("carino").t < 5) return false; mover("carino", 3.0, ahora); sumar("caricias"); return true }
    fun banar(ahora: Long) { if (ahora - bano >= 600) { mover("carino", 12.0, ahora); bano = ahora } }
    fun luz(prendida: Boolean, ahora: Long, hoy: String) {
        despertar(ahora); if (luz.v == prendida) return
        mover("energia", 0.0, ahora); luz = Marca(prendida, ahora); if (!prendida) rasgo("dormilon", 2, hoy)
    }
    fun jugar(cual: String, puntos: Int, ahora: Long, hoy: String, azar: Random): Pair<Boolean, List<String>> {
        despertar(ahora); val antes = record[cual] ?: 0; record[cual] = maxOf(antes, puntos)
        sumar("juegos"); rasgo("jugueton", 2, hoy); mover("carino", 8.0, ahora); mover("energia", -8.0, ahora)
        return (puntos > antes) to darComida(minOf(3, puntos / (if (cual == "atrapar") 5 else 40)), azar)
    }
    fun adornar(lugar: String, id: String, ahora: Long) {
        if (lugar in LUGARES && (id.isEmpty() || (id in desbloqueados() && cat.adornos.first { it.id == id }.lugar == lugar))) casa[lugar] = Marca(id, ahora)
    }

    fun mezclar(b: Vida) {
        b.barras.forEach { (k, y) -> val x = barras.getValue(k); if (y.t > x.t || (y.t == x.t && y.v > x.v)) barras[k] = y }
        b.cuenta.forEach { (e, c) -> val m = cuenta.getOrPut(e) { mutableMapOf() }; c.forEach { (k, n) -> m[k] = maxOf(m[k] ?: 0, n) } }
        b.dias.forEach { (d, eq) -> eq.forEach { (e, c) -> val m = dias.getOrPut(d) { mutableMapOf() }.getOrPut(e) { mutableMapOf() }; c.forEach { (k, n) -> m[k] = maxOf(m[k] ?: 0, n) } } }
        dias.keys.sorted().dropLast(20).forEach { dias.remove(it) }
        b.casa.forEach { (l, y) -> val x = casa[l]; if (x == null || y.t > x.t || (y.t == x.t && y.v > x.v)) casa[l] = y }
        if (b.luz.t > luz.t || (b.luz.t == luz.t && b.luz.v && !luz.v)) luz = b.luz
        b.record.forEach { (k, n) -> record[k] = maxOf(record[k] ?: 0, n) }
    }

    fun compartible(): JSONObject = JSONObject()
        .put("barras", JSONObject().also { o -> barras.forEach { (k, b) -> o.put(k, JSONObject().put("v", b.v).put("t", b.t)) } })
        .put("cuenta", JSONObject().also { o -> cuenta.forEach { (e, c) -> o.put(e, JSONObject(c as Map<*, *>)) } })
        .put("dias", JSONObject().also { o -> dias.forEach { (d, eq) -> o.put(d, JSONObject().also { x -> eq.forEach { (e, c) -> x.put(e, JSONObject(c as Map<*, *>)) } }) } })
        .put("casa", JSONObject().also { o -> casa.forEach { (l, a) -> o.put(l, JSONObject().put("id", a.v).put("t", a.t)) } })
        .put("luz", JSONObject().put("v", luz.v).put("t", luz.t)).put("record", JSONObject(record as Map<*, *>))
    fun aJson(): JSONObject = compartible().put("yo", yo).put("pagados", JSONArray(pagados)).put("vistos", JSONArray(vistos)).put("bano", bano)

    companion object {
        val BAJA = mapOf("comida" to 1.5, "energia" to 1.2, "carino" to 1.0)      // puntos por hora
        const val DESCANSA = 25.0
        val RASGOS = listOf("dormilon", "chismoso", "jugueton", "grunon")
        val CUENTAS = listOf("pendientes", "focos", "habitos", "juegos", "caricias")
        val JUEGOS = listOf("atrapar", "columpio")
        val LUGARES = listOf("izq", "der", "arriba", "piso")

        /** Lo que llega de fuera se rearma campo por campo: nada desconocido, ni números raros, ni horas del futuro. */
        fun limpiar(d: JSONObject, ahora: Long, cat: Catalogo): Vida {
            val v = Vida("", cat)
            fun num(x: Any?, tope: Double = 1e9) = if (x is Number && !x.toDouble().isNaN()) x.toDouble().coerceIn(0.0, tope) else 0.0
            fun hora(x: Any?) = minOf(num(x, 1e12).toLong(), ahora)
            fun equipo(e: String) = e.length in 1..12 && e.all { it.isLetterOrDigit() }
            fun JSONObject.claves() = keys().asSequence().toList()
            d.optJSONObject("barras")?.let { bs -> v.barras.keys.toList().forEach { k -> bs.optJSONObject(k)?.let { v.barras[k] = Marca(num(it.opt("v"), 100.0), hora(it.opt("t"))) } } }
            val claves = CUENTAS + cat.comidas.flatMap { listOf("g:" + it.id, "u:" + it.id) }
            fun numeros(c: JSONObject, validas: List<String>) = c.claves().filter { it in validas }.associateWith { num(c.opt(it)).toInt() }.toMutableMap()
            d.optJSONObject("cuenta")?.let { o -> o.claves().take(16).filter(::equipo).forEach { e -> o.optJSONObject(e)?.let { v.cuenta[e] = numeros(it, claves) } } }
            d.optJSONObject("dias")?.let { o -> o.claves().sorted().takeLast(20).filter { it.length == 10 }.forEach { dia -> o.optJSONObject(dia)?.let { eq ->
                v.dias[dia] = eq.claves().take(16).filter(::equipo).mapNotNull { e -> eq.optJSONObject(e)?.let { e to numeros(it, RASGOS) } }.toMap().toMutableMap() } } }
            d.optJSONObject("casa")?.let { o -> LUGARES.forEach { l -> o.optJSONObject(l)?.let { a -> val id = a.optString("id", "?")
                if (id.isEmpty() || cat.adornos.any { it.id == id && it.lugar == l }) v.casa[l] = Marca(id, hora(a.opt("t"))) } } }
            d.optJSONObject("luz")?.let { v.luz = Marca(it.opt("v") != false, hora(it.opt("t"))) }
            d.optJSONObject("record")?.let { r -> JUEGOS.forEach { j -> if (r.has(j)) v.record[j] = num(r.opt(j), 100000.0).toInt() } }
            return v
        }
    }
}

/** La vida guardada (filesDir/vida.json) y lo que la pantalla necesita de ella. */
object Cuidados {
    lateinit var cat: Catalogo; private set
    private lateinit var archivo: File
    private lateinit var v: Vida
    /** Sube con cada cambio: quien la lea se redibuja. */
    var cambio by mutableStateOf(0); private set
    private val mano = Handler(Looper.getMainLooper())
    private fun ahora() = System.currentTimeMillis() / 1000

    fun iniciar(ctx: Context) {
        if (::archivo.isInitialized) return
        cat = Catalogo(ctx.assets.open("mascota-catalogo.json").bufferedReader().use { it.readText() })
        archivo = File(ctx.filesDir, "vida.json")
        fun JSONArray?.textos() = if (this == null) emptyList() else (0 until length()).map { getString(it) }
        v = try {
            val o = JSONObject(archivo.readText())
            Vida.limpiar(o, ahora(), cat).apply { yo = o.getString("yo"); pagados = o.optJSONArray("pagados").textos(); vistos = o.optJSONArray("vistos").textos(); bano = o.optLong("bano") }
        } catch (_: Exception) { Vida(java.util.UUID.randomUUID().toString().take(8), cat) }
    }

    val vida: Vida get() { cambio; return v }
    fun nivel(k: String): Float { Axo.reloj; return vida.nivel(k, ahora()).toFloat() / 100f }
    val dormida: Boolean get() { Axo.reloj; return ::v.isInitialized && vida.dormida(ahora()) }
    val personalidad: String get() = if (::v.isInitialized) vida.personalidad(AxoDatos.hoy()) else "tranquilo"
    /** Lo que más le falta, para la carita triste y su frase. */
    val falta: String? get() = if (!::v.isInitialized) null else listOf("comida", "energia", "carino").filter { nivel(it) < 0.25f }.minByOrNull { nivel(it) }

    @Synchronized fun <T> cambiar(avisar: Boolean = true, f: (Vida, Long) -> T): T {
        val r = f(v, ahora())
        val libres = v.desbloqueados(); val nuevos = libres - v.vistos.toSet(); v.vistos = libres
        val tmp = File(archivo.path + ".tmp"); tmp.writeText(v.aJson().toString(1)); tmp.renameTo(archivo)
        mano.post { cambio++ }
        if (nuevos.isNotEmpty()) mano.postDelayed({ Axo.decirGlobo("¡Adorno nuevo para su casa: ${cat.adornos.first { it.id == nuevos[0] }.nombre}!", 6000) }, 2500)
        if (avisar) Enlace.pronto()
        return r
    }
    fun compartible() = synchronized(this) { v.compartible().toString() }
    fun juntar(d: JSONObject) = cambiar(false) { v, t -> v.mezclar(Vida.limpiar(d, t, cat)) }

    fun premiar(tipo: String, clave: String, minutos: Int = 25): List<String> = cambiar { v, t -> v.ganar(tipo, clave, t, Random, minutos) }
        .also { if (it.isNotEmpty() && tipo != "dia") Axo.decirGlobo("Ganaste: ${it.joinToString(" y ")}", 4500) }
    fun diaNuevo() {
        val hoy = AxoDatos.hoy(); if ("dia$hoy" in v.pagados) return
        cambiar { v, t -> v.despertar(t); if (v.barras.getValue("comida").t != 0L && v.nivel("comida", t) < 20) v.rasgo("grunon", 2, hoy) }
        val p = premiar("dia", "dia$hoy"); if (p.isNotEmpty()) mano.postDelayed({ Axo.decirGlobo("Regalo de hoy: ${p.joinToString(" y ")}", 5000) }, 1500)
    }
    fun dar(id: String): Trato = cambiar { v, t -> v.alimentar(id, Ajustes.mascota, t) }.also { Axo.sentir(it.animo, 2400); Axo.decirGlobo(it.texto, 3000) }
    fun acariciar() { if (ahora() - v.barras.getValue("carino").t >= 5) cambiar { v, t -> v.caricia(t) } }
    fun rasgo(cual: String, n: Int = 1) = cambiar { v, _ -> v.rasgo(cual, n, AxoDatos.hoy()) }
    fun luz(prendida: Boolean) {
        val antes = v.dormida(ahora()); cambiar { v, t -> v.luz(prendida, t, AxoDatos.hoy()) }
        if (!prendida && !v.dormida(ahora())) Axo.decirGlobo("¡Pero si no tengo sueño!", 3000) else if (prendida && antes) Axo.sentir("sorpresa", 1500)
    }
}
