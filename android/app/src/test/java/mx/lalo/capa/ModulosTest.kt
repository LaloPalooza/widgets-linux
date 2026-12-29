package mx.lalo.capa

import org.json.JSONObject
import org.junit.Assert.*
import org.junit.Test
import java.io.File
import kotlin.math.PI
import kotlin.math.sin
import kotlin.math.cos

class ModulosTest {
    @Test fun leeRssConFotosFechasYAcentos() {
        val x = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><title>Canal</title><link>https://a.mx</link>
<item><title><![CDATA[Belleza &amp; <b>estilo</b>]]></title><link>https://a.mx/1</link><pubDate>Mon, 28 Dec 2026 10:00:00 GMT</pubDate><media:content url="https://a.mx/1.jpg" medium="image"><media:title>otra cosa</media:title></media:content></item>
<item><title>Ma&#241;ana</title><link>https://a.mx/2</link><pubDate>Tue, 29 Dec 2026 04:00:00 -0600</pubDate><content:encoded><![CDATA[<p><img class="x" src="http://a.mx/2.jpg"/></p>]]></content:encoded></item>
<item><title>Sin enlace</title></item></channel></rss>"""
        val l = Noticias.juntar(Noticias.parsear(x.toByteArray(), "F", "belleza"))
        assertEquals(listOf("Mañana", "Belleza & estilo"), l.map { it.titulo })
        assertEquals(listOf("https://a.mx/2.jpg", "https://a.mx/1.jpg"), l.map { it.imagen })
        assertEquals(1798452000000L, l[1].fecha); assertEquals(1798538400000L, l[0].fecha)
    }
    @Test fun leeAtom() {
        val x = """<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Hola</title><link href="https://b.mx/1"/><updated>2026-12-28T10:00:00Z</updated><summary>s</summary></entry></feed>"""
        assertEquals(Noticias.Nota("Hola", "https://b.mx/1", 1798452000000L, "F", "c", ""), Noticias.parsear(x.toByteArray(), "F", "c").single())
    }
    @Test fun cancionesDeSpotifyEnSusTresFormas() {
        val t = """{"uri":"spotify:track:1","name":"Rola","artists":[{"name":"A"},{"name":"B"}],"duration_ms":1000,"album":{"images":[{"url":"g","width":640},{"url":"m","width":300},{"url":"c","width":64}]}}"""
        val e = Spotify.Cancion("spotify:track:1", "Rola", "A, B", "m", 1000)
        assertEquals(e, Spotify.cancion(JSONObject(t))); assertEquals(e, Spotify.cancion(JSONObject("""{"track":$t}"""))); assertEquals(e, Spotify.cancion(JSONObject("""{"item":$t}""")))
        assertNull(Spotify.cancion(JSONObject("""{"track":null}""")))
    }
    @Test fun laOlaPoneElTonoEnSuBanda() {
        fun pico(hz: Double): Int { val n = 1024; val r = 44100; val s = DoubleArray(n) { 100 * sin(2 * PI * hz * it / r) }; val f = ByteArray(n)
            for (k in 1 until n / 2) { var a = 0.0; var b = 0.0; for (i in 0 until n) { a += s[i] * cos(2 * PI * k * i / n); b -= s[i] * sin(2 * PI * k * i / n) }; f[2 * k] = (a / n * 2).toInt().toByte(); f[2 * k + 1] = (b / n * 2).toInt().toByte() }
            val o = Ola.repartir(f, r); assertTrue(o.all { it in 0f..1f }); return o.indices.maxBy { o[it] } }
        assertTrue(pico(150.0) < pico(1000.0)); assertTrue(pico(1000.0) < pico(6000.0))
        assertTrue(Ola.repartir(ByteArray(1024), 44100).all { it == 0f })
    }
    @Test fun losShadersDeLinuxSePasanEnteros() { Vivos.NOMBRES.forEach { (n, _) ->
        val s = Vivos.aEs(File("../../fondos-app/shaders/$n.frag").readText())
        assertTrue(s.startsWith("#version 300 es")); assertTrue("void main()" in s); assertFalse("layout" in s); assertFalse("qt_Matrix" in s) } }

    @Test fun seguridad() {
        val g = Seguridad.grupos(java.io.File("../../seguridad/catalogo.json").readText())
        assertTrue(g.any { "nmap" in it.pkg } && g.any { "sqlmap" in it.pip } && g.sumOf { it.pkg.size } > 30)
        assertTrue(Seguridad.comando(g).matches(Regex("pkg upgrade -y && pkg install -y [a-z0-9.+ -]+ && pip install sqlmap")))
        assertFalse("pip" in Seguridad.comando(g.filter { it.pip.isEmpty() }))
    }
}
