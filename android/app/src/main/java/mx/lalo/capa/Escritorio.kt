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

/** El escritorio de Lalo: páginas, carpetas por sección, widgets y dock. Se guarda en escritorio.json. */
object Escritorio {
    var estado by mutableStateOf(Estado())
        private set
    var listo by mutableStateOf(false)
        private set
    /** Aviso breve con «Deshacer». */
    var aviso by mutableStateOf("")
    private var anterior: Estado? = null
    val sePuedeDeshacer get() = anterior != null
    private var archivo: File? = null
    private val mano = Handler(Looper.getMainLooper())
    private val quitarAviso = Runnable { aviso = ""; anterior = null }

    /** Widgets propios: id → (nombre, ancho, alto). */
    val WIDGETS = listOf(
        Triple("sis:resumen", "Mi teléfono (RAM, espacio, temperatura, batería)", 5 to 2),
        Triple("sis:cpu", "CPU", 3 to 2), Triple("sis:ram", "Memoria RAM", 2 to 2), Triple("sis:gpu", "GPU", 3 to 2),
        Triple("sis:bateria", "Batería", 2 to 2), Triple("sis:almacen", "Almacenamiento", 2 to 2), Triple("sis:red", "Red", 3 to 2),
        Triple("sis:salida", "Salida de audio", 5 to 1), Triple("sis:procesos", "Procesos y apps", 5 to 3),
        Triple("calendario", "Calendario", 5 to 4), Triple("musica", "Música", 5 to 2), Triple("axo", "Lo de hoy (mascota)", 5 to 2),
        Triple("noticias", "Noticias", 5 to 3), Triple("fotos", "Fotos", 3 to 3),
    )
    fun nombreWidget(id: String) = WIDGETS.find { it.first == id }?.second ?: "Widget"

    fun iniciar(ctx: Context) {
        if (archivo != null) return
        val f = File(ctx.filesDir, "escritorio.json"); archivo = f
        if (f.exists()) try { estado = leer(JSONObject(f.readText())); listo = true } catch (_: Exception) {
            f.copyTo(File(ctx.filesDir, "escritorio-dañado.json"), true)
        }
    }

    private fun leer(o: JSONObject): Estado {
        fun lista(a: JSONArray) = (0 until a.length()).map { a.getJSONObject(it) }.map { c ->
            val apps = c.optJSONArray("apps")
            Cosa(c.getLong("id"), c.getString("tipo"), c.optString("clave"), c.optString("nombre"),
                if (apps == null) emptyList() else (0 until apps.length()).map { apps.getString(it) },
                c.optInt("x"), c.optInt("y"), c.optInt("w", 1), c.optInt("h", 1))
        }
        val p = o.getJSONArray("paginas")
        return Estado((0 until p.length()).map { lista(p.getJSONArray(it)) }.ifEmpty { listOf(emptyList()) }, lista(o.getJSONArray("dock")))
    }

    private fun guardar() {
        val f = archivo ?: return
        fun lista(l: List<Cosa>) = JSONArray(l.map { c -> JSONObject().put("id", c.id).put("tipo", c.tipo).put("clave", c.clave).put("nombre", c.nombre)
            .put("apps", JSONArray(c.apps)).put("x", c.x).put("y", c.y).put("w", c.w).put("h", c.h) })
        val o = JSONObject().put("paginas", JSONArray(estado.paginas.map { lista(it) })).put("dock", lista(estado.dock))
        val t = File(f.path + ".tmp"); t.writeText(o.toString()); t.renameTo(f)
    }

    fun poner(e: Estado, mensaje: String = "", deshacer: Boolean = false) {
        if (deshacer) anterior = estado
        estado = e; guardar()
        if (mensaje.isNotEmpty()) avisar(mensaje, deshacer)
    }
    fun avisar(m: String, conDeshacer: Boolean = false) {
        if (!conDeshacer) anterior = null
        aviso = m; mano.removeCallbacks(quitarAviso); mano.postDelayed(quitarAviso, 5000)
    }
    fun deshacer() { anterior?.let { poner(it) }; anterior = null; aviso = "" }

    // ---------- primera vez y secciones ----------
    /** Primera vez: widget del teléfono, una carpeta por sección, calendario y música, y las apps sueltas. */
    fun primeraVez() {
        if (listo || Apps.lista.isEmpty()) return
        listo = true
        poner(armar())
    }

    fun armar(): Estado {
        var id = 1L
        val usadas = mutableSetOf<String>()
        fun buscar(vararg k: String) = k.firstNotNullOfOrNull { c -> Apps.lista.find { it.clave !in usadas && it.paquete.contains(c) } }
        // si ya había ancladas en la versión anterior, esas van al dock
        val previas = Apps.ancladas.mapNotNull { c -> Apps.lista.find { it.clave == c } }.take(Rejilla.DOCK)
        val dock = previas.ifEmpty {
            listOf(arrayOf("dialer", "contacts", "phone"), arrayOf("waze", "maps"), arrayOf("emmx", "chrome", "firefox", "browser"),
                arrayOf("apps.messaging", "messag", "mms"), arrayOf("camera")).mapNotNull { k -> buscar(*k)?.also { usadas += it.clave } }
        }
        usadas += dock.map { it.clave }
        val grupos = Apps.lista.filter { it.clave !in usadas }.groupBy { Secciones.de(it.paquete, it.nombre, it.categoria) }
        var e = Estado(listOf(
            listOf(Cosa(id++, "widget", "sis:resumen", w = 5, h = 2)),
            listOf(Cosa(id++, "widget", "calendario", w = 5, h = 4), Cosa(id++, "widget", "musica", y = 4, w = 5, h = 2)),
        ), dock.map { Cosa(id++, "app", it.clave) })
        val sueltas = mutableListOf<Apps.App>()
        Secciones.ORDEN.forEach { s ->
            val g = grupos[s] ?: return@forEach
            if (g.size == 1) sueltas += g[0]
            else e = Rejilla.agregar(e, Cosa(id++, "carpeta", nombre = s, apps = g.map { it.clave })).first
        }
        sueltas.forEach { e = Rejilla.agregar(e, Cosa(id++, "app", it.clave)).first }
        return e
    }

    /** Mete a su sección las apps que no están en el escritorio. No mueve ni quita lo que ya acomodaste. */
    fun completarSecciones() {
        val puestas = estado.todas.flatMap { it.apps + it.clave }.toSet()
        val faltan = Apps.lista.filter { it.clave !in puestas }
        if (faltan.isEmpty()) { avisar("Todas tus apps ya están en el escritorio"); return }
        var e = estado
        faltan.groupBy { Secciones.de(it.paquete, it.nombre, it.categoria) }.forEach { (s, g) ->
            val c = e.todas.find { it.esCarpeta && Apps.plano(it.nombre) == Apps.plano(s) }
            e = if (c != null) e.cambiar(c.id) { it.copy(apps = it.apps + g.map { a -> a.clave }) }
            else Rejilla.agregar(e, Cosa(e.idNuevo, "carpeta", nombre = s, apps = g.map { it.clave })).first
        }
        poner(e, "Acomodé ${faltan.size} apps en sus secciones", true)
    }

    // ---------- operaciones ----------
    fun agregarApp(a: Apps.App, desde: Int) { val (e, _) = Rejilla.agregar(estado, Cosa(estado.idNuevo, "app", a.clave), desde); poner(e, "${a.nombre} ya está en inicio", true) }
    fun agregarWidget(id: String, desde: Int): Int {
        val (_, _, t) = WIDGETS.first { it.first == id }
        val (e, p) = Rejilla.agregar(estado, Cosa(estado.idNuevo, "widget", id, w = t.first, h = t.second), desde)
        poner(e, "Anclado a inicio", true); return p
    }
    fun agregarAndroid(widgetId: Int, w: Int, h: Int, nombre: String, desde: Int): Int {
        val (e, p) = Rejilla.agregar(estado, Cosa(estado.idNuevo, "android", "$widgetId", nombre, w = w, h = h), desde)
        poner(e, "Widget agregado"); return p
    }
    fun widgetPuesto(id: String) = estado.paginas.any { p -> p.any { it.tipo == "widget" && it.clave == id } }
    fun quitarWidget(id: String) { estado.paginas.flatten().find { it.tipo == "widget" && it.clave == id }?.let { quitar(it) } }
    fun quitar(c: Cosa) = poner(estado.sin(c.id), "Quitado de inicio (la app sigue instalada)".takeIf { !c.esWidget } ?: "Widget quitado", true)
    fun renombrar(id: Long, n: String) = poner(estado.cambiar(id) { it.copy(nombre = n) })
    /** Orden nuevo de lo que se ve; lo que no se ve (apps que se están actualizando) queda al final. */
    fun ordenarCarpeta(id: Long, orden: List<String>) = poner(estado.cambiar(id) { it.copy(apps = orden + (it.apps - orden.toSet())) })
    fun alternarEnCarpeta(id: Long, clave: String) = poner(estado.cambiar(id) { it.copy(apps = if (clave in it.apps) it.apps - clave else it.apps + clave) })
    fun sacarDeCarpeta(id: Long, clave: String) {
        val pag = estado.paginaDe(id).coerceAtLeast(0)
        val e = estado.cambiar(id) { it.copy(apps = it.apps - clave) }
        poner(Rejilla.agregar(limpiar(e), Cosa(e.idNuevo, "app", clave), pag).first, "Fuera de la carpeta", true)
    }
    /** Las carpetas vacías desaparecen. */
    fun limpiar(e: Estado): Estado { val v = e.todas.filter { it.esCarpeta && it.apps.isEmpty() }.map { it.id }; return v.fold(e) { a, i -> a.sin(i) } }
    fun paginaNueva() = poner(estado.copy(paginas = estado.paginas + listOf(emptyList())))
    fun quitarPagina(i: Int) { if (estado.paginas.size > 1 && estado.paginas.getOrNull(i)?.isEmpty() == true) poner(estado.copy(paginas = estado.paginas.filterIndexed { k, _ -> k != i })) }

    /** Pone en el primer hueco las apps recién instaladas. La primera vez solo toma nota de las que ya había; las que se actualizan no cuentan. */
    fun recienInstaladas(ctx: Context) {
        val claves = Apps.lista.map { it.clave }
        if (claves.isEmpty()) return
        val hay = claves.map { it.substringBefore('/') }.toSet()
        val antes = Ajustes.conocidas.split("|").filter { it.isNotEmpty() }.toSet()
        // Una que no sale en la lista puede estar actualizándose: se olvida solo si de verdad se desinstaló
        val siguen = antes.filter { it in hay || try { ctx.packageManager.getPackageInfo(it, 0); true } catch (_: Exception) { false } }
        val ahora = (siguen + hay).distinct().joinToString("|")
        if (ahora != Ajustes.conocidas) Ajustes.conocidas = ahora
        if (antes.isEmpty() || !listo || !Ajustes.nuevasEnInicio) return
        val nuevas = Rejilla.nuevas(claves, antes, estado)
        if (nuevas.isEmpty()) return
        var e = estado
        nuevas.forEach { e = Rejilla.agregar(e, Cosa(e.idNuevo, "app", it)).first }
        poner(e, if (nuevas.size == 1) "${Apps.de(nuevas[0])?.nombre ?: "La app nueva"} ya está en inicio" else "${nuevas.size} apps nuevas en inicio", true)
    }

    /** Quita del escritorio lo de apps desinstaladas (no lo de apps que se están actualizando). */
    fun podar(ctx: Context) {
        if (Apps.lista.isEmpty()) return
        val hay = Apps.lista.map { it.clave }.toSet()
        fun falta(k: String): Boolean = k.isNotEmpty() && k !in hay && try { ctx.packageManager.getPackageInfo(k.substringBefore('/'), 0); false } catch (_: Exception) { true }
        var e = estado
        estado.todas.forEach { c -> when {
            c.esApp && falta(c.clave) -> e = e.sin(c.id)
            c.esCarpeta && c.apps.any(::falta) -> e = e.cambiar(c.id) { it.copy(apps = it.apps.filterNot(::falta)) }
        } }
        if (e != estado) poner(limpiar(e))
    }

    fun nombreCarpeta(a: String, b: String): String {
        val s = listOf(a, b).mapNotNull { k -> Apps.de(k)?.let { Secciones.de(it.paquete, it.nombre, it.categoria) } }.distinct()
        return if (s.size == 1) s[0] else "Carpeta"
    }
}
