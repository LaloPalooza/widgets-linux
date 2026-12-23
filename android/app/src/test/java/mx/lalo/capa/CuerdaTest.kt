package mx.lalo.capa

import org.junit.Assert.*
import org.junit.Test
import kotlin.math.abs
import kotlin.math.hypot

class CuerdaTest {
    private fun Cuerda.correr(s: Float, inc: Float = 0f, mx: Float = Float.NaN, my: Float = Float.NaN, cada: (Cuerda) -> Unit = {}) =
        repeat((s * 60).toInt()) { avanzar(1f / 60, inc, mx, my); cada(this) }

    @Test fun caeRebotaYSeQuedaQuieta() {
        val c = Cuerda(40f); c.soltarDesde(0f, 2f); var bajo = 0f; var volvio = Float.MAX_VALUE
        c.correr(12f) { if (it.y > bajo) { bajo = it.y; volvio = it.y } else volvio = minOf(volvio, it.y) }
        assertTrue("se estira al caer: $bajo", bajo in 46f..75f)
        assertTrue("rebota hacia arriba: $volvio", volvio < 40f)
        assertEquals(43f, c.y, 1.5f); assertEquals(0f, c.x, 0.5f); assertTrue(c.quieta)
    }
    @Test fun cuelgaHaciaDondeInclinas() {
        val c = Cuerda(40f); c.correr(14f, 0.5f)
        assertEquals(0.5f, kotlin.math.atan2(c.x, c.y), 0.03f); assertTrue(c.giro in 0.35f..0.55f)
    }
    @Test fun elDedoLaEstiraYAlSoltarSale() {
        val c = Cuerda(40f); c.correr(1f, mx = 90f, my = 90f)
        assertTrue("se estira más que el hilo", hypot(c.x, c.y) > 80f)
        var izq = 0f; var max = 0f
        c.correr(1.5f) { izq = minOf(izq, it.x); max = maxOf(max, hypot(it.x, it.y)) }
        assertTrue("pasa al otro lado: $izq", izq < -15f); assertTrue("no se dispara: $max", max < 190f)
    }
    @Test fun elCuerpoTieneSuPropiaInercia() {
        val c = Cuerda(40f); c.correr(2f); c.vx = 300f; var dif = 0f; var otro = 0f
        c.correr(2f) { dif = maxOf(dif, abs(it.giro - kotlin.math.atan2(it.x, it.y))); otro = minOf(otro, it.mece) }
        assertTrue("no va pegado al hilo: $dif", dif > 0.12f); assertTrue("las partes se pasan al otro lado: $otro", otro < -0.1f)
    }
    @Test fun nuncaExplota() {
        val r = java.util.Random(3); val c = Cuerda(30f)
        repeat(4000) { c.avanzar(r.nextFloat() * 0.08f, r.nextFloat() * 2 - 1, if (r.nextBoolean()) r.nextFloat() * 800 - 400 else Float.NaN, r.nextFloat() * 800 - 200)
            assertTrue(c.x.isFinite() && c.y.isFinite() && c.giro.isFinite() && abs(c.mece) <= 1.6f && c.hiloX.all { it.isFinite() }) }
    }
}
