package mx.lalo.capa

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import kotlin.math.sin
import kotlin.random.Random

/** Las mismas pruebas que mascota/prueba.py en Linux: los dos equipos deben contar igual. */
class VidaTest {
    private val raiz = generateSequence(File("").absoluteFile) { it.parentFile }.first { File(it, "mascota/prueba-vida.json").exists() }
    private val cat = Catalogo(File(raiz, "mascota/compartido/mascota-catalogo.json").readText())
    private val p = JSONObject(File(raiz, "mascota/prueba-vida.json").readText())

    private fun aplicar(v: Vida, o: JSONArray) {
        val t = o.getLong(1)
        when (o.getString(0)) {
            "sumar" -> v.sumar(o.getString(2), o.getInt(3)); "dar" -> v.alimentar(o.getString(2), o.getString(3), t)
            "mover" -> v.mover(o.getString(2), o.getDouble(3), t); "caricia" -> v.caricia(t); "bano" -> v.banar(t)
            "luz" -> v.luz(o.getBoolean(2), t, o.getString(3)); "rasgo" -> v.rasgo(o.getString(2), o.getInt(3), o.getString(4))
            "record" -> v.record[o.getString(2)] = o.getInt(3); "adornar" -> v.adornar(o.getString(2), o.getString(3), t)
            else -> error(o)
        }
    }
    private fun revisar(n: String, v: Vida, c: JSONObject) {
        val e = c.getJSONObject("espera"); val t = c.getLong("ahora")
        for (k in v.barras.keys) assertEquals("$n $k", e.getDouble(k), v.nivel(k, t), 0.02)
        assertEquals(n, e.getBoolean("dormida"), v.dormida(t))
        assertEquals(n, e.getJSONObject("despensa").toMap(), v.despensa())
        assertEquals(n, e.getString("personalidad"), v.personalidad(c.getString("hoy")))
        assertEquals(n, e.getJSONArray("desbloqueados").toList(), v.desbloqueados())
        assertEquals(n, e.getJSONObject("casa").toMap(), v.casa.mapValues { it.value.v })
    }

    @Test fun mismosCasosQueLinux() = p.getJSONArray("casos").let { a -> for (i in 0 until a.length()) {
        val c = a.getJSONObject(i); val v = Vida("aa", cat); val ops = c.getJSONArray("ops")
        for (j in 0 until ops.length()) aplicar(v, ops.getJSONArray(j)); revisar(c.getString("nombre"), v, c) } }

    @Test fun juntarNoPierdeNiRepite() {
        val m = p.getJSONObject("mezcla"); fun l(k: String) = Vida.limpiar(m.getJSONObject(k), m.getLong("ahora"), cat)
        for ((x, y) in listOf("a" to "b", "b" to "a")) { val v = l(x); v.mezclar(l(y)); revisar("mezcla", v, m); v.mezclar(l(y)); revisar("repetida", v, m)
            revisar("ida y vuelta", Vida.limpiar(JSONObject(v.compartible().toString()), m.getLong("ahora"), cat), m) }
    }
    @Test fun lasCosasRarasSeIgnoran() { val b = p.getJSONObject("basura"); revisar("basura", Vida.limpiar(b.getJSONObject("d"), b.getLong("ahora"), cat), b) }
    @Test fun mismaFirmaQueLinux() { val f = p.getJSONObject("firma"); val a = f.getJSONArray("partes"); assertEquals(f.getString("h"), Enlace.firma(f.getString("codigo"), *Array(a.length()) { a.getString(it) })) }
    @Test fun cadaCosaPagaUnaVez() { val v = Vida("aa", cat); assertEquals(2, v.ganar("foco", "f1", 1000, Random, 25).size); assertTrue(v.ganar("foco", "f1", 1000, Random, 25).isEmpty()) }
    @Test fun cortaLaFrase() {
        val paso = Eco.RITMO / 20; fun t(amp: Double) = ShortArray(paso) { (sin(it * 0.1) * amp).toInt().toShort() }
        val c = Eco.Corte(); repeat(10) { assertFalse(c.mete(t(40.0))) }; repeat(20) { assertFalse(c.mete(t(6000.0))) }
        var n = 0; while (!c.mete(t(40.0))) n++
        assertTrue(c.hablo); assertEquals(15, n); assertEquals(20 + 3 + 16, c.voz.size)
        val s = Eco.Corte(); var k = 0; while (!s.mete(t(40.0))) k++; assertFalse(s.hablo); assertTrue(k in 115..125)
    }
}
