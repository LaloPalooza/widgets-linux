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

/** Gráfica de los últimos 40 datos. max <= 0: se ajusta sola. */
@Composable
fun Grafica(h: List<Float>, modifier: Modifier, max: Float = 1f) {
    val c = MaterialTheme.colorScheme.primary
    Canvas(modifier) {
        if (h.size < 2) return@Canvas
        val tope = if (max > 0) max else h.max().coerceAtLeast(1f)
        val paso = size.width / 39f; val x0 = size.width - paso * (h.size - 1)
        fun y(v: Float) = size.height - 2f - (v / tope).coerceIn(0f, 1f) * (size.height - 4f)
        val p = Path().apply { moveTo(x0, y(h[0])); for (i in 1 until h.size) { val x = x0 + paso * i; val xa = x - paso / 2; cubicTo(xa, y(h[i - 1]), xa, y(h[i]), x, y(h[i])) } }
        val r = Path().apply { addPath(p); lineTo(size.width, size.height); lineTo(x0, size.height); close() }
        drawPath(r, Brush.verticalGradient(listOf(c.copy(alpha = 0.35f), c.copy(alpha = 0.02f))))
        drawPath(p, c, style = Stroke(2.dp.toPx(), cap = StrokeCap.Round))
        drawCircle(c, 3.dp.toPx(), Offset(size.width - 3.dp.toPx(), y(h.last())))
    }
}

@Composable
private fun Numero(v: String, u: String, tam: Int = 30) = Row(verticalAlignment = Alignment.Bottom) {
    Text(v, fontSize = tam.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, modifier = Modifier.alignByBaseline())
    if (u.isNotEmpty()) Text(" $u", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.alignByBaseline())
}

@Composable
private fun Dato(nombre: String, valor: String) = Row(Modifier.fillMaxWidth()) {
    Text(nombre, Modifier.weight(1f), fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
    Text(valor, fontSize = 13.sp, fontWeight = FontWeight.Medium, maxLines = 1, overflow = TextOverflow.Ellipsis)
}

/** Tarjeta de la página, con su chincheta para anclarla a inicio. */
@Composable
private fun Bloque(titulo: String, icono: ImageVector, widget: String, contenido: @Composable ColumnScope.() -> Unit) {
    val c = MaterialTheme.colorScheme
    Column(Modifier.fillMaxWidth().vidrio(RoundedCornerShape(24.dp)).padding(start = 16.dp, end = 16.dp, bottom = 16.dp, top = 8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Icon(icono, null, Modifier.size(20.dp), tint = c.primary); Spacer(Modifier.width(8.dp))
            Text(titulo, Modifier.weight(1f), fontWeight = FontWeight.SemiBold, fontSize = 15.sp)
            val puesto = Escritorio.widgetPuesto(widget)
            BotonIcono(Icons.Rounded.PushPin, if (puesto) "Quitar de inicio" else "Anclar a inicio", tam = 36.dp, tinte = if (puesto) c.primary else c.onSurfaceVariant.copy(alpha = 0.6f)) {
                if (puesto) Escritorio.quitarWidget(widget) else Escritorio.agregarWidget(widget, 0)
            }
        }
        Column(verticalArrangement = Arrangement.spacedBy(8.dp), content = contenido)
    }
}

@Composable
private fun Nota(t: String) = Text(t, fontSize = 12.sp, lineHeight = 16.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)

/** Página a la izquierda de inicio: todo lo que Android deja ver del equipo. */
@Composable
fun PaginaSistema(modifier: Modifier = Modifier) {
    val ctx = LocalContext.current; val s = Sistema; val c = MaterialTheme.colorScheme
    Column(modifier.verticalScroll(rememberScrollState()).padding(horizontal = 12.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Bloque("Mi teléfono", Icons.Rounded.PhoneAndroid, "sis:resumen") {
            Dato("Modelo", s.nombre); Dato("Procesador", s.chip)
            Dato("Sistema", "Android ${Build.VERSION.RELEASE}"); Dato("Pantalla", s.pantalla); Dato("Encendido hace", s.duracion(s.encendido))
        }
        Bloque("CPU", Icons.Rounded.Memory, "sis:cpu") {
            if (s.nucleos.isNotEmpty()) Row(verticalAlignment = Alignment.CenterVertically) {
                Numero(s.textoCpu, "% ${s.pieCpu}")
                Spacer(Modifier.width(12.dp)); Grafica(s.hCpu, Modifier.weight(1f).height(40.dp))
            }
            if (s.nucleos.isNotEmpty()) Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                s.nucleos.forEach { n -> Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                    Box(Modifier.fillMaxWidth().height(44.dp).clip(RoundedCornerShape(8.dp)).background(c.surfaceContainerHighest.copy(alpha = 0.6f)), contentAlignment = Alignment.BottomCenter) {
                        Box(Modifier.fillMaxWidth().fillMaxHeight(n.f.coerceAtLeast(0.04f)).background(c.primary)) }
                    Text("%.1f".format(n.actual / 1_000_000f), fontSize = 10.sp, color = c.onSurfaceVariant)
                } }
            } else Nota("Este equipo no deja leer la frecuencia de los núcleos.")
            if (s.nucleos.isNotEmpty()) Dato("GHz por núcleo", "${s.nucleos.size} núcleos, máx. ${"%.2f".format(s.nucleos.maxOf { it.max } / 1_000_000f)}")
            if (s.termico.isNotEmpty()) Dato("Estado térmico", s.termico)
            Nota("Android no deja que ninguna app vea el uso de CPU; la velocidad de cada núcleo sí, y sube con el trabajo.")
        }
        Bloque("GPU", Icons.Rounded.ViewInAr, "sis:gpu") {
            Text(s.gpu.ifEmpty { "Leyendo…" }, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
            Dato("OpenGL", s.gpuVersion.removePrefix("OpenGL ES ").ifEmpty { "—" })
            val u = s.usoGpu
            if (u != null) { Dato("Uso", "${u.toInt()} %"); Barra(u / 100f) } else Nota("Este equipo no deja ver el uso de la GPU sin root.")
        }
        Bloque("Memoria RAM", Icons.Rounded.DeveloperBoard, "sis:ram") {
            Row(verticalAlignment = Alignment.CenterVertically) { Numero("${(s.ram * 100).toInt()}", "%"); Spacer(Modifier.width(12.dp)); Grafica(s.hRam, Modifier.weight(1f).height(40.dp)) }
            Barra(s.ram); Dato("En uso", "${s.gb(s.ramUsada)} de ${s.gb(s.ramTotal)}"); Dato("Caché (se libera sola)", s.gb(s.cache))
            if (s.swapTotal > 0) Dato("Memoria extendida", "${s.gb(s.swapUsada)} de ${s.gb(s.swapTotal)}")
        }
        Bloque("Batería", Icons.Rounded.BatteryFull, "sis:bateria") {
            Row(verticalAlignment = Alignment.CenterVertically) { Numero("${s.bateria}", if (s.cargando) "% cargando" else "%"); Spacer(Modifier.weight(1f))
                if (s.temperatura > 1f) Numero("%.1f".format(s.temperatura), "°C", 22) }
            Barra(s.bateria / 100f, color = if (s.bateriaBaja) c.error else c.primary)
            if (s.corriente != 0) Dato(if (s.cargando) "Entrando" else "Gastando", "${kotlin.math.abs(s.corriente)} mA (${"%.1f".format(kotlin.math.abs(s.watts))} W)")
            if (s.voltaje > 0) Dato("Voltaje", "%.2f V".format(s.voltaje))
            Dato("Salud", s.salud); if (s.ciclos > 0) Dato("Ciclos de carga", "${s.ciclos}")
            Dato("Fuente", s.fuente); if (s.cargando && s.faltaCarga > 0) Dato("Llena en", s.duracion(s.faltaCarga))
            Boton("Uso por app") { irA(ctx, Intent.ACTION_POWER_USAGE_SUMMARY) }
        }
        Bloque("Salida", Icons.Rounded.Headphones, "sis:salida") { SalidaContenido() }
        Bloque("Red", Icons.Rounded.Wifi, "sis:red") {
            Row { Column(Modifier.weight(1f)) { Etiqueta("Bajada"); Text(s.velocidad(s.bajada), fontSize = 20.sp, fontWeight = FontWeight.SemiBold) }
                Column(Modifier.weight(1f)) { Etiqueta("Subida"); Text(s.velocidad(s.subida), fontSize = 20.sp, fontWeight = FontWeight.SemiBold) } }
            Grafica(s.hBajada, Modifier.fillMaxWidth().height(40.dp), 0f)
            Dato("Conexión", s.red); Dato("Desde que encendió", "↓ ${s.tamano(s.redTotal.first)}  ↑ ${s.tamano(s.redTotal.second)}")
        }
        Bloque("Almacenamiento", Icons.Rounded.Storage, "sis:almacen") {
            Numero("${(s.disco * 100).toInt()}", "%"); Barra(s.disco); Dato("Ocupado", "${s.gb(s.discoUsado)} de ${s.gb(s.discoTotal)}")
            Dato("Libre", s.gb(s.discoTotal - s.discoUsado)); Boton("Administrar") { irA(ctx, Settings.ACTION_INTERNAL_STORAGE_SETTINGS) }
        }
        Bloque("Procesos y apps", Icons.Rounded.Checklist, "sis:procesos") {
            if (!s.usoDado) {
                Nota("Para ver qué apps has usado hoy y cuánto tiempo, Android pide «Acceso a datos de uso».")
                Boton("Dar acceso", activo = true) { irA(ctx, Settings.ACTION_USAGE_ACCESS_SETTINGS) }
            } else ListaProcesos(12)
            Nota("Toca una app para detenerla o ver sus datos. Android no deja ver los procesos internos de las demás.")
        }
    }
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

@Composable
private fun ListaProcesos(n: Int) {
    val ctx = LocalContext.current
    val l = Sistema.procesos.take(n)
    Etiqueta("Tiempo de uso hoy")
    if (l.isEmpty()) Nota("Nada todavía.")
    l.forEach { p ->
        Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).clickable(enabled = p.paquete.contains('.')) { irA(ctx, Settings.ACTION_APPLICATION_DETAILS_SETTINGS, "package:${p.paquete}") }
            .padding(vertical = 3.dp), verticalAlignment = Alignment.CenterVertically) {
            val a = Apps.lista.find { it.paquete == p.paquete }
            if (a != null) Image(a.icono, null, Modifier.size(28.dp)) else Icon(Icons.Rounded.Settings, null, Modifier.size(28.dp).padding(4.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) {
                Row { Text(p.nombre, Modifier.weight(1f), fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis); Text(p.detalle, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant) }
                Spacer(Modifier.height(3.dp)); Barra(p.f, alto = 4.dp)
            }
        }
    }
}

// ---------- las mismas tarjetas, en chico, para inicio ----------
@Composable
private fun Mini(icono: ImageVector, titulo: String, numero: String, unidad: String, pie: String, abajo: @Composable ColumnScope.() -> Unit) =
    Column(Modifier.fillMaxSize().padding(horizontal = 14.dp, vertical = 10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) { Icon(icono, null, Modifier.size(16.dp), tint = MaterialTheme.colorScheme.primary); Spacer(Modifier.width(6.dp))
            Text(titulo, fontSize = 12.sp, maxLines = 1, color = MaterialTheme.colorScheme.onSurfaceVariant) }
        Numero(numero, unidad, 26)
        if (pie.isNotEmpty()) Text(pie, fontSize = 11.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Spacer(Modifier.height(4.dp)); abajo()
    }

@Composable
fun WidgetSistema(id: String) {
    val s = Sistema; val c = MaterialTheme.colorScheme; val ctx = LocalContext.current
    when (id) {
        "sis:resumen" -> Column(Modifier.fillMaxSize().padding(12.dp)) {
            Row(Modifier.weight(0.42f), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(34.dp).clip(RoundedCornerShape(11.dp)).background(c.primaryContainer), contentAlignment = Alignment.Center) { Icon(Icons.Rounded.PhoneAndroid, null, Modifier.size(20.dp), tint = c.onPrimaryContainer) }
                Spacer(Modifier.width(10.dp))
                Column { Text(s.modelo, fontSize = 15.sp, lineHeight = 17.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
                    Text("Android ${Build.VERSION.RELEASE} · encendido ${s.duracion(s.encendido)}", fontSize = 11.sp, lineHeight = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, color = c.onSurfaceVariant) }
            }
            Spacer(Modifier.height(8.dp))
            Row(Modifier.weight(0.58f), horizontalArrangement = Arrangement.spacedBy(7.dp)) {
                listOf(Triple("RAM", "${(s.ram * 100).toInt()}" to "%", s.ram), Triple("Espacio", "${(s.disco * 100).toInt()}" to "%", s.disco),
                    if (s.temperatura > 1f) Triple("Temp.", "${s.temperatura.toInt()}" to "°C", s.temperatura / 50f) else Triple("CPU", s.textoCpu to if (s.textoCpu == "—") "" else "%", s.ritmoCpu),
                    Triple("Batería", "${s.bateria}" to "%", s.bateria / 100f)).forEach { (n, v, f) ->
                    Column(Modifier.weight(1f).fillMaxHeight().clip(RoundedCornerShape(14.dp)).background(c.surfaceContainerHighest.copy(alpha = 0.55f)).padding(horizontal = 9.dp, vertical = 5.dp), verticalArrangement = Arrangement.SpaceBetween) {
                        Text(n, fontSize = 10.sp, lineHeight = 12.sp, maxLines = 1, color = c.onSurfaceVariant)
                        Row { Text(v.first, Modifier.alignByBaseline(), fontSize = 18.sp, lineHeight = 20.sp, fontWeight = FontWeight.SemiBold); Text(v.second, Modifier.alignByBaseline(), fontSize = 10.sp, color = c.onSurfaceVariant) }
                        Barra(f, alto = 4.dp, color = if ((n == "Batería" && s.bateriaBaja) || (n == "Temp." && s.caliente)) c.error else c.primary)
                    }
                }
            }
        }
        "sis:cpu" -> Mini(Icons.Rounded.Memory, "CPU", s.textoCpu, if (s.textoCpu == "—") "" else "%", s.pieCpu) { Grafica(s.hCpu, Modifier.fillMaxWidth().weight(1f)) }
        "sis:ram" -> Mini(Icons.Rounded.DeveloperBoard, "RAM", "${(s.ram * 100).toInt()}", "%", s.gb(s.ramUsada)) { Grafica(s.hRam, Modifier.fillMaxWidth().weight(1f)) }
        "sis:gpu" -> Mini(Icons.Rounded.ViewInAr, "GPU", s.usoGpu?.toInt()?.toString() ?: s.gpu.substringAfter(") ").take(14), if (s.usoGpu != null) "%" else "", if (s.usoGpu != null) s.gpu else "") { s.usoGpu?.let { Barra(it / 100f) } }
        "sis:bateria" -> Mini(Icons.Rounded.BatteryFull, "Batería", "${s.bateria}", "%", if (s.corriente != 0) "${s.corriente} mA" else s.fuente) { Barra(s.bateria / 100f, color = if (s.bateriaBaja) c.error else c.primary) }
        "sis:almacen" -> Mini(Icons.Rounded.Storage, "Espacio", "${(s.disco * 100).toInt()}", "%", "Libre ${s.gb(s.discoTotal - s.discoUsado)}") { Barra(s.disco) }
        "sis:red" -> Mini(Icons.Rounded.Wifi, s.red, s.velocidad(s.bajada).substringBefore(' '), s.velocidad(s.bajada).substringAfter(' '), "Subida ${s.velocidad(s.subida)}") { Grafica(s.hBajada, Modifier.fillMaxWidth().weight(1f), 0f) }
        "sis:salida" -> Row(Modifier.fillMaxSize().padding(horizontal = 14.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Rounded.Headphones, null, Modifier.size(20.dp), tint = c.primary); Spacer(Modifier.width(8.dp))
            Text(s.salida, Modifier.weight(1f), fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text("${(s.volumen * 100).toInt()} %", fontSize = 13.sp); Spacer(Modifier.width(8.dp)); Boton("Cambiar") { cambiarSalida(ctx) }
        }
        "sis:procesos" -> Column(Modifier.fillMaxSize().padding(horizontal = 14.dp, vertical = 10.dp), verticalArrangement = Arrangement.spacedBy(3.dp)) { ListaProcesos(4) }
    }
}
