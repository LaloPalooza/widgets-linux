package mx.lalo.capa

import android.app.Activity
import android.content.Intent
import android.speech.RecognizerIntent
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.Send
import androidx.compose.material.icons.rounded.Add
import androidx.compose.material.icons.rounded.Check
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.Close
import androidx.compose.material.icons.rounded.Visibility
import androidx.compose.material.icons.rounded.Delete
import androidx.compose.material.icons.rounded.FolderOpen
import androidx.compose.material.icons.rounded.Pets
import androidx.compose.material.icons.rounded.Today
import androidx.compose.material.icons.rounded.LocalFireDepartment
import androidx.compose.material.icons.rounded.Mic
import androidx.compose.material.icons.rounded.Palette
import androidx.compose.material.icons.rounded.Pause
import androidx.compose.material.icons.rounded.PlayArrow
import androidx.compose.material.icons.rounded.RadioButtonUnchecked
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material.icons.rounded.Remove
import androidx.compose.material.icons.rounded.Stop
import androidx.compose.material.icons.rounded.Timer
import androidx.compose.material.icons.rounded.Undo
import androidx.compose.material.icons.rounded.Checklist
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.time.LocalDate

private val PESTANAS = listOf(
    Triple("casa", "Casa", Icons.Rounded.Pets), Triple("hoy", "Hoy", Icons.Rounded.Today), Triple("foco", "Foco", Icons.Rounded.Timer),
    Triple("pendientes", "Pendientes", Icons.Rounded.Checklist), Triple("rachas", "Rachas", Icons.Rounded.LocalFireDepartment),
    Triple("orden", "Orden", Icons.Rounded.FolderOpen), Triple("estilo", "Estilo", Icons.Rounded.Palette),
)

/** Panel de Axo (mascota/qml/MascotaPanel.qml), acomodado en vertical para el celular. */
@Composable
fun PanelAxo() {
    val pestana = Axo.pestana
    DisposableEffect(Unit) { onDispose { Axo.pestana = "casa" } }
    var texto by rememberSaveable { mutableStateOf("") }
    var mirar by remember { mutableStateOf(Offset.Zero) }
    val ctx = LocalContext.current
    val voz = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
        val dicho = r.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)?.firstOrNull()
        if (r.resultCode == Activity.RESULT_OK && !dicho.isNullOrBlank()) Axo.decir(dicho)
    }
    fun enviar() { if (texto.isNotBlank()) { Axo.decir(texto); texto = "" } }

    Column(Modifier.fillMaxSize().padding(horizontal = 14.dp).padding(top = 10.dp, bottom = 14.dp)) {
        // Las seis pestañas caben en un celular angosto: icono + nombre corto (como la barra de abajo de Android)
        Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(MaterialTheme.colorScheme.surfaceContainerHighest.copy(alpha = 0.5f)).padding(4.dp)) {
            PESTANAS.forEach { (id, nombre, icono) ->
                val sel = pestana == id
                Column(Modifier.weight(if (id == "pendientes") 1.6f else 1f).clip(RoundedCornerShape(14.dp)).background(if (sel) MaterialTheme.colorScheme.primary else Color.Transparent)
                    .clickable { Axo.pestana = id }.padding(vertical = 6.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Icon(icono, null, Modifier.size(20.dp), tint = if (sel) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface)
                    Text(nombre, fontSize = 10.sp, maxLines = 1, softWrap = false, color = if (sel) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface)
                }
            }
        }
        Spacer(Modifier.height(10.dp))
        // Axo grande que te sigue con la mirada + resumen
        if (pestana != "estilo" && pestana != "casa") Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.width(132.dp).pointerInput(Unit) {
                awaitPointerEventScope { while (true) { val e = awaitPointerEvent(); e.changes.firstOrNull()?.let {
                    mirar = Offset((it.position.x / size.width - 0.5f) * 2, (it.position.y / size.height - 0.45f) * 2) } } }
            }, horizontalAlignment = Alignment.CenterHorizontally) {
                Mascota(Modifier.size(120.dp, 104.dp).clickable { Axo.sentir("feliz", 1800); Cuidados.acariciar() }, Axo.animo, Axo.accesorio, mirar)
                Text(Axo.leyenda, fontSize = 12.sp, fontWeight = FontWeight.Medium, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                val d = AxoDatos.datos
                val pend = d.pendientes.filter { !it.hecho }
                Resumen("Pendientes", pend.firstOrNull()?.texto?.let { if (pend.size > 1) "$it y ${pend.size - 1} más" else it } ?: "Nada pendiente")
                Resumen("Avisos", d.recordatorios.minByOrNull { it.cuando }?.let { "${Entender.fechaBonita(it.cuando)} · ${it.texto}" } ?: "Ninguno")
                Resumen("Hábitos", when (d.habitos.size) {
                    0 -> "Todavía ninguno"
                    1 -> d.habitos[0].let { "${it.nombre} ${it.dias[AxoDatos.hoy()] ?: 0}/${it.meta}" }
                    else -> "${d.habitos.count { (it.dias[AxoDatos.hoy()] ?: 0) >= it.meta }} de ${d.habitos.size} hoy"
                })
            }
        }
        Spacer(Modifier.height(10.dp))
        Box(Modifier.fillMaxWidth().weight(1f)) {
            when (pestana) {
                "casa" -> Casa()
                "hoy" -> Hoy()
                "foco" -> FocoPestana()
                "pendientes" -> Pendientes()
                "rachas" -> Rachas()
                "orden" -> OrdenPestana()
                "estilo" -> Column(Modifier.verticalScroll(rememberScrollState())) { EstiloAxo() }
            }
        }
        Spacer(Modifier.height(10.dp))
        if (pestana != "casa") Campo(texto, { texto = it }, "Dile algo a ${Ajustes.nombre}: «recuérdame llamar a Flor a las 6»", alEnviar = ::enviar) {
            BotonIcono(Icons.Rounded.Mic, "Hablar", tam = 38.dp) {
                try { voz.launch(Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                    RecognizerIntent.LANGUAGE_MODEL_FREE_FORM).putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-MX")
                    .putExtra(RecognizerIntent.EXTRA_PROMPT, "Dile algo a ${Ajustes.nombre}"))
                } catch (_: Exception) { Axo.decirGlobo("Este celular no tiene dictado por voz", 3000) }
            }
            BotonIcono(Icons.AutoMirrored.Rounded.Send, "Enviar", tam = 38.dp, relleno = true, onClick = ::enviar)
        }
        if (pestana != "casa" && Axo.globo.isNotEmpty()) Text(Axo.globo, Modifier.padding(start = 16.dp, top = 6.dp), fontSize = 12.sp,
            color = MaterialTheme.colorScheme.primary, maxLines = 2)
    }
}

@Composable
private fun Resumen(titulo: String, texto: String) = Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp))
    .background(MaterialTheme.colorScheme.surfaceContainerHighest.copy(alpha = 0.5f)).padding(horizontal = 10.dp, vertical = 6.dp)) {
    Etiqueta(titulo); Text(texto, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
}

private fun mmss(s: Long) = "%d:%02d".format(maxOf(0, s) / 60, maxOf(0, s) % 60)

@Composable
private fun RelojFoco(grande: Boolean) {
    val f = AxoDatos.datos.foco
    @Suppress("UNUSED_VARIABLE") val t = Axo.reloj
    if (f == null) return
    val resta = if (f.pausado != null) f.fin - f.pausado else f.fin - AxoDatos.ahora()
    Column {
        Etiqueta(if (f.etiqueta == "descanso") "Descanso" else "Foco" + if (f.etiqueta.isNotEmpty()) ": ${f.etiqueta}" else "")
        Text(mmss(resta), fontSize = if (grande) 56.sp else 36.sp, fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.primary)
        Barra(1f - resta.toFloat() / (f.minutos * 60f))
        Spacer(Modifier.height(8.dp))
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (f.pausado == null) Boton("Pausa", Icons.Rounded.Pause) { AxoDatos.focoPausa() }
            else Boton("Seguir", Icons.Rounded.PlayArrow, true) { AxoDatos.focoSeguir() }
            Boton("Cortar", Icons.Rounded.Stop) { AxoDatos.focoCortar() }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Hoy() = Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
    val d = AxoDatos.datos
    Tarjeta(Modifier.fillMaxWidth()) {
        if (d.foco != null) RelojFoco(false) else {
            Etiqueta("Foco rápido")
            Text("25:00", fontSize = 36.sp, fontWeight = FontWeight.Bold)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Boton("Foco 25", activo = true) { AxoDatos.foco(25); Axo.sentir("concentrado", 1500) }
                Boton("50 min") { AxoDatos.foco(50) }
                Boton("Descanso 5") { AxoDatos.foco(5, "descanso") }
            }
        }
    }
    Tarjeta(Modifier.fillMaxWidth()) {
        Etiqueta("Lo de hoy")
        val pend = d.pendientes.filter { !it.hecho }.take(3)
        val avisos = d.recordatorios.sortedBy { it.cuando }.take(3)
        if (pend.isEmpty() && avisos.isEmpty()) Text("Nada por ahora. Escríbele abajo: «tengo que…», «recuérdame…».", fontSize = 13.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
        pend.forEach { FilaPendiente(it.id, it.texto, it.hecho) }
        avisos.forEach { Text("⏰ ${Entender.fechaBonita(it.cuando)} · ${it.texto}", fontSize = 13.sp, modifier = Modifier.padding(vertical = 3.dp)) }
    }
}

@Composable
private fun FocoPestana() = Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp)) {
    val d = AxoDatos.datos
    Tarjeta(Modifier.fillMaxWidth()) {
        if (d.foco != null) RelojFoco(true) else {
            Etiqueta("Empieza un foco"); Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) { listOf(25, 40, 50, 90).forEach { m -> Boton("$m min", activo = m == 25) { AxoDatos.foco(m) } } }
            Spacer(Modifier.height(8.dp)); Etiqueta("Descanso"); Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) { listOf(5, 15).forEach { m -> Boton("$m min") { AxoDatos.foco(m, "descanso") } } }
        }
    }
    Tarjeta(Modifier.fillMaxWidth()) {
        Etiqueta("Minutos de foco")
        val hoy = d.focos[AxoDatos.hoy()] ?: 0
        val semana = (0..6).sumOf { d.focos[LocalDate.now().minusDays(it.toLong()).toString()] ?: 0 }
        Text("Hoy: $hoy min · Últimos 7 días: $semana min", fontSize = 14.sp)
        Text("Durante el foco ${Ajustes.nombre} se pone su banda y cuenta el tiempo colgado de la barra.", fontSize = 12.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

@Composable
private fun FilaPendiente(id: String, texto: String, hecho: Boolean) = Row(Modifier.fillMaxWidth().padding(vertical = 2.dp), verticalAlignment = Alignment.CenterVertically) {
    Icon(if (hecho) Icons.Rounded.CheckCircle else Icons.Rounded.RadioButtonUnchecked, "Hecho",
        Modifier.size(22.dp).clip(CircleShape).clickable { AxoDatos.hecho(id); if (!hecho) Axo.sentir("feliz", 1500) }, tint = MaterialTheme.colorScheme.primary)
    Spacer(Modifier.width(8.dp))
    Text(texto, Modifier.weight(1f), fontSize = 14.sp, color = if (hecho) MaterialTheme.colorScheme.onSurfaceVariant else MaterialTheme.colorScheme.onSurface)
    BotonIcono(Icons.Rounded.Delete, "Borrar", tam = 32.dp, tinte = MaterialTheme.colorScheme.onSurfaceVariant) { AxoDatos.borrar(id) }
}

@Composable
private fun Pendientes() {
    var nuevo by rememberSaveable { mutableStateOf("") }
    Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Campo(nuevo, { nuevo = it }, "Nuevo pendiente", alEnviar = { if (nuevo.isNotBlank()) { AxoDatos.pendienteNuevo(nuevo); nuevo = "" } }) {
            BotonIcono(Icons.Rounded.Add, "Agregar", tam = 38.dp, relleno = true) { if (nuevo.isNotBlank()) { AxoDatos.pendienteNuevo(nuevo); nuevo = "" } }
        }
        val d = AxoDatos.datos
        d.pendientes.forEach { FilaPendiente(it.id, it.texto, it.hecho) }
        Etiqueta("Recordatorios")
        if (d.recordatorios.isEmpty()) Text("Ninguno. Ej.: «recuérdame pagar la luz mañana a las 9».", fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
        d.recordatorios.sortedBy { it.cuando }.forEach { r ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(Entender.fechaBonita(r.cuando) + if (r.repetir != null) " ↻" else "", fontSize = 12.sp, color = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.width(96.dp))
                Text(r.texto, Modifier.weight(1f), fontSize = 14.sp)
                BotonIcono(Icons.Rounded.Delete, "Borrar", tam = 32.dp, tinte = MaterialTheme.colorScheme.onSurfaceVariant) { AxoDatos.borrar(r.id) }
            }
        }
    }
}

@Composable
private fun Rachas() {
    var nombre by rememberSaveable { mutableStateOf("") }
    var meta by rememberSaveable { mutableStateOf(1) }
    var hora by rememberSaveable { mutableStateOf("") }
    fun crear() { if (nombre.isNotBlank()) { AxoDatos.habitoNuevo(nombre, meta, hora); nombre = ""; meta = 1; hora = "" } }
    Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
            Campo(nombre, { nombre = it }, "Nuevo hábito", Modifier.weight(1f))
            BotonIcono(Icons.Rounded.Remove, "Menos", tam = 32.dp) { meta = maxOf(1, meta - 1) }
            Text("${meta}×", fontSize = 13.sp)
            BotonIcono(Icons.Rounded.Add, "Más", tam = 32.dp) { meta = minOf(50, meta + 1) }
            Campo(hora, { v -> hora = v.filter { it.isDigit() || it == ':' }.take(5) }, "--:--", Modifier.width(78.dp),
                teclado = KeyboardOptions(keyboardType = KeyboardType.Number, imeAction = ImeAction.Done))
            BotonIcono(Icons.Rounded.Check, "Crear", tam = 36.dp, relleno = true, onClick = ::crear)
        }
        val habitos = AxoDatos.datos.habitos
        if (habitos.isEmpty()) Text("Ej.: «8 vasos de agua», «leer 1 vez a las 10». Te aviso a la hora y llevo tu racha.", fontSize = 13.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
        habitos.forEach { h ->
            val hoy = h.dias[AxoDatos.hoy()] ?: 0
            Tarjeta(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text(h.nombre, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                        Text((if (h.hora.isNotEmpty()) "Aviso ${h.hora} · " else "") + "Racha ${h.racha} " + if (h.racha == 1) "día" else "días",
                            fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    BotonIcono(Icons.Rounded.Remove, "Menos", tam = 32.dp) { AxoDatos.habitoSumar(h.id, -1) }
                    Text("$hoy/${h.meta}", fontWeight = FontWeight.Bold, color = if (hoy >= h.meta) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface)
                    BotonIcono(Icons.Rounded.Add, "Sumar", tam = 36.dp, relleno = true) {
                        val (cumplio, racha) = AxoDatos.habitoSumar(h.id, 1)
                        if (cumplio) { Axo.sentir("festeja", 3500); Axo.decirGlobo("¡${h.nombre}: cumplido! Racha de $racha", 4000) }
                    }
                    BotonIcono(Icons.Rounded.Delete, "Borrar", tam = 32.dp, tinte = MaterialTheme.colorScheme.onSurfaceVariant) { AxoDatos.borrar(h.id) }
                }
                Spacer(Modifier.height(6.dp))
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    val lunes = LocalDate.now().minusDays((LocalDate.now().dayOfWeek.value - 1).toLong())
                    listOf("L", "M", "M", "J", "V", "S", "D").forEachIndexed { i, letra ->
                        val dia = lunes.plusDays(i.toLong())
                        val ok = (h.dias[dia.toString()] ?: 0) >= h.meta
                        Box(Modifier.size(24.dp).clip(RoundedCornerShape(6.dp)).background(if (ok) MaterialTheme.colorScheme.primary else Color.Transparent)
                            .border(1.dp, if (dia == LocalDate.now()) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant, RoundedCornerShape(6.dp)),
                            contentAlignment = Alignment.Center) {
                            Text(letra, fontSize = 11.sp, color = if (ok) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurfaceVariant)
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun OrdenPestana() {
    val ctx = LocalContext.current
    var vista by remember { mutableStateOf<Orden.Vista?>(null) }
    var aviso by remember { mutableStateOf("") }
    var permiso by remember { mutableStateOf(Orden.permitido(ctx)) }
    LaunchedEffect(permiso) { if (permiso) vista = Orden.ver(ctx) }
    Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        if (!permiso) {
            Text("Para ordenar Descargas, Android pide el permiso «Acceso a todos los archivos». ${Ajustes.nombre} solo mueve archivos " +
                "dentro de Descargas; nunca borra nada, y «Deshacer» los regresa.", fontSize = 13.sp)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Boton("Dar permiso", activo = true) { Orden.pedirPermiso(ctx) }
                Boton("Ya lo di", Icons.Rounded.Refresh) { permiso = Orden.permitido(ctx) }
            }
            return@Column
        }
        val v = vista
        Etiqueta("Descargas")
        Text(when (v?.total) { null -> "Revisando…"; 0 -> "Todo en orden"; 1 -> "1 archivo suelto"; else -> "${v.total} archivos sueltos" },
            fontSize = 20.sp, fontWeight = FontWeight.Bold)
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Boton("Ordenar", Icons.Rounded.FolderOpen, activo = (v?.total ?: 0) > 0) {
                val n = Orden.hacer(ctx, Ajustes.nombre); vista = Orden.ver(ctx)
                aviso = if (n > 0) "Listo: moví $n archivos a «Ordenado por ${Ajustes.nombre}»." else "No había nada que mover."
                if (n > 0) Axo.sentir("festeja", 3000)
            }
            Boton("Deshacer", Icons.Rounded.Undo) { val n = Orden.deshacer(ctx); vista = Orden.ver(ctx); aviso = if (n > 0) "Regresé $n archivos a su lugar." else "No hay nada que deshacer." }
            BotonIcono(Icons.Rounded.Refresh, "Revisar") { vista = Orden.ver(ctx) }
        }
        if (aviso.isNotEmpty()) Text(aviso, fontSize = 13.sp, color = MaterialTheme.colorScheme.primary)
        v?.grupos?.take(6)?.forEach { g ->
            Row(verticalAlignment = Alignment.CenterVertically) {
                Text(g.tipo, fontWeight = FontWeight.Medium, fontSize = 14.sp, modifier = Modifier.width(150.dp))
                Text(g.ejemplos.joinToString(", "), Modifier.weight(1f), fontSize = 12.sp, maxLines = 1, overflow = TextOverflow.Ellipsis,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
                Text("${g.cuantos}", fontWeight = FontWeight.Bold, fontSize = 13.sp, modifier = Modifier.padding(start = 6.dp))
            }
        }
        if ((v?.grupos?.size ?: 0) > 6) Text("y ${v!!.grupos.size - 6} tipos más", fontSize = 12.sp)
        Text("Se acomodan por tipo en Descargas/«Ordenado por ${Ajustes.nombre}». Se saltan los que se están descargando.", fontSize = 12.sp,
            color = MaterialTheme.colorScheme.onSurfaceVariant)
    }
}

/** Una tarjeta por personaje, con el personaje vivo: tócala para que sea quien cuelga de la isla. */
@Composable
fun ElegirPersonaje() = Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
    val c = MaterialTheme.colorScheme
    PERSONAJES.forEach { (id, tipo) ->
        val sel = Ajustes.mascota == id; val forma = RoundedCornerShape(24.dp)
        Column(Modifier.weight(1f).clip(forma).background(if (sel) c.primaryContainer else c.surfaceContainerHighest.copy(alpha = 0.5f))
            .border(2.dp, if (sel) c.primary else Color.Transparent, forma).clickable { Ajustes.mascota = id; Axo.sentir("feliz", 1800) }.padding(top = 14.dp, bottom = 12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Mascota(Modifier.size(118.dp, 102.dp), if (sel && Axo.animo == "feliz") "feliz" else "normal", "", ojos = Ajustes.ojosDe(id), personaje = id)
            Spacer(Modifier.height(8.dp))
            val tinta = if (sel) c.onPrimaryContainer else c.onSurface
            Text(tipo, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, color = tinta)
            Text(if (sel) "${Ajustes.nombreDe(id)} · en tu isla" else Ajustes.nombreDe(id), fontSize = 12.sp, color = tinta.copy(alpha = 0.8f), maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

/** Estilo y colores de Axo (mascota/qml/MascotaAjustes.qml). También está en Ajustes de la capa. */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun EstiloAxo() = Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    ElegirPersonaje()
    var nombre by remember(Ajustes.mascota) { mutableStateOf(Ajustes.nombre) }
    Etiqueta("Nombre")
    Campo(nombre, { nombre = it; if (it.isNotBlank()) Ajustes.nombre = it.trim() }, "Nombre", Modifier.fillMaxWidth())
    Etiqueta("Color")
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Axo.variedades.forEach { (id, nombre, colores) ->
            val sel = Ajustes.variedad == id
            Row(Modifier.clip(RoundedCornerShape(50)).background(if (sel) MaterialTheme.colorScheme.primaryContainer else MaterialTheme.colorScheme.surfaceContainerHighest.copy(alpha = 0.6f))
                .clickable { Ajustes.variedad = id }.padding(horizontal = 10.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
                val c = when (id) { "tema" -> MaterialTheme.colorScheme.primary; "propio" -> colorDe(Ajustes.cuerpo); else -> colorDe(colores.first) }
                Box(Modifier.size(14.dp).clip(CircleShape).background(c).border(1.dp, if (id == "propio" || id == "tema") c.oscuro(1.3f) else colorDe(colores.second), CircleShape))
                Spacer(Modifier.width(6.dp)); Text(nombre, fontSize = 13.sp)
            }
        }
    }
    if (Ajustes.variedad == "tema") Text("Sigue los colores del fondo de pantalla: si cambias el fondo, ${Ajustes.nombre} cambia contigo.",
        fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
    if (Ajustes.variedad == "propio") {
        val hc = colorDe(Ajustes.cuerpo).aHsl(); val hb = colorDe(Ajustes.branquias).aHsl()
        Deslizador("Cuerpo", hc[0], 0f..359f, "${hc[0].toInt()}°") { Ajustes.cuerpo = hsl(it, 0.75f, 0.85f).hex() }
        Deslizador(if (Ajustes.mascota == "arana") "Patas" else "Branquias", hb[0], 0f..359f, "${hb[0].toInt()}°") { Ajustes.branquias = hsl(it, 0.72f, 0.62f).hex() }
    }
    Etiqueta("Ojos")
    Opciones(listOf("kawaii" to "Kawaii", "brillantes" to "Brillan", "redondos" to "Redondos", "pixel" to "Pixel"), Ajustes.ojosVivos) { Ajustes.ojosVivos = it }
    Interruptor("Contorno", Ajustes.contorno) { Ajustes.contorno = it }
    Deslizador("Tamaño", Ajustes.tamano, 0.7f..1.4f, "${(Ajustes.tamano * 100).toInt()} %") { Ajustes.tamano = it }
    if (Ajustes.mascota != "arana") { Etiqueta("Cuelga de")
    Opciones(listOf("cadena" to "Cadenita", "hilo" to "Hilo"), Ajustes.tipoHilo) { Ajustes.tipoHilo = it } }
    Deslizador("Largo", Ajustes.hilo, 16f..140f, "${Ajustes.hilo.toInt()} dp") { Ajustes.hilo = it }
    Etiqueta("Comportamiento")
    Interruptor("Mostrar a ${Ajustes.nombre} en la isla", Ajustes.mostrarAxo) { Ajustes.mostrarAxo = it }
    Etiqueta("La misma en la laptop")
    var escrito by remember { mutableStateOf(Ajustes.codigoEnlace) }   // tal como se teclea: limpiar el propio texto confunde al teclado y se come letras
    val codigo = Ajustes.codigoEnlace
    val sinCorregir = KeyboardOptions(capitalization = androidx.compose.ui.text.input.KeyboardCapitalization.Characters, autoCorrectEnabled = false, keyboardType = KeyboardType.Password, imeAction = ImeAction.Done)
    Campo(escrito, { v -> escrito = v; val c = v.uppercase().filter { it.isLetterOrDigit() }.take(10); if (c != Ajustes.codigoEnlace) { Ajustes.codigoEnlace = c; Enlace.pronto(300) } }, "Código que muestra la laptop", teclado = sinCorregir)
    Text(when { codigo.length < 10 -> "En la laptop: panel de la mascota → Estilo → «La misma en el celular». Los dos en la misma wifi."; Enlace.estado.isEmpty() -> "Buscando a la laptop…"; else -> Enlace.estado },
        fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
    if (codigo.length == 10 && (Ajustes.ipEnlace.isNotEmpty() || Enlace.estado.startsWith("No encontr"))) {
        var ip by remember { mutableStateOf(Ajustes.ipEnlace) }
        Campo(ip, { v -> ip = v; Ajustes.ipEnlace = v.filter { it.isDigit() || it == '.' }.take(15); Enlace.pronto(1500) }, "IP de la laptop (solo si no la encuentra)", alEnviar = { Enlace.pronto(100) }, teclado = sinCorregir) {
            BotonIcono(Icons.Rounded.Refresh, "Buscar", tam = 38.dp, relleno = true) { Enlace.pronto(100) } }
    }
    Etiqueta("Se asoma a chismosear")
    Opciones(listOf("nunca" to "Nunca", "poco" to "Poco", "normal" to "Normal", "mucho" to "Mucho"), Ajustes.chisme) { Ajustes.chisme = it; Atajos.vivo?.orilla?.programarChisme() }
    if (Ajustes.chisme != "nunca") {
        Interruptor("También sobre otras apps", Ajustes.chismeFuera, if (Atajos.vivo == null) "Falta activar «Atajos» en Ajustes → Permisos" else "Solo la cabecita, unos segundos. No sale en foco, dormida ni con el celular acostado") { Ajustes.chismeFuera = it }
        if (Ajustes.chismeFuera) Interruptor("Respetar «No molestar»", Ajustes.chismeRespeta) { Ajustes.chismeRespeta = it }
        Boton(if (Axo.pedido || Axo.pedidoFuera) "Ya va: ve al inicio o abre otra app" else "Que se asome ahora", Icons.Rounded.Visibility) { Cuidados.rasgo("chismoso"); Axo.pedido = true; Axo.pedidoFuera = Ajustes.chismeFuera && Atajos.vivo != null }
        val ctx = LocalContext.current; val porque = Chisme.motivo(ctx)
        listOfNotNull(porque?.let { "Ahora no sale sola: $it." }, Axo.ultimaFuera.takeIf { it.isNotEmpty() && Ajustes.chismeFuera }?.let { "Sobre otra app, $it" }).forEach {
            Text(it, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant) }
    }
    Interruptor("Se columpia solo", Ajustes.columpio) { Ajustes.columpio = it }
    Interruptor("Se mueve con la inclinación", Ajustes.inclinar, "Usa el sensor de movimiento, solo con el inicio a la vista") { Ajustes.inclinar = it }
    Interruptor("Mira hacia tu dedo", Ajustes.seguirDedo) { Ajustes.seguirDedo = it }
    Interruptor("Audífonos con música", Ajustes.musica) { Ajustes.musica = it }
    Interruptor("Batería y calor", Ajustes.sistema, "Se cansa con poca batería y suda si el celular se calienta") { Ajustes.sistema = it }
    Interruptor("Se sorprende con notificaciones", Ajustes.avisos) { Ajustes.avisos = it }
    Interruptor("Festividades y antojos", Ajustes.festividades, "Café de olla, taco, chela del viernes, Muertos, 15 de septiembre, Navidad") { Ajustes.festividades = it }
    Interruptor("Duerme de 1 a 6", Ajustes.dormir) { Ajustes.dormir = it }
}

@Suppress("unused") private val sinUsar: ImageVector = Icons.Rounded.Close
