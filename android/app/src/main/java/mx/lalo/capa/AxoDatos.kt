package mx.lalo.capa

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.time.LocalDate

data class Pendiente(val id: String, val texto: String, val creado: Long, val hecho: Boolean = false, val cuandoHecho: Long? = null)
data class Recordatorio(val id: String, val texto: String, val cuando: Long, val repetir: String? = null)
data class Habito(val id: String, val nombre: String, val meta: Int, val hora: String, val dias: Map<String, Int> = emptyMap(),
                  val racha: Int = 0, val avisado: String = "")
data class Foco(val minutos: Int, val etiqueta: String, val inicio: Long, val fin: Long, val pausado: Long? = null)
data class Datos(
    val pendientes: List<Pendiente> = emptyList(), val recordatorios: List<Recordatorio> = emptyList(),
    val habitos: List<Habito> = emptyList(), val foco: Foco? = null, val contador: Int = 0,
    val focos: Map<String, Int> = emptyMap(),
)

/** Lo de mascota/mascota.py: datos (mismo JSON que en Linux), frases, foco, hábitos. Los avisos los programa Alarmas. */
object AxoDatos {
    var datos by mutableStateOf(Datos())
        private set
    private lateinit var archivo: File
    private lateinit var app: Context

    fun iniciar(ctx: Context) {
        if (::archivo.isInitialized) return
        app = ctx.applicationContext
        archivo = File(app.filesDir, "datos.json")
        datos = leer()
        Cuidados.iniciar(app); Enlace.iniciar(app)
    }

    fun ahora() = System.currentTimeMillis() / 1000
    fun hoy(): String = LocalDate.now().toString()

    // ---------- JSON ----------
    private fun leer(): Datos = try {
        val o = JSONObject(archivo.readText())
        fun mapa(j: JSONObject?) = j?.keys()?.asSequence()?.associateWith { j.getInt(it) } ?: emptyMap()
        Datos(
            pendientes = o.optJSONArray("pendientes").lista { Pendiente(it.getString("id"), it.getString("texto"), it.optLong("creado"),
                it.optBoolean("hecho"), if (it.isNull("cuando_hecho")) null else it.optLong("cuando_hecho")) },
            recordatorios = o.optJSONArray("recordatorios").lista { Recordatorio(it.getString("id"), it.getString("texto"), it.getLong("cuando"),
                if (it.isNull("repetir")) null else it.optString("repetir")) },
            habitos = o.optJSONArray("habitos").lista { Habito(it.getString("id"), it.getString("nombre"), it.optInt("meta", 1),
                it.optString("hora"), mapa(it.optJSONObject("dias")), it.optInt("racha"), it.optString("avisado")) },
            foco = o.optJSONObject("foco")?.let { Foco(it.getInt("minutos"), it.optString("etiqueta"), it.getLong("inicio"), it.getLong("fin"),
                if (it.isNull("pausado")) null else it.optLong("pausado")) },
            contador = o.optInt("contador"), focos = mapa(o.optJSONObject("focos")),
        )
    } catch (_: Exception) { Datos() }

    private fun <T> JSONArray?.lista(f: (JSONObject) -> T): List<T> =
        if (this == null) emptyList() else (0 until length()).mapNotNull { try { f(getJSONObject(it)) } catch (_: Exception) { null } }

    private fun guardar(d: Datos) {
        val o = JSONObject()
        o.put("pendientes", JSONArray(d.pendientes.map { JSONObject().put("id", it.id).put("texto", it.texto).put("creado", it.creado)
            .put("hecho", it.hecho).put("cuando_hecho", it.cuandoHecho ?: JSONObject.NULL) }))
        o.put("recordatorios", JSONArray(d.recordatorios.map { JSONObject().put("id", it.id).put("texto", it.texto).put("cuando", it.cuando)
            .put("repetir", it.repetir ?: JSONObject.NULL) }))
        o.put("habitos", JSONArray(d.habitos.map { JSONObject().put("id", it.id).put("nombre", it.nombre).put("meta", it.meta)
            .put("hora", it.hora).put("dias", JSONObject(it.dias)).put("racha", it.racha).put("avisado", it.avisado) }))
        o.put("foco", d.foco?.let { JSONObject().put("minutos", it.minutos).put("etiqueta", it.etiqueta).put("inicio", it.inicio)
            .put("fin", it.fin).put("pausado", it.pausado ?: JSONObject.NULL) } ?: JSONObject.NULL)
        o.put("contador", d.contador).put("focos", JSONObject(d.focos))
        val tmp = File(archivo.path + ".tmp")
        tmp.writeText(o.toString(1)); tmp.renameTo(archivo)       // de un jalón
    }

    @Synchronized
    fun cambiar(f: (Datos) -> Datos) {
        val nuevo = f(leer())   // siempre desde el archivo: las alarmas también lo cambian
        guardar(nuevo); datos = nuevo
        Alarmas.programar(app, nuevo)
    }
    fun recargar() { datos = leer() }

    private fun Datos.nuevoId(prefijo: String): Pair<Datos, String> = copy(contador = contador + 1) to "$prefijo${contador + 1}"

    // ---------- respuesta a una frase ----------
    data class Respuesta(val tipo: String, val texto: String, val animo: String = "feliz")

    fun decir(frase: String): Respuesta {
        val e = Entender.entender(frase)
        var r = Respuesta(e.tipo, "")
        cambiar { d0 ->
            var d = d0
            when (e.tipo) {
                "recordatorio" -> {
                    val (d1, id) = d.nuevoId("r"); d = d1.copy(recordatorios = d1.recordatorios + Recordatorio(id, e.texto, e.cuando, e.repetir))
                    r = Respuesta(e.tipo, "Te lo recuerdo ${Entender.fechaBonita(e.cuando)}${if (e.repetir != null) " (todos los días)" else ""}: ${e.texto}")
                }
                "pendiente" -> {
                    val (d1, id) = d.nuevoId("p"); d = d1.copy(pendientes = d1.pendientes + Pendiente(id, e.texto, ahora()))
                    r = Respuesta(e.tipo, "Anotado: ${e.texto}")
                }
                "habito" -> {
                    val (d1, id) = d.nuevoId("h"); d = d1.copy(habitos = d1.habitos + Habito(id, e.nombre, e.meta, e.hora))
                    r = Respuesta(e.tipo, "Nuevo hábito: ${e.nombre}, ${e.meta} al día" + (if (e.hora.isNotEmpty()) ", te aviso a las ${e.hora}" else ""))
                }
                "foco" -> {
                    d = d.copy(foco = focoNuevo(e.minutos, e.etiqueta))
                    r = Respuesta(e.tipo, "Foco de ${e.minutos} min" + (if (e.etiqueta.isNotEmpty()) ": ${e.etiqueta}" else "") + ". ¡Tú puedes!", "concentrado")
                }
                "orden" -> r = Respuesta(e.tipo, "Abre la pestaña Orden y dale «Ordenar»: así ves antes qué se mueve.")
                "duda" -> r = Respuesta(e.tipo, e.respuesta, "pensando")
                "saludo" -> r = Respuesta(e.tipo, "¡Hola! ¿Qué hacemos hoy?")
                "gracias" -> r = Respuesta(e.tipo, "¡De nada!", "enamorado")
                "charla" -> {
                    // En Android no hay Luna (asistente de la ZBook): se anota como pendiente, igual que en Linux sin Luna.
                    val (d1, id) = d.nuevoId("p"); d = d1.copy(pendientes = d1.pendientes + Pendiente(id, Entender.limpiar(e.texto, e.texto), ahora()))
                    r = Respuesta(e.tipo, "No le entendí bien, lo anoté como pendiente. Para recordatorios: «recuérdame … a las 9».", "pensando")
                }
            }
            d
        }
        return r
    }

    // ---------- foco ----------
    private fun focoNuevo(min: Int, etiqueta: String) = ahora().let { Foco(min, etiqueta, it, it + min * 60L) }
    fun foco(min: Int, etiqueta: String = "") = cambiar { it.copy(foco = focoNuevo(min, etiqueta)) }
    fun focoPausa() = cambiar { d -> d.foco?.takeIf { it.pausado == null }?.let { d.copy(foco = it.copy(pausado = ahora())) } ?: d }
    fun focoSeguir() = cambiar { d -> d.foco?.pausado?.let { p -> d.copy(foco = d.foco.copy(fin = d.foco.fin + ahora() - p, pausado = null)) } ?: d }
    fun focoCortar() = cambiar { it.copy(foco = null) }
    /** Devuelve el foco que terminó (para avisar), o null. */
    fun focoFin(): Foco? {
        var fin: Foco? = null
        cambiar { d ->
            val f = d.foco ?: return@cambiar d
            if (f.pausado != null || f.fin > ahora()) return@cambiar d
            fin = f
            val focos = if (f.etiqueta == "descanso") d.focos else d.focos + (hoy() to (d.focos[hoy()] ?: 0) + f.minutos)
            d.copy(foco = null, focos = focos)
        }
        fin?.let { if (it.etiqueta != "descanso") Cuidados.premiar("foco", "f${it.inicio}", it.minutos) }
        return fin
    }

    // ---------- pendientes y recordatorios ----------
    fun hecho(id: String) { datos.pendientes.find { it.id == id && !it.hecho }?.let { Cuidados.premiar("pendiente", "$id-${it.creado}") }; marcar(id) }
    private fun marcar(id: String) = cambiar { d ->
        val ps = d.pendientes.map { if (it.id == id) it.copy(hecho = !it.hecho, cuandoHecho = if (!it.hecho) ahora() else null) else it }
            .filter { !it.hecho || ahora() - (it.cuandoHecho ?: ahora()) < 86400 }
        d.copy(pendientes = ps)
    }
    fun borrar(id: String) = cambiar { d ->
        d.copy(pendientes = d.pendientes.filter { it.id != id }, recordatorios = d.recordatorios.filter { it.id != id },
            habitos = d.habitos.filter { it.id != id })
    }
    fun pendienteNuevo(texto: String) = cambiar { d ->
        val (d1, id) = d.nuevoId("p"); d1.copy(pendientes = d1.pendientes + Pendiente(id, Entender.limpiar(Entender.plano(texto), texto), ahora()))
    }
    /** Recordatorio vencido: si es diario se reprograma, si no se quita. Devuelve su texto. */
    fun disparar(id: String): String? {
        var texto: String? = null
        cambiar { d ->
            val r = d.recordatorios.find { it.id == id } ?: return@cambiar d
            texto = r.texto
            if (r.repetir == "diario") {
                var s = r.cuando; while (s <= ahora()) s += 86400
                d.copy(recordatorios = d.recordatorios.map { if (it.id == id) it.copy(cuando = s) else it })
            } else d.copy(recordatorios = d.recordatorios.filter { it.id != id })
        }
        return texto
    }

    // ---------- hábitos ----------
    private fun racha(h: Habito): Int {
        var n = 0; var dia = LocalDate.now()
        if ((h.dias[dia.toString()] ?: 0) < h.meta) dia = dia.minusDays(1)
        while ((h.dias[dia.toString()] ?: 0) >= h.meta) { n++; dia = dia.minusDays(1) }
        return n
    }
    fun habitoNuevo(nombre: String, meta: Int, hora: String) = cambiar { d ->
        val (d1, id) = d.nuevoId("h")
        d1.copy(habitos = d1.habitos + Habito(id, Entender.limpiar(Entender.plano(nombre.ifBlank { "Hábito" }), nombre.ifBlank { "Hábito" }),
            meta.coerceAtLeast(1), if (Regex("^\\d{1,2}:\\d{2}$").matches(hora)) hora else ""))
    }
    /** Suma o resta; devuelve (cumplió justo ahora, racha). */
    fun habitoSumar(id: String, paso: Int = 1): Pair<Boolean, Int> {
        var res = false to 0
        cambiar { d ->
            d.copy(habitos = d.habitos.map { h ->
                if (h.id != id) return@map h
                val antes = h.dias[hoy()] ?: 0
                val ahoraN = (antes + paso).coerceAtLeast(0)
                val dias = (h.dias + (hoy() to ahoraN)).toSortedMap().let { m -> m.keys.toList().takeLast(60).associateWith { m[it]!! } }
                val n = h.copy(dias = dias); val r = racha(n)
                res = (antes < h.meta && h.meta <= ahoraN) to r
                n.copy(racha = r)
            })
        }
        if (res.first) Cuidados.premiar("habito", "$id-${hoy()}")
        return res
    }
    fun marcarAvisado(id: String) = cambiar { d -> d.copy(habitos = d.habitos.map { if (it.id == id) it.copy(avisado = hoy()) else it }) }
}
