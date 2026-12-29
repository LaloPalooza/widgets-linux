package mx.lalo.capa

import android.accessibilityservice.AccessibilityService
import android.content.Context
import android.hardware.camera2.CameraManager
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.VolumeUp
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Outline
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathOperation
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.zIndex
import kotlinx.coroutines.delay
import kotlin.math.roundToInt

/** Una herramienta del dock de la derecha. Las mismas claves se usan en lateral/qml/LateralState.qml. */
data class Herramienta(val id: String, val nombre: String, val icono: ImageVector, val directa: Boolean = false)

object Lateral {
    const val MAX = 6
    val TODAS = listOf(
        Herramienta("ram", "Memoria", Icons.Rounded.DeveloperBoard), Herramienta("bateria", "Batería", Icons.Rounded.BatteryFull),
        Herramienta("cpu", "Procesador", Icons.Rounded.Memory), Herramienta("disco", "Espacio", Icons.Rounded.Storage),
        Herramienta("volumen", "Volumen", Icons.AutoMirrored.Rounded.VolumeUp), Herramienta("foco", "Foco", Icons.Rounded.Timer),
        Herramienta("pendientes", "Pendientes", Icons.Rounded.Checklist), Herramienta("musica", "Música", Icons.Rounded.MusicNote),
        Herramienta("red", "Red", Icons.Rounded.Wifi),
        Herramienta("recientes", "Recientes", Icons.Rounded.ViewCarousel, true), Herramienta("buscar", "Buscar", Icons.Rounded.Search, true),
        Herramienta("linterna", "Linterna", Icons.Rounded.FlashlightOn, true), Herramienta("captura", "Captura", Icons.Rounded.Screenshot, true),
        Herramienta("noticias", "Noticias", Icons.Rounded.Newspaper, true), Herramienta("fotos", "Fotos", Icons.Rounded.PhotoLibrary, true),
        Herramienta("bloquear", "Bloquear", Icons.Rounded.Lock, true),
    )
    val puestas get() = Ajustes.lateral.split("|").mapNotNull { k -> TODAS.find { it.id == k } }
    fun guardar(l: List<String>) { Ajustes.lateral = l.joinToString("|") }
    fun alternar(id: String) { val l = puestas.map { it.id }
        if (id in l) guardar(l - id) else if (l.size < MAX) guardar(l + id) else Escritorio.avisar("Caben $MAX: quita una para poner otra") }

    var abierta by mutableStateOf("")
    var fija by mutableStateOf(false)
    var linterna by mutableStateOf(false)
    fun alternarLinterna(ctx: Context) = try {
        val cm = ctx.getSystemService(CameraManager::class.java)
        val id = cm.cameraIdList.first { cm.getCameraCharacteristics(it).get(android.hardware.camera2.CameraCharacteristics.FLASH_INFO_AVAILABLE) == true }
        cm.setTorchMode(id, !linterna); linterna = !linterna
    } catch (_: Exception) { Escritorio.avisar("No pude usar la linterna") }
}

/** Silueta líquida pegada a la orilla derecha; la lengua (y, alto) sale hacia la izquierda y se une con curvas. Medidas en px. */
class FormaLateral(private val dock: Float, private val lenguaY: Float = 0f, private val lenguaAlto: Float = 0f, private val sale: Float = 0f, private val curva: Float, private val radio: Float) : Shape {
    override fun createOutline(size: Size, layoutDirection: LayoutDirection, density: Density): Outline {
        val w = size.width; val h = size.height; val c = curva; val x = w - dock; val r = minOf(radio, dock / 2)
        val p = Path().apply {                      // cuerpo: cóncavo donde toca la orilla
            moveTo(w, 0f); quadraticTo(w, c, w - c, c); lineTo(x + r, c); quadraticTo(x, c, x, c + r)
            lineTo(x, h - c - r); quadraticTo(x, h - c, x + r, h - c); lineTo(w - c, h - c); quadraticTo(w, h - c, w, h); close()
        }
        if (sale > 1f && lenguaAlto > 1f) {
            val iz = x - sale; val y0 = lenguaY; val y1 = lenguaY + lenguaAlto; val rr = minOf(radio, sale / 2, lenguaAlto / 2); val k = minOf(c, sale / 2)
            val t = Path().apply {
                moveTo(x + 1, (y0 - k).coerceAtLeast(c + r)); quadraticTo(x, y0, x - k, y0); lineTo(iz + rr, y0); quadraticTo(iz, y0, iz, y0 + rr)
                lineTo(iz, y1 - rr); quadraticTo(iz, y1, iz + rr, y1); lineTo(x - k, y1); quadraticTo(x, y1, x + 1, (y1 + k).coerceAtMost(h - c - r)); close()
            }
            return Outline.Generic(Path().apply { op(p, t, PathOperation.Union) })
        }
        return Outline.Generic(p)
    }
}

@Composable
private fun aroDe(id: String): Triple<Float?, String, Boolean> {      // anillo, lo que dice abajo, aviso
    val s = Sistema; val d = AxoDatos.datos
    return when (id) {
        "ram" -> Triple(s.ram, "${(s.ram * 100).toInt()}%", s.ram > 0.92f)
        "bateria" -> Triple(s.bateria / 100f, "${s.bateria}%", s.bateriaBaja)
        "cpu" -> Triple(s.ritmoCpu, if (s.nucleos.isEmpty()) "—" else "${s.textoCpu}%", false)
        "disco" -> Triple(s.disco, "${(s.disco * 100).toInt()}%", s.disco > 0.92f)
        "volumen" -> Triple(s.volumen, "${(s.volumen * 100).toInt()}%", false)
        "foco" -> { val f = d.foco; val t = Axo.reloj / 1000
            if (f == null) Triple(0f, "Foco", false) else { val q = (f.fin - (f.pausado ?: t)).coerceAtLeast(0); Triple(1f - q.toFloat() / (f.minutos * 60).coerceAtLeast(1), "%d:%02d".format(q / 60, q % 60), false) } }
        "pendientes" -> { val n = d.pendientes.size; val h = d.pendientes.count { it.hecho }; Triple(if (n == 0) 0f else h.toFloat() / n, "$h/$n", false) }
        "musica" -> Triple(if (Musica.duracion > 0) { @Suppress("UNUSED_EXPRESSION") Axo.reloj; Musica.posicionAhora().toFloat() / Musica.duracion } else 0f, if (Musica.sonando) "Suena" else "Pausa", false)
        "red" -> Triple(null, s.red.substringBefore(' '), false)
        else -> Triple(null, "", false)
    }
}

/** Dock de la derecha: toca una herramienta y su detalle sale como una lengua líquida; el engrane cambia y ordena. */
@Composable
fun DockLateral(abrir: (String) -> Unit, modifier: Modifier = Modifier) {
    val ctx = LocalContext.current; val c = MaterialTheme.colorScheme; val d = LocalDensity.current
    val l = Lateral.puestas; val sel = Lateral.abierta; val k = l.indexOfFirst { it.id == sel }
    var ultimo by remember { mutableStateOf("") }; if (k >= 0) ultimo = sel
    val sale = remember { Animatable(0f) }; val y = remember { Animatable(0f) }
    val dock = 54.dp; val paso = 58.dp; val curva = 16.dp; val ancho = 206.dp; val alto = 132.dp
    val total = paso * l.size + curva * 2 + 12.dp
    val metaY = ((curva + 6.dp + paso * k.coerceAtLeast(0) + paso / 2) - alto / 2).coerceIn(curva + 14.dp, maxOf(curva + 14.dp, total - alto - curva - 14.dp))
    LaunchedEffect(k >= 0) { if (Ajustes.optimizado) sale.animateTo(if (k >= 0) 1f else 0f, tween(110)) else sale.animateTo(if (k >= 0) 1f else 0f, spring(0.72f, 330f)) }
    LaunchedEffect(k) { if (k >= 0) { if (sale.value < 0.1f || Ajustes.optimizado) y.snapTo(metaY.value) else y.animateTo(metaY.value, spring(0.75f, Spring.StiffnessMediumLow)) } }
    LaunchedEffect(sel) { if (sel in listOf("volumen", "red", "cpu", "ram")) while (true) { Sistema.muestrear(ctx, false); delay(2500) } }
    Column(modifier, horizontalAlignment = Alignment.End) {
        if (l.isNotEmpty()) Box(Modifier.width(dock + ancho).height(maxOf(total, alto + curva * 2 + 28.dp)), contentAlignment = Alignment.TopEnd) {
            val f = with(d) { FormaLateral(dock.toPx(), y.value.dp.toPx(), alto.toPx(), ancho.toPx() * sale.value.coerceIn(0f, 1f), curva.toPx(), 24.dp.toPx()) }
            Box(Modifier.fillMaxSize().vidrio(f, borde = false))
            if (sale.value > 0.05f) Box(Modifier.align(Alignment.TopStart).padding(top = y.value.coerceAtLeast(0f).dp).size(ancho, alto).graphicsLayer { alpha = ((sale.value - 0.4f) * 1.8f).coerceIn(0f, 1f) }
                .pointerInput(Unit) { detectTapGestures { } }.padding(start = 16.dp, end = 10.dp, top = 12.dp, bottom = 12.dp)) { Detalle(ultimo, abrir) }
            Column(Modifier.width(dock).padding(top = curva + 6.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                l.forEach { h -> val (a, t, aviso) = aroDe(h.id); val act = sel == h.id || (h.id == "linterna" && Lateral.linterna)
                    Column(Modifier.height(paso).fillMaxWidth().clickable(remember { MutableInteractionSource() }, null) {
                        when (h.id) {
                            "recientes" -> abrir("recientes"); "buscar" -> abrir("menu"); "noticias", "fotos" -> abrir(h.id); "linterna" -> Lateral.alternarLinterna(ctx)
                            "captura" -> Atajos.hacer(ctx, AccessibilityService.GLOBAL_ACTION_TAKE_SCREENSHOT, 28); "bloquear" -> Atajos.hacer(ctx, AccessibilityService.GLOBAL_ACTION_LOCK_SCREEN, 28)
                            else -> { Lateral.abierta = if (sel == h.id) "" else h.id; Lateral.fija = false }
                        } }, horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                        Aro(a, if (aviso) c.error else c.primary, Modifier.size(36.dp).then(if (act) Modifier.clip(CircleShape).background(c.primary.copy(alpha = 0.22f)) else Modifier)) {
                            Icon(if (h.id == "musica" && Musica.sonando) Icons.Rounded.GraphicEq else h.icono, h.nombre, Modifier.size(17.dp), tint = if (act) c.primary else c.onSurface) }
                        if (t.isNotEmpty()) Text(t, Modifier.padding(top = 2.dp), fontSize = 10.sp, lineHeight = 12.sp, color = if (aviso) c.error else c.onSurfaceVariant, maxLines = 1)
                    } }
            }
        }
        Box(Modifier.padding(top = 4.dp, end = 8.dp).size(38.dp).vidrio(CircleShape, borde = false).clickable { Lateral.abierta = ""; abrir("lateral") }, contentAlignment = Alignment.Center) { Icon(Icons.Rounded.Tune, "Cambiar herramientas", Modifier.size(18.dp), tint = c.onSurface) }
    }
}

@Composable
private fun RowScope.Par(n: String, v: String) = Column(Modifier.weight(1f)) {
    Text(n, fontSize = 11.sp, lineHeight = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1); Text(v, fontSize = 15.sp, lineHeight = 19.sp, maxLines = 1, overflow = TextOverflow.Ellipsis) }

@Composable
private fun Detalle(id: String, abrir: (String) -> Unit) {
    val s = Sistema; val c = MaterialTheme.colorScheme; val ctx = LocalContext.current; val h = Lateral.TODAS.find { it.id == id } ?: return
    val cierra = { Lateral.abierta = ""; Lateral.fija = false }
    Column(Modifier.fillMaxSize()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(h.nombre, Modifier.weight(1f), fontSize = 14.sp, maxLines = 1)
            BotonIcono(Icons.Rounded.PushPin, if (Lateral.fija) "Soltar" else "Dejar abierto", tam = 28.dp, tinte = if (Lateral.fija) c.primary else c.onSurfaceVariant.copy(alpha = 0.6f)) { Lateral.fija = !Lateral.fija }
        }
        Spacer(Modifier.height(4.dp))
        val abajo = Modifier.fillMaxWidth().weight(1f).padding(top = 8.dp)
        when (id) {
            "ram" -> { Row { Par("En uso", s.gb(s.ramUsada)); Par("Libre", s.gb(s.ramTotal - s.ramUsada)) }; Linea(s.hRam, abajo) }
            "cpu" -> { Row { Par("Velocidad", if (s.nucleos.isEmpty()) "—" else "${s.textoCpu} %"); Par("Temperatura", s.termico.ifEmpty { "—" }) }; Palitos(s.nucleos.map { it.f }, abajo) }
            "disco" -> { Row { Par("Ocupado", s.gb(s.discoUsado)); Par("Libre", s.gb(s.discoTotal - s.discoUsado)) }; Box(abajo, contentAlignment = Alignment.Center) { Barra(s.disco) } }
            "bateria" -> { Row { Par(if (s.cargando) "Entrando" else "Gastando", if (s.corriente != 0) "${kotlin.math.abs(s.corriente)} mA" else "—"); Par("Temperatura", if (s.temperatura > 1f) "%.1f °C".format(s.temperatura) else "—") }
                Row(abajo, verticalAlignment = Alignment.CenterVertically) { Boton("Uso por app") { irA(ctx, android.content.Intent.ACTION_POWER_USAGE_SUMMARY) } } }
            "red" -> { Row { Par("Bajada", s.velocidad(s.bajada)); Par("Subida", s.velocidad(s.subida)) }; Linea(s.hBajada, abajo, 0f) }
            "volumen" -> { Row { Par("Suena en", s.salida); Par("Nivel", "${(s.volumen * 100).toInt()} %") }; Box(abajo, contentAlignment = Alignment.Center) { Slider(s.volumen, { s.ponerVolumen(ctx, it) }) } }
            "foco" -> { val f = AxoDatos.datos.foco
                Row { Par("Ahora", if (f == null) "Sin foco" else if (f.etiqueta == "descanso") "Descanso" else f.etiqueta.ifEmpty { "En foco" }); Par("Hoy", "${AxoDatos.datos.focos[AxoDatos.hoy()] ?: 0} min") }
                Row(abajo, verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    if (f == null) { Boton("25 min", activo = true) { AxoDatos.foco(25) }; Boton("50 min") { AxoDatos.foco(50) } } else { Boton(if (f.pausado != null) "Seguir" else "Pausa", activo = true) { if (f.pausado != null) AxoDatos.focoSeguir() else AxoDatos.focoPausa() }; Boton("Cortar") { AxoDatos.focoCortar() } } } }
            "pendientes" -> { val p = AxoDatos.datos.pendientes.filter { !it.hecho }
                if (p.isEmpty()) Text("Nada pendiente", fontSize = 13.sp, color = c.onSurfaceVariant) else p.take(2).forEach { Text("· ${it.texto}", fontSize = 13.sp, lineHeight = 18.sp, maxLines = 1, overflow = TextOverflow.Ellipsis) }
                Row(abajo, verticalAlignment = Alignment.CenterVertically) { Boton("Abrir") { cierra(); abrir("axo") } } }
            "musica" -> { Text(Musica.titulo.ifEmpty { "Nada sonando" }, fontSize = 14.sp, lineHeight = 17.sp, maxLines = 1, overflow = TextOverflow.Ellipsis); Text(Musica.artista, fontSize = 12.sp, lineHeight = 15.sp, color = c.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
                Row(abajo, verticalAlignment = Alignment.CenterVertically) { BotonIcono(Icons.Rounded.SkipPrevious, "Anterior", tam = 36.dp) { Musica.anterior() }; BotonIcono(if (Musica.sonando) Icons.Rounded.Pause else Icons.Rounded.PlayArrow, "Reproducir", tam = 38.dp, relleno = true) { Musica.tocar() }
                    BotonIcono(Icons.Rounded.SkipNext, "Siguiente", tam = 36.dp) { Musica.siguiente() }; Spacer(Modifier.weight(1f)); BotonIcono(Icons.Rounded.OpenInFull, "Abrir música", tam = 32.dp) { cierra(); abrir("musica") } } }
        }
    }
}

/** Elegir y ordenar: arriba las puestas (arrastra desde las rayitas), abajo las que puedes agregar. */
@Composable
fun PanelLateral(cerrar: () -> Unit) {
    val c = MaterialTheme.colorScheme; val d = LocalDensity.current; val alto = 50.dp; val altoPx = with(d) { alto.toPx() }
    val puestas = Lateral.puestas; var llevo by remember { mutableStateOf("") }; var dy by remember { mutableFloatStateOf(0f) }
    Column(Modifier.fillMaxWidth().padding(start = 18.dp, end = 14.dp, top = 14.dp, bottom = 16.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text("Herramientas", fontSize = 20.sp); Text("${puestas.size} de ${Lateral.MAX} en el dock", fontSize = 12.sp, color = c.onSurfaceVariant) }
            BotonIcono(Icons.Rounded.Close, "Cerrar", tam = 36.dp, onClick = cerrar) }
        Column(Modifier.padding(top = 10.dp).weight(1f, false).verticalScroll(rememberScrollState())) {
            puestas.forEach { h -> key(h.id) { Row(Modifier.zIndex(if (llevo == h.id) 1f else 0f).graphicsLayer { translationY = if (llevo == h.id) dy else 0f }.fillMaxWidth().height(alto).clip(RoundedCornerShape(16.dp)).background(if (llevo == h.id) c.surfaceContainerHighest else c.onSurface.copy(alpha = 0f)), verticalAlignment = Alignment.CenterVertically) {
                Icon(Icons.Rounded.DragHandle, "Mover ${h.nombre}", Modifier.size(44.dp).pointerInput(h.id) {
                    detectDragGestures(onDragStart = { llevo = h.id; dy = 0f }, onDragEnd = { llevo = "" }, onDragCancel = { llevo = "" }) { ch, m -> ch.consume(); dy += m.y
                        val l = Lateral.puestas.map { it.id }; val i = l.indexOf(h.id); val n = (i + (dy / altoPx).roundToInt()).coerceIn(0, l.size - 1)
                        if (n != i) { dy -= (n - i) * altoPx; Lateral.guardar(Rejilla.mover(l, h.id, n)) } } }.padding(11.dp), tint = c.onSurfaceVariant)
                Icon(h.icono, null, Modifier.size(20.dp), tint = c.primary); Spacer(Modifier.width(12.dp)); Text(h.nombre, Modifier.weight(1f), fontSize = 14.sp)
                BotonIcono(Icons.Rounded.Remove, "Quitar ${h.nombre}", tam = 40.dp) { Lateral.alternar(h.id) } } } }
            Text("Para agregar", Modifier.padding(top = 12.dp, bottom = 4.dp), fontSize = 12.sp, color = c.onSurfaceVariant)
            Lateral.TODAS.filter { it !in puestas }.forEach { h -> Row(Modifier.fillMaxWidth().height(46.dp).clip(RoundedCornerShape(16.dp)).clickable { Lateral.alternar(h.id) }.padding(start = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                Icon(h.icono, null, Modifier.size(20.dp), tint = c.onSurfaceVariant); Spacer(Modifier.width(12.dp)); Text(h.nombre, Modifier.weight(1f), fontSize = 14.sp, color = c.onSurfaceVariant); Icon(Icons.Rounded.Add, "Agregar", Modifier.padding(11.dp).size(18.dp), tint = c.primary) } }
            Interruptor("Mostrar el dock", Ajustes.lateralVer) { Ajustes.lateralVer = it; if (!it) cerrar() }
        }
    }
}
