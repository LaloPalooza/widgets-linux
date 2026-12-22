package mx.lalo.capa

import org.junit.Assert.*
import org.junit.Test

class RejillaTest {
    private fun app(id: Long, x: Int = 0, y: Int = 0) = Cosa(id, "app", "p$id/c", x = x, y = y)

    @Test fun appSobreAppHaceCarpetaYNadaSePierde() {
        val e = Estado(listOf(listOf(app(1), app(2, 1))))
        val r = Rejilla.soltar(e, app(1), 0, 1, 0, "Social")!!
        assertEquals(1, r.paginas[0].size)
        assertEquals("Social", r.paginas[0][0].nombre); assertEquals(listOf("p2/c", "p1/c"), r.paginas[0][0].apps)
    }
    @Test fun enLaOrillaNoSeJunta() {
        val r = Rejilla.soltar(Estado(listOf(listOf(app(1), app(2, 1)))), app(1), 0, 1, 0, centro = false)!!
        assertEquals(2, r.paginas[0].size); assertFalse(r.paginas[0][0].choca(r.paginas[0][1]))
    }
    @Test fun widgetNoSeEncima() {
        val w = Cosa(9, "widget", "calendario", w = 5, h = 4)
        val e = Estado(listOf(listOf(w), listOf(app(1, 0, 0))))
        val r = Rejilla.soltar(e, w, 1, 0, 0)!!
        assertEquals(1, r.paginas[1].first { it.id == 9L }.y); assertTrue(r.paginas[0].isEmpty())
        val llena = Estado(listOf(listOf(w), (0..5).map { app(it + 1L, 0, it) }))
        assertNull(Rejilla.soltar(llena, w, 1, 0, 0))
    }
    @Test fun dockLlenoIntercambia() {
        val e = Estado(listOf(listOf(app(9, 2, 3))), (1L..5L).map { app(it) })
        val r = Rejilla.soltarEnDock(e, app(9, 2, 3), 1, true)!!
        assertEquals(listOf(1L, 9L, 3L, 4L, 5L), r.dock.map { it.id }); assertEquals(listOf(2L), r.paginas[0].map { it.id })
        assertEquals(2 to 3, r.paginas[0][0].let { it.x to it.y })
        assertNull(Rejilla.soltarEnDock(e, Cosa(20, "widget", "axo", w = 5, h = 2), 1, true))
    }
    @Test fun reordenarElDock() = assertEquals(listOf(2L, 3L, 1L), Rejilla.soltarEnDock(Estado(listOf(emptyList()), (1L..3L).map { app(it) }), app(1), 2, true)!!.dock.map { it.id })
    @Test fun sinLugarAbrePagina() {
        var e = Estado(); repeat(31) { e = Rejilla.agregar(e, app(it + 1L)).first }
        assertEquals(listOf(30, 1), e.paginas.map { it.size })
    }
    @Test fun tamanoRespetaVecinos() {
        val e = Estado(listOf(listOf(Cosa(1, "widget", w = 3, h = 2), app(2, 3, 0))))
        assertNull(Rejilla.tamano(e, 1, 4, 2)); assertEquals(3, Rejilla.tamano(e, 1, 3, 3)!!.paginas[0][0].h)
    }
    @Test fun secciones() {
        mapOf("com.instagram.android" to "Social", "com.openai.chatgpt" to "IA", "com.spotify.music" to "Música", "com.bbva.bbvacontigo" to "Finanzas",
            "com.google.android.gm" to "Correo", "com.google.android.apps.docs" to "Nube", "com.google.android.apps.photos" to "Foto", "com.google.android.youtube" to "Video",
            "com.google.android.googlequicksearchbox" to "Google", "com.valvesoftware.steamlink" to "Juegos", "com.tailscale.ipn" to "Seguridad", "com.ichi2.anki" to "Educación",
            "org.example.linterna" to "Herramientas", "com.google.android.apps.youtube.music" to "Música", "com.whatsapp" to "Social").forEach { (p, s) -> assertEquals(p, s, Secciones.de(p, "")) }
    }
}
