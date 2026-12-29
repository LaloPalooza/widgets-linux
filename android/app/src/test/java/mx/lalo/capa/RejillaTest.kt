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
    @Test fun soloLasRecienInstaladasVanAlInicio() {
        val e = Estado(listOf(listOf(Cosa(1, "carpeta", apps = listOf("enCarpeta/a")))), listOf(Cosa(2, "app", "enDock/a")))
        val claves = listOf("vieja/a", "nueva/a", "nueva/b", "enCarpeta/z", "enDock/a")
        assertEquals(listOf("nueva/a"), Rejilla.nuevas(claves, setOf("vieja"), e))
        assertTrue(Rejilla.nuevas(claves, setOf("vieja", "nueva"), e).isEmpty())
    }
    @Test fun enLaOrillaNoSeJunta() {
        val r = Rejilla.soltar(Estado(listOf(listOf(app(1), app(2, 1)))), app(1), 0, 1, 0, centro = false)!!
        assertEquals(2, r.paginas[0].size); assertFalse(r.paginas[0][0].choca(r.paginas[0][1]))
    }
    @Test fun widgetNoSeEncima() {
        val w = Cosa(9, "widget", "calendario", w = 5, h = 4)
        val e = Estado(listOf(listOf(w), listOf(app(1, 0, 0))))
        val r = Rejilla.soltar(e, w, 1, 0, 0)!!
        // queda donde lo sueltas y la app se recorre
        assertEquals(0, r.paginas[1].first { it.id == 9L }.y); assertTrue(r.paginas[0].isEmpty())
        assertEquals(2, r.paginas[1].size); assertFalse(r.paginas[1][0].choca(r.paginas[1][1]))
        val llena = Estado(listOf(listOf(w), (0..10).map { app(it + 20L, it % 5, it / 5) }))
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
    @Test fun lasVecinasSeRecorren() {
        val e = Estado(listOf(listOf(app(1), app(2, 1), app(3, 4, 5))))
        val r = Rejilla.soltar(e, app(3, 4, 5), 0, 1, 0, centro = false)!!.paginas[0]
        assertEquals(1 to 0, r.first { it.id == 3L }.let { it.x to it.y }); assertEquals(3, r.map { it.x to it.y }.toSet().size)
    }
    @Test fun estirarEmpujaYRespetaLimites() {
        val carp = Cosa(1, "carpeta", nombre = "Social", apps = listOf("a/b", "c/d"))
        val e = Estado(listOf(listOf(carp, app(2, 1, 0), app(3, 0, 1))))
        val r = Rejilla.estirar(e, 1, 1, 1, 1, 1)!!.paginas[0]
        assertEquals(2 to 2, r.first { it.id == 1L }.let { it.w to it.h })
        for (a in r) for (b in r) if (a.id != b.id) assertFalse(a.choca(b))
        assertEquals(3, r.size)
        // desde la esquina izquierda crece hacia la izquierda y la derecha no se mueve
        val d = Rejilla.estirar(Estado(listOf(listOf(carp.copy(x = 4, y = 5)))), 1, -1, -1, 2, 4)!!.paginas[0][0]
        assertEquals(listOf(2, 4, 3, 2), listOf(d.x, d.y, d.w, d.h))
        // una app crece pareja y hasta 2x2
        val a = Rejilla.estirar(Estado(listOf(listOf(app(1)))), 1, 1, 1, 4, 0)!!.paginas[0][0]; assertEquals(2 to 2, a.w to a.h)
        // página llena: no se puede
        val llena = Estado(listOf((0 until 30).map { app(it + 1L, it % 5, it / 5) })); assertNull(Rejilla.estirar(llena, 1, 1, 1, 1, 1))
    }
    @Test fun alDockEntraDeUnaCelda() = assertEquals(1, Rejilla.soltarEnDock(Estado(listOf(listOf(app(1).copy(w = 2, h = 2)))), app(1).copy(w = 2, h = 2), 0, false)!!.dock[0].w)
    @Test fun inclinacion() {
        assertEquals(0f, Inclinacion.angulo(0f, 9.8f), 0.001f)
        assertTrue(Inclinacion.angulo(-4f, 8f) > 0.4f)      // celular girado a la derecha: la mascota se va a la derecha
        assertEquals(0f, Inclinacion.angulo(0.05f, 0.1f), 0.03f)   // acostado en la mesa: quieta
        assertFalse(Inclinacion.sacudida(0f, 9.8f, 0f)); assertTrue(Inclinacion.sacudida(20f, 15f, 5f))
    }
    @Test fun secciones() {
        mapOf("com.instagram.android" to "Social", "com.openai.chatgpt" to "IA", "com.spotify.music" to "Música", "com.bbva.bbvacontigo" to "Finanzas",
            "com.google.android.gm" to "Correo", "com.google.android.apps.docs" to "Nube", "com.google.android.apps.photos" to "Foto", "com.google.android.youtube" to "Video",
            "com.google.android.googlequicksearchbox" to "Google", "com.valvesoftware.steamlink" to "Juegos", "com.tailscale.ipn" to "Seguridad", "com.ichi2.anki" to "Educación",
            "org.example.linterna" to "Herramientas", "com.google.android.apps.youtube.music" to "Música", "com.whatsapp" to "Social").forEach { (p, s) -> assertEquals(p, s, Secciones.de(p, "")) }
    }

    @Test fun moverDentroDeLaCarpeta() {
        val l = listOf("a", "b", "c", "d")
        assertEquals(listOf("b", "c", "a", "d"), Rejilla.mover(l, "a", 2)); assertEquals(listOf("d", "a", "b", "c"), Rejilla.mover(l, "d", 0))
        assertEquals(listOf("a", "c", "d", "b"), Rejilla.mover(l, "b", 99)); assertEquals(l, Rejilla.mover(l, "x", 1))
    }
}
