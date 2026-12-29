package mx.lalo.capa

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.repeatOnLifecycle
import kotlinx.coroutines.delay

/** Toma datos solo mientras algo que los use está a la vista y la capa está al frente. */
@Composable
fun Muestreo(activo: Boolean, procesos: Boolean) {
    val ctx = LocalContext.current; val dueno = LocalLifecycleOwner.current
    LaunchedEffect(activo, procesos, Ajustes.optimizado) {
        if (activo) dueno.repeatOnLifecycle(Lifecycle.State.RESUMED) { while (true) { Sistema.muestrear(ctx, procesos); delay(if (Ajustes.optimizado) 4000 else 2000) } }
    }
}

fun irA(ctx: Context, accion: String, uri: String? = null) = try {
    ctx.startActivity(Intent(accion).apply { if (uri != null) data = Uri.parse(uri) }.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
} catch (_: Exception) { Escritorio.avisar("Este celular no tiene esa pantalla") }

@Composable
private fun Dato(nombre: String, valor: String) = Row(Modifier.fillMaxWidth()) {
    Text(nombre, Modifier.weight(1f), fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
    Text(valor, fontSize = 13.sp, fontWeight = FontWeight.Medium, maxLines = 1, overflow = TextOverflow.Ellipsis)
}

@Composable
private fun Chincheta(widget: String) {
    val c = MaterialTheme.colorScheme; val puesto = Escritorio.widgetPuesto(widget)
    BotonIcono(Icons.Rounded.PushPin, if (puesto) "Quitar de inicio" else "Anclar a inicio", tam = 30.dp, tinte = if (puesto) c.primary else c.onSurfaceVariant.copy(alpha = 0.45f)) {
        if (puesto) Escritorio.quitarWidget(widget) else Escritorio.agregarWidget(widget, 0) }
}

/** Tarjeta grande: título tranquilo, una línea de contexto y su chincheta. */
@Composable
private fun Bloque(titulo: String, pie: String, widget: String, contenido: @Composable ColumnScope.() -> Unit) = Column(Modifier.fillMaxWidth().vidrio(RoundedCornerShape(28.dp)).padding(14.dp)) {
    Row(Modifier.padding(start = 4.dp, bottom = 12.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) { Text(titulo, fontSize = 17.sp, lineHeight = 21.sp); if (pie.isNotEmpty()) Text(pie, fontSize = 12.sp, lineHeight = 15.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis) }
        Chincheta(widget) }
    Column(verticalArrangement = Arrangement.spacedBy(10.dp), content = contenido)
}

private fun estadoBateria() = with(Sistema) { if (cargando) "Cargando" else if (bateriaBaja) "Baja" else if (caliente) "Caliente" else "Bien" }
private fun estadoRam() = with(Sistema) { if (ram > 0.92f) "Casi llena" else if (ram > 0.8f) "Alta" else "Bien" }

@Composable
private fun FichaCpu(m: Modifier = Modifier, fondo: Boolean = true) { val s = Sistema
    Ficha("Procesador", Icons.Rounded.Memory, s.textoCpu, if (s.nucleos.isEmpty()) "" else "%", if (s.nucleos.isEmpty()) "Sin datos" else s.termico, m, aviso = s.termico.isNotEmpty() && s.termico !in listOf("Normal", "Tibio"), fondo = fondo) { if (s.nucleos.isNotEmpty()) Linea(s.hCpu, Modifier.fillMaxSize().padding(top = 6.dp)) } }
@Composable
private fun FichaRam(m: Modifier = Modifier, fondo: Boolean = true) { val s = Sistema
    Ficha("Memoria", Icons.Rounded.DeveloperBoard, "${(s.ram * 100).toInt()}", "%", estadoRam(), m, aviso = s.ram > 0.92f, fondo = fondo) { Linea(s.hRam, Modifier.fillMaxSize().padding(start = 8.dp, end = 0.dp, top = 6.dp, bottom = 8.dp), puntos = true) } }
@Composable
private fun FichaBateria(m: Modifier = Modifier, fondo: Boolean = true) { val s = Sistema
    Ficha("Batería", Icons.Rounded.BatteryFull, "", "", "", m, fondo = fondo) { Medidor(s.bateria / 100f, "${s.bateria}%", if (s.cargando) "Cargando" else if (s.temperatura > 1f) "%.0f °C".format(s.temperatura) else estadoBateria(), Modifier.fillMaxSize().padding(bottom = 8.dp), s.bateriaBaja) } }
@Composable
private fun FichaNucleos(m: Modifier = Modifier) { val s = Sistema
    Ficha("Núcleos", Icons.Rounded.Speed, if (s.nucleos.isEmpty()) "—" else "%.1f".format(s.nucleos.maxOf { it.actual } / 1_000_000f), if (s.nucleos.isEmpty()) "" else "GHz", if (s.nucleos.isEmpty()) "Sin datos" else "máx. %.1f".format(s.nucleos.maxOf { it.max } / 1_000_000f), m) {
        Palitos(s.nucleos.map { it.f }, Modifier.fillMaxSize().padding(horizontal = 12.dp).padding(top = 6.dp, bottom = 10.dp)) } }

@Composable
private fun Nota(t: String) = Text(t, fontSize = 12.sp, lineHeight = 16.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)

/** Página a la izquierda de inicio: todo lo que Android deja ver del equipo, en un tablero. */
@Composable
fun PaginaSistema(modifier: Modifier = Modifier) {
    val ctx = LocalContext.current; val s = Sistema; val c = MaterialTheme.colorScheme
    Column(modifier.verticalScroll(rememberScrollState()).padding(horizontal = 12.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        Bloque(s.nombre, "Android ${Build.VERSION.RELEASE} · encendido hace ${s.duracion(s.encendido)}", "sis:resumen") {
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { FichaCpu(Modifier.weight(1f).height(134.dp)); FichaNucleos(Modifier.weight(1f).height(134.dp)) }
            Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { FichaRam(Modifier.weight(1f).height(134.dp)); FichaBateria(Modifier.weight(1f).height(134.dp)) }
        }
        Bloque("Espacio", "${s.gb(s.discoTotal - s.discoUsado)} libres", "sis:almacen") {
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                val l = listOf(Triple("Ocupado", s.disco, c.primary) to s.gb(s.discoUsado), Triple("Memoria RAM", s.ram, c.onSurface.copy(alpha = 0.85f)) to s.gb(s.ramUsada)) +
                    if (s.swapTotal > 0) listOf(Triple("RAM extendida", s.swapUsada.toFloat() / s.swapTotal, c.onSurface.copy(alpha = 0.4f)) to s.gb(s.swapUsada)) else emptyList()
                Arcos(l.map { it.first.second to it.first.third }, "${(s.disco * 100).toInt()}%", "ocupado", Modifier.size(112.dp)); Spacer(Modifier.width(18.dp))
                Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(9.dp)) { l.forEach { (t, v) -> Row(verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(7.dp).clip(RoundedCornerShape(4.dp)).background(t.third)); Spacer(Modifier.width(8.dp)); Text(t.first, Modifier.weight(1f), fontSize = 13.sp, color = c.onSurfaceVariant); Text(v, fontSize = 13.sp) } } }
            }
        }
        Bloque("Tus apps hoy", if (s.usoDado) "Tiempo en pantalla" else "", "sis:procesos") {
            if (!s.usoDado) { Nota("Para ver qué apps has usado hoy y cuánto tiempo, Android pide «Acceso a datos de uso»."); Boton("Dar acceso", activo = true) { irA(ctx, Settings.ACTION_USAGE_ACCESS_SETTINGS) } }
            else UsoHoy(Modifier.fillMaxWidth().height(150.dp), 7, true)
        }
        Bloque("Batería", "${s.fuente} · salud ${s.salud.lowercase()}", "sis:bateria") {
            Row { Column(Modifier.weight(1f)) { Etiqueta(if (s.cargando) "Entrando" else "Gastando"); Cifra(if (s.corriente != 0) "${kotlin.math.abs(s.corriente)}" else "—", "mA", 22) }
                Column(Modifier.weight(1f)) { Etiqueta("Potencia"); Cifra("%.1f".format(kotlin.math.abs(s.watts)), "W", 22) }; Column(Modifier.weight(1f)) { Etiqueta("Voltaje"); Cifra("%.2f".format(s.voltaje), "V", 22) } }
            if (s.cargando && s.faltaCarga > 0) Dato("Llena en", s.duracion(s.faltaCarga)); if (s.ciclos > 0) Dato("Ciclos de carga", "${s.ciclos}")
            Boton("Uso por app") { irA(ctx, Intent.ACTION_POWER_USAGE_SUMMARY) }
        }
        Bloque("Red", s.red, "sis:red") {
            Row { Column(Modifier.weight(1f)) { Etiqueta("Bajada"); Cifra(s.velocidad(s.bajada).substringBefore(' '), s.velocidad(s.bajada).substringAfter(' '), 22) }
                Column(Modifier.weight(1f)) { Etiqueta("Subida"); Cifra(s.velocidad(s.subida).substringBefore(' '), s.velocidad(s.subida).substringAfter(' '), 22) } }
            Linea(s.hBajada, Modifier.fillMaxWidth().height(46.dp), 0f)
            Dato("Desde que encendió", "↓ ${s.tamano(s.redTotal.first)}  ↑ ${s.tamano(s.redTotal.second)}")
        }
        Bloque("Salida", "", "sis:salida") { SalidaContenido() }
        Bloque("Ficha técnica", "", "sis:gpu") {
            Dato("Chip", s.chip); Dato("Núcleos", "${s.nucleos.size}"); Dato("GPU", s.gpu.ifEmpty { "Leyendo…" }); s.usoGpu?.let { Dato("Uso de GPU", "${it.toInt()} %") }
            Dato("OpenGL", s.gpuVersion.removePrefix("OpenGL ES ").ifEmpty { "—" }); Dato("Pantalla", s.pantalla); Dato("Caché de RAM", s.gb(s.cache))
            Nota("Android no deja ver el uso de CPU ni los procesos internos: el porcentaje es la velocidad de los núcleos.")
        }
    }
}

/** Columnas de las apps más usadas hoy, con su icono debajo. Toca una para detenerla o ver sus datos. */
@Composable
private fun UsoHoy(m: Modifier, n: Int, conNombre: Boolean) {
    val ctx = LocalContext.current; val l = Sistema.procesos.take(n)
    if (l.isEmpty()) { Nota(if (Sistema.usoDado) "Nada todavía." else "Falta dar «Datos de uso» en Ajustes."); return }
    Row(m, horizontalArrangement = Arrangement.spacedBy(4.dp)) { l.forEachIndexed { i, p -> val a = Apps.lista.find { it.paquete == p.paquete }
        Column(Modifier.weight(1f).fillMaxHeight().clip(RoundedCornerShape(14.dp)).clickable { irA(ctx, Settings.ACTION_APPLICATION_DETAILS_SETTINGS, "package:${p.paquete}") }, horizontalAlignment = Alignment.CenterHorizontally) {
            if (conNombre) Text(p.detalle.replace(" min", "m").replace(" h", "h"), fontSize = 10.sp, maxLines = 1, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Columna(p.f, i == 0, Modifier.weight(1f).fillMaxWidth().padding(vertical = 6.dp))
            if (a != null) Image(a.icono, a.nombre, Modifier.size(26.dp)) else Icon(Icons.Rounded.Android, p.nombre, Modifier.size(26.dp).padding(3.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
        } } }
}

@Composable
private fun SalidaContenido() {
    val ctx = LocalContext.current; val s = Sistema
    Row(verticalAlignment = Alignment.CenterVertically) {
        Text(s.salida, Modifier.weight(1f), fontSize = 18.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Boton("Cambiar") { cambiarSalida(ctx) }
    }
    Row(verticalAlignment = Alignment.CenterVertically) {
        Slider(s.volumen, { s.ponerVolumen(ctx, it) }, Modifier.weight(1f)); Text("${(s.volumen * 100).toInt()} %", Modifier.padding(start = 8.dp), fontSize = 13.sp)
    }
    if (s.salidas.size > 1) Dato("Disponibles", s.salidas.joinToString(", "))
}

fun cambiarSalida(ctx: Context) {
    if (Build.VERSION.SDK_INT >= 34 && try { android.media.MediaRouter2.getInstance(ctx).showSystemOutputSwitcher() } catch (_: Exception) { false }) return
    if (Build.VERSION.SDK_INT >= 29) irA(ctx, Settings.Panel.ACTION_VOLUME) else irA(ctx, Settings.ACTION_SOUND_SETTINGS)
}

// ---------- lo mismo, en chico, para inicio ----------
@Composable
fun WidgetSistema(id: String) {
    val s = Sistema; val c = MaterialTheme.colorScheme; val ctx = LocalContext.current; val m = Modifier.fillMaxSize()
    when (id) {
        "sis:resumen" -> Column(m.padding(12.dp)) {
            Row(Modifier.padding(start = 4.dp, bottom = 9.dp), verticalAlignment = Alignment.CenterVertically) {
                Text(s.modelo, Modifier.weight(1f), fontSize = 15.sp, lineHeight = 18.sp, maxLines = 1, overflow = TextOverflow.Ellipsis); Text(s.duracion(s.encendido), fontSize = 11.5.sp, color = c.onSurfaceVariant, maxLines = 1) }
            Row(Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                listOf(Triple("Memoria", "${(s.ram * 100).toInt()}" to "%", s.ram), Triple("Espacio", "${(s.disco * 100).toInt()}" to "%", s.disco),
                    if (s.temperatura > 1f) Triple("Temp.", "${s.temperatura.toInt()}" to "°C", s.temperatura / 50f) else Triple("CPU", s.textoCpu to if (s.textoCpu == "—") "" else "%", s.ritmoCpu),
                    Triple("Batería", "${s.bateria}" to "%", s.bateria / 100f)).forEach { (n, v, f) ->
                    val aviso = (n == "Batería" && s.bateriaBaja) || (n == "Temp." && s.caliente)
                    Column(Modifier.weight(1f).fillMaxHeight().clip(RoundedCornerShape(18.dp)).background(c.onSurface.copy(alpha = 0.055f)).padding(horizontal = 10.dp, vertical = 8.dp), verticalArrangement = Arrangement.SpaceBetween) {
                        Text(n, fontSize = 10.5.sp, lineHeight = 12.sp, maxLines = 1, color = c.onSurfaceVariant); Cifra(v.first, v.second, 20)
                        Barra(f, alto = 4.dp, color = if (aviso) c.error else c.primary) }
                }
            }
        }
        "sis:cpu" -> FichaCpu(m, false)
        "sis:ram" -> FichaRam(m, false)
        "sis:bateria" -> FichaBateria(m, false)
        "sis:gpu" -> Ficha("GPU", Icons.Rounded.ViewInAr, s.usoGpu?.toInt()?.toString() ?: s.gpu.substringAfter(") ").take(14).ifEmpty { "—" }, if (s.usoGpu != null) "%" else "", "", m, fondo = false) { s.usoGpu?.let { Barra(it / 100f, Modifier.align(Alignment.Center).padding(horizontal = 14.dp)) } }
        "sis:almacen" -> Ficha("Espacio", Icons.Rounded.Storage, "", "", "", m, fondo = false) { Arcos(listOf(s.disco to c.primary), "${(s.disco * 100).toInt()}%", "ocupado", Modifier.fillMaxSize().padding(8.dp)) }
        "sis:red" -> Ficha(s.red, Icons.Rounded.Wifi, s.velocidad(s.bajada).substringBefore(' '), s.velocidad(s.bajada).substringAfter(' '), "↑ ${s.velocidad(s.subida)}", m, fondo = false) { Linea(s.hBajada, Modifier.fillMaxSize().padding(top = 6.dp), 0f) }
        "sis:salida" -> Row(m.padding(horizontal = 14.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Rounded.Headphones, null, Modifier.size(18.dp), tint = c.onSurfaceVariant); Spacer(Modifier.width(10.dp))
            Text(s.salida, Modifier.weight(1f), fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text("${(s.volumen * 100).toInt()} %", fontSize = 13.sp, color = c.onSurfaceVariant); Spacer(Modifier.width(10.dp)); Boton("Cambiar") { cambiarSalida(ctx) }
        }
        "sis:procesos" -> Column(m.padding(14.dp)) { Text("Tus apps hoy", fontSize = 12.5.sp, color = c.onSurfaceVariant); Spacer(Modifier.height(6.dp)); UsoHoy(Modifier.fillMaxWidth().weight(1f), 7, true) }
    }
}
