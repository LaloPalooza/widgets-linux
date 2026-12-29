package mx.lalo.capa

import org.json.JSONArray
import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDateTime
import java.time.ZoneId

/**
 * El intérprete de Android debe entender lo mismo que mascota/mascota.py. esperado.json se regenera (desde la raíz del repo) con:
 * python3 -c "import sys,json;from datetime import datetime;sys.path.insert(0,'mascota');import mascota as m;
 * F='android/app/src/test/resources/';print(json.dumps([m.entender(f,datetime(2026,12,22,17,5)) for f in open(F+'frases.txt').read().strip().split(chr(10))],ensure_ascii=False))" > android/app/src/test/resources/esperado.json
 */
class EntenderTest {
    @Test fun igualQuePython() {
        val frases = javaClass.getResource("/frases.txt")!!.readText().trim().lines()
        val esperado = JSONArray(javaClass.getResource("/esperado.json")!!.readText())
        val ahora = LocalDateTime.of(2026, 12, 22, 17, 5, 0)
        val fallas = mutableListOf<String>()
        frases.forEachIndexed { i, f ->
            val e = esperado.getJSONObject(i); val k = Entender.entender(f, ahora)
            val campos = mutableMapOf<String, Any?>("tipo" to k.tipo)
            when (k.tipo) {
                "foco" -> { campos["minutos"] = k.minutos; campos["etiqueta"] = k.etiqueta }
                "habito" -> { campos["nombre"] = k.nombre; campos["meta"] = k.meta; campos["hora"] = k.hora }
                "recordatorio" -> { campos["texto"] = k.texto; campos["cuando"] = k.cuando; campos["repetir"] = k.repetir }
                "pendiente" -> campos["texto"] = k.texto
                "duda" -> campos["respuesta"] = k.respuesta
                "charla" -> campos["texto"] = k.texto
            }
            campos.forEach { (c, v) ->
                val py = if (e.isNull(c)) null else e.get(c)
                val pyN = if (c == "cuando") LocalDateTime.ofEpochSecond((py as Number).toLong(), 0,
                    ZoneId.systemDefault().rules.getOffset(java.time.Instant.ofEpochSecond(py.toLong()))).toString() else py?.toString()
                val ktN = if (c == "cuando") LocalDateTime.ofEpochSecond(v as Long, 0,
                    ZoneId.systemDefault().rules.getOffset(java.time.Instant.ofEpochSecond(v))).toString() else v?.toString()
                if (pyN != ktN) fallas += "«$f» $c: Python=$pyN Kotlin=$ktN"
            }
        }
        assertEquals(fallas.joinToString("\n"), 0, fallas.size)
    }
}
