package mx.lalo.capa

import android.content.Intent
import android.provider.AlarmClock
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.scrollBy
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.PagerState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.Checkbox
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.boundsInRoot
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.zIndex
import kotlinx.coroutines.delay
import java.time.LocalDate
import java.time.LocalDateTime

private val SOMBRA = Shadow(Color.Black.copy(alpha = 0.65f), Offset(0f, 2f), 8f)
private val MESES = listOf("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre")
private val DIAS = listOf("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")

data class Arrastre(val cosa: Cosa, val pos: Offset, val agarre: Pair<Int, Int> = 0 to 0)

/** Lo que comparten el gesto, la rejilla y el dock. La página 0 es Sistema; la 1 es la primera de inicio. */
class EstadoInicio(val pager: PagerState) {
    var rejilla by mutableStateOf(Rect.Zero)
    var dock by mutableStateOf(Rect.Zero)
    var arrastre by mutableStateOf<Arrastre?>(null)
    var menuDe by mutableStateOf<Pair<Long, Offset>?>(null)
    val pagina get() = pager.currentPage - 1
    /** Cómo quedaría si sueltas ahora: las demás se van recorriendo mientras arrastras o estiras. */
    var previa by mutableStateOf<Estado?>(null)
    val vista get() = previa ?: Escritorio.estado
    /** Modo acomodar: se arrastra con solo pasar el dedo, sin mantener presionado. */
    var acomodar by mutableStateOf(false)
    var estirando by mutableStateOf(false)
    /** Al sacar una app de su carpeta arrastrándola: el escritorio ya sin ella adentro. */
    var base by mutableStateOf<Estado?>(null)
    fun lugar(c: Cosa): Rect {
        val i = vista.dock.indexOfFirst { it.id == c.id }
        if (i >= 0) { val an = dock.width / vista.dock.size; return Rect(dock.left + i * an, dock.top, dock.left + (i + 1) * an, dock.bottom) }
        val an = rejilla.width / Rejilla.COLS; val al = rejilla.height / Rejilla.FILAS
        return Rect(rejilla.left + c.x * an, rejilla.top + c.y * al, rejilla.left + (c.x + c.w) * an, rejilla.top + (c.y + c.h) * al)
    }

    fun celda(p: Offset) = ((p.x - rejilla.left) / (rejilla.width / Rejilla.COLS)).toInt().coerceIn(0, Rejilla.COLS - 1) to
        ((p.y - rejilla.top) / (rejilla.height / Rejilla.FILAS)).toInt().coerceIn(0, Rejilla.FILAS - 1)
    fun lugarDock(p: Offset, n: Int) = ((p.x - dock.left) / (dock.width / n.coerceAtLeast(1))).toInt().coerceIn(0, (n - 1).coerceAtLeast(0))

    fun cosaEn(p: Offset): Cosa? {
        val e = Escritorio.estado
        if (dock.contains(p)) return e.dock.getOrNull(lugarDock(p, e.dock.size))
        if (!rejilla.contains(p) || pagina < 0) return null
        val (x, y) = celda(p); return e.paginas.getOrNull(pagina)?.find { it.cubre(x, y) }
    }

    /** Resultado de soltar en ese punto (null = no se puede) y si ahí se juntarían en carpeta. Lo usan la vista previa y el soltar. */
    fun resultado(a: Arrastre): Pair<Estado?, Boolean> {
        val e = base ?: Escritorio.estado; val p = a.pos
        if (dock.inflate(24f).contains(p) || (p.y > dock.top && dock.height > 0)) {
            val f = ((p.x - dock.left) / dock.width).coerceIn(0f, 0.999f)
            val k = f * e.dock.size; val encima = e.dock.getOrNull(k.toInt())
            if (a.cosa.esApp && encima?.esCarpeta == true && encima.id != a.cosa.id && k % 1f in 0.25f..0.75f) return Rejilla.soltarEnDock(e, a.cosa, k.toInt(), true) to true
            val n = e.dock.count { it.id != a.cosa.id }
            return Rejilla.soltarEnDock(e, a.cosa, (f * minOf(n + 1, Rejilla.DOCK)).toInt(), false) to false
        }
        if (pagina < 0) return null to false
        val (x, y) = celda(p); val an = rejilla.width / Rejilla.COLS; val fx = (p.x - rejilla.left - x * an) / an
        val encima = e.paginas.getOrNull(pagina)?.find { it.id != a.cosa.id && it.cubre(x, y) }
        val junta = a.cosa.esApp && encima != null && !encima.esWidget && fx in 0.22f..0.78f
        val nombre = if (junta && encima!!.esApp) Escritorio.nombreCarpeta(encima.clave, a.cosa.clave) else "Carpeta"
        return Rejilla.soltar(e, a.cosa, pagina, x - a.agarre.first, y - a.agarre.second, nombre, junta) to junta
    }

    fun soltar(a: Arrastre) {
        previa = null
        val b = base
        if (a.pos.y < rejilla.top - 6) { base = null; if (b != null) Escritorio.poner(Escritorio.limpiar(b), "Quitado de la carpeta (la app sigue instalada)", true) else Escritorio.quitar(a.cosa); return }
        val nuevo = resultado(a).first
        base = null
        if (nuevo == null) Escritorio.avisar(if (a.pos.y > dock.top && a.cosa.esWidget) "Los widgets no caben en la barra de abajo" else "Aquí ya no cabe")
        else if (nuevo != Escritorio.estado) Escritorio.poner(Escritorio.limpiar(nuevo))
    }
}

/** Mantener presionado: si mueves, arrastras; si sueltas, sale su menú; en un hueco, las opciones de inicio. En modo acomodar no hay espera. */
fun Modifier.gestosDeInicio(st: EstadoInicio, activo: () -> Boolean, vibrar: () -> Unit, enVacio: () -> Unit) = pointerInput(st) {
    awaitEachGesture {
        val abajo = awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
        if (!activo() || !(st.rejilla.contains(abajo.position) || st.dock.contains(abajo.position)) || (st.pagina < 0 && !st.dock.contains(abajo.position))) return@awaitEachGesture
        if (st.acomodar && st.cosaEn(abajo.position) == null) return@awaitEachGesture
        var tarde: androidx.compose.ui.input.pointer.PointerInputChange? = null
        val soltoAntes = if (st.acomodar) null else withTimeoutOrNull(300L) {
            while (true) {
                val ev = awaitPointerEvent(PointerEventPass.Initial)
                // con el celular atorado los eventos llegan tarde y juntos: cuenta la hora en que tocaste, no la de llegada
                if (ev.changes.size == 1 && ev.changes[0].uptimeMillis - abajo.uptimeMillis >= 300L) { tarde = ev.changes[0]; tarde!!.consume(); return@withTimeoutOrNull null }
                if (ev.changes.size > 1 || ev.changes.none { it.pressed } || ev.changes.any { (it.position - abajo.position).getDistance() > viewConfiguration.touchSlop }) break
            }
            true
        }
        if (soltoAntes != null) return@awaitEachGesture
        if (!st.acomodar) vibrar()
        val cosa = st.cosaEn(abajo.position)
        var movio = false; var pos = abajo.position
        val agarre = if (cosa != null && cosa.esWidget) st.celda(abajo.position).let { (it.first - cosa.x) to (it.second - cosa.y) } else 0 to 0
        while (tarde?.pressed != false) {
            val ev = awaitPointerEvent(PointerEventPass.Initial)
            ev.changes.forEach { it.consume() }          // ni el pager ni el icono reciben el resto del gesto
            val ch = ev.changes.firstOrNull { it.id == abajo.id } ?: break
            pos = ch.position
            if (!movio && (pos - abajo.position).getDistance() > viewConfiguration.touchSlop) movio = true
            if (movio && cosa != null) st.arrastre = Arrastre(cosa, pos, agarre)
            if (!ch.pressed) break
        }
        val a = st.arrastre; st.arrastre = null
        when { a != null -> st.soltar(a); movio -> {}; cosa != null -> st.menuDe = cosa.id to pos; else -> enVacio() }
    }
}

/** Fecha a la izquierda y lo siguiente a la derecha, con Axo en medio (la hora ya está en la barra de Android). */
@Composable
fun Franja(modifier: Modifier, hueco: Dp, alAxo: () -> Unit) {
    val ctx = LocalContext.current
    @Suppress("UNUSED_VARIABLE") val t = Axo.reloj
    val n = LocalDateTime.now()
    val claro = Color.White; val est = TextStyle(shadow = SOMBRA)
    val toque = remember { MutableInteractionSource() }
    Row(modifier.fillMaxWidth().padding(horizontal = 18.dp), verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f).clickable(toque, null) {
            if (Ajustes.ocultarBarraAndroid) irA(ctx, AlarmClock.ACTION_SHOW_ALARMS) else irA(ctx, Intent.ACTION_VIEW, "content://com.android.calendar/time/${System.currentTimeMillis()}") }) {
            Text(if (Ajustes.ocultarBarraAndroid) hora(n) else DIAS[n.dayOfWeek.value - 1], color = claro, style = est, fontSize = 23.sp, fontWeight = FontWeight.SemiBold, maxLines = 1)
            Text((if (Ajustes.ocultarBarraAndroid) DIAS[n.dayOfWeek.value - 1].take(3) + " " else "") + "${n.dayOfMonth} de ${MESES[n.monthValue - 1]}", color = claro.copy(alpha = 0.92f), style = est, fontSize = 13.sp, maxLines = 1)
        }
        Spacer(Modifier.width(hueco))
        val d = AxoDatos.datos; val pend = d.pendientes.filter { !it.hecho }; val rec = d.recordatorios.minByOrNull { it.cuando }
        Column(Modifier.weight(1f).clickable(remember { MutableInteractionSource() }, null, onClick = alAxo), horizontalAlignment = Alignment.End) {
            Text(rec?.let { Entender.fechaBonita(it.cuando) } ?: if (pend.isEmpty()) "Al día" else "${pend.size} pendiente${if (pend.size > 1) "s" else ""}",
                color = claro, style = est, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(rec?.texto ?: pend.firstOrNull()?.texto ?: "Nada pendiente", color = claro.copy(alpha = 0.92f), style = est, fontSize = 13.sp, maxLines = 2, lineHeight = 16.sp, textAlign = TextAlign.End, overflow = TextOverflow.Ellipsis)
        }
    }
}

fun hora(n: LocalDateTime) = if (Ajustes.formato24) "%02d:%02d".format(n.hour, n.minute) else "%d:%02d %s".format((n.hour + 11) % 12 + 1, n.minute, if (n.hour < 12) "a. m." else "p. m.")

@Composable
fun Paginas(st: EstadoInicio, arriba: Dp, derecha: Dp, activo: Boolean, abrirCarpeta: (Long) -> Unit, abrir: (String) -> Unit, modifier: Modifier) {
    val e = st.vista
    val d = LocalDensity.current
    HorizontalPager(st.pager, modifier.onGloballyPositioned { val r = it.boundsInRoot(); with(d) {
        st.rejilla = Rect(r.left + 8.dp.toPx(), r.top + arriba.toPx(), r.right - (8.dp + derecha).toPx(), r.bottom) } },
        beyondViewportPageCount = 1, userScrollEnabled = activo && st.arrastre == null, key = { it }) { p ->
        if (p == 0) PaginaSistema(Modifier.fillMaxSize())
        else BoxWithConstraints(Modifier.fillMaxSize().padding(start = 8.dp, end = 8.dp + derecha, top = arriba)) {
            val cw = maxWidth / Rejilla.COLS; val ch = maxHeight / Rejilla.FILAS
            val a = st.arrastre
            // dónde va a caer
            if (a != null && st.previa == null && st.pagina == p - 1 && st.rejilla.contains(a.pos)) {
                val (x, y) = st.celda(a.pos)
                // si se va a juntar, se ilumina entera la carpeta o app que la recibe
                val r = if (st.resultado(a).second) e.paginas.getOrNull(p - 1)?.find { it.id != a.cosa.id && it.cubre(x, y) } else null
                val q = r ?: a.cosa.copy(x = (x - a.agarre.first).coerceIn(0, Rejilla.COLS - a.cosa.w), y = (y - a.agarre.second).coerceIn(0, Rejilla.FILAS - a.cosa.h))
                Box(Modifier.offset(cw * q.x, ch * q.y).size(cw * q.w, ch * q.h).padding(1.dp).clip(RoundedCornerShape(24.dp)).background(Color.White.copy(alpha = if (r != null) 0.38f else 0.18f)).border(2.dp, Color.White.copy(alpha = if (r != null) 0.95f else 0.5f), RoundedCornerShape(24.dp)))
            }
            e.paginas.getOrNull(p - 1)?.forEach { c -> key(c.id) {
                val res = spring<Dp>(0.78f, 420f)
                val x by animateDpAsState(cw * c.x, res, label = "x"); val y by animateDpAsState(ch * c.y, res, label = "y")
                val w by animateDpAsState(cw * c.w, res, label = "w"); val h by animateDpAsState(ch * c.h, res, label = "h")
                Box(Modifier.offset(x, y).size(w.coerceAtLeast(1.dp), h.coerceAtLeast(1.dp)).tiembla(st.acomodar, c.id).graphicsLayer { alpha = if (a?.cosa?.id == c.id) 0.25f else 1f }) {
                    // los widgets de otras apps se redibujan con cada tamaño: se les da el final
                    if (c.tipo == "android") VistaCosa(c, cw * c.w, ch * c.h, true, abrirCarpeta, abrir) else VistaCosa(c, w, h, true, abrirCarpeta, abrir)
                }
            } }
        }
    }
}

/** Dibuja lo que sea: app, carpeta o widget. */
@Composable
fun VistaCosa(c: Cosa, ancho: Dp, alto: Dp, conNombre: Boolean, abrirCarpeta: (Long) -> Unit, abrir: (String) -> Unit) {
    val ctx = LocalContext.current
    val grande = conNombre && (c.w > 1 || c.h > 1)
    val icono = minOf(if (grande) 150.dp else 58.dp, ancho - 14.dp, alto - if (conNombre) 24.dp else 4.dp).coerceAtLeast(8.dp)
    when {
        c.esCarpeta && grande -> CarpetaGrande(c, ancho, alto, abrirCarpeta)
        c.esApp || c.esCarpeta -> {
            val app = Apps.de(c.clave)
            if (c.esApp && app == null) return
            Column(Modifier.fillMaxSize().clip(RoundedCornerShape(18.dp)).clickable { if (app != null) Apps.abrir(ctx, app) else abrirCarpeta(c.id) },
                horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                val n = if (c.esApp) Globitos.cuenta[app!!.paquete] ?: 0 else c.apps.map { it.substringBefore('/') }.distinct().sumOf { Globitos.cuenta[it] ?: 0 }
                Box {
                    if (app != null) Image(if (grande) remember(app) { Apps.iconoGrande(ctx, app, 420) } else app.icono, app.nombre, Modifier.size(icono)) else Carpetita(c, icono)
                    if (n > 0) Globito(n, Modifier.align(Alignment.TopEnd).offset(5.dp, (-4).dp))
                }
                if (conNombre) Text(app?.nombre ?: c.nombre, Modifier.padding(top = 3.dp, start = 2.dp, end = 2.dp), color = Color.White, style = TextStyle(shadow = SOMBRA),
                    fontSize = 11.5.sp, lineHeight = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, textAlign = TextAlign.Center)
            }
        }
        c.tipo == "android" -> Box(Modifier.fillMaxSize().padding(4.dp).clip(RoundedCornerShape(24.dp))) { VistaWidget(c.clave.toIntOrNull() ?: -1, (ancho - 8.dp).value.toInt(), (alto - 8.dp).value.toInt()) }
        else -> Box(Modifier.fillMaxSize().padding(4.dp).vidrio(RoundedCornerShape(24.dp)).clickable {
            when { c.clave.startsWith("sis:") -> abrir("sistema"); c.clave == "musica" -> abrir("musica"); c.clave == "axo" -> abrir("axo"); c.clave == "fotos" -> abrir("fotos"); c.clave == "noticias" -> abrir("noticias") } }) {
            when { c.clave.startsWith("sis:") -> WidgetSistema(c.clave); c.clave == "calendario" -> WidgetCalendario(); c.clave == "musica" -> WidgetMusica(); c.clave == "axo" -> WidgetAxo(); c.clave == "fotos" -> WidgetFotos(); c.clave == "noticias" -> WidgetNoticias() }
        }
    }
}

/** Carpeta estirada: sus apps se abren directo; si no caben todas, el último lugar abre la carpeta completa. */
@Composable
private fun CarpetaGrande(c: Cosa, ancho: Dp, alto: Dp, abrirCarpeta: (Long) -> Unit) {
    val ctx = LocalContext.current; val forma = RoundedCornerShape(24.dp)
    val col = MaterialTheme.colorScheme
    val apps = c.apps.mapNotNull { Apps.de(it) }
    val aw = ancho - 24.dp; val ah = alto - 36.dp
    val cols = (aw / 42.dp).toInt().coerceAtLeast(1); val filas = (ah / 36.dp).toInt().coerceAtLeast(1)
    val icono = minOf(44.dp, aw / cols - 5.dp, ah / filas - 3.dp).coerceAtLeast(12.dp)
    val lugares = cols * filas; val sobran = apps.size > lugares
    Column(Modifier.fillMaxSize().padding(horizontal = 5.dp, vertical = 3.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Column(Modifier.weight(1f).fillMaxWidth().clip(forma).background(col.surfaceContainerHigh.copy(alpha = 0.55f)).border(1.dp, Color.White.copy(alpha = 0.14f), forma)
            .clickable { abrirCarpeta(c.id) }.padding(7.dp)) {
            for (f in 0 until filas) Row(Modifier.fillMaxWidth().weight(1f)) { for (k in 0 until cols) {
                val i = f * cols + k
                Box(Modifier.weight(1f).fillMaxHeight(), contentAlignment = Alignment.Center) {
                    if (sobran && i == lugares - 1) Column(Modifier.size(icono), verticalArrangement = Arrangement.SpaceEvenly) {
                        for (m in 0..1) Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) { for (q in 0..1) apps.getOrNull(i + m * 2 + q).let { a -> if (a != null) Image(a.icono, null, Modifier.size(icono * 0.43f)) else Spacer(Modifier.size(icono * 0.43f)) } } }
                    else apps.getOrNull(i)?.let { a -> Box(Modifier.clip(RoundedCornerShape(12.dp)).clickable { Apps.abrir(ctx, a) }) {
                        Image(a.icono, a.nombre, Modifier.size(icono))
                        (Globitos.cuenta[a.paquete] ?: 0).let { if (it > 0) Globito(it, Modifier.align(Alignment.TopEnd)) } } }
                }
            } }
        }
        Text(c.nombre, Modifier.padding(top = 2.dp), color = Color.White, style = TextStyle(shadow = SOMBRA), fontSize = 11.5.sp, lineHeight = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

/** Temblorcito del modo acomodar. */
@Composable
private fun Modifier.tiembla(si: Boolean, id: Long): Modifier {
    if (!si || Ajustes.optimizado) return this
    val t = rememberInfiniteTransition(label = "t")
    val g by t.animateFloat(-1f, 1f, infiniteRepeatable(tween(150 + (id % 4).toInt() * 14, easing = LinearEasing), RepeatMode.Reverse), label = "g")
    return graphicsLayer { rotationZ = g * 60f / size.maxDimension.coerceAtLeast(60f) * 2f }
}

@Composable
private fun Carpetita(c: Cosa, tam: Dp) {
    val forma = RoundedCornerShape(tam * 0.28f)
    Column(Modifier.size(tam).clip(forma).background(MaterialTheme.colorScheme.surfaceContainerHigh.copy(alpha = 0.55f)).border(1.dp, Color.White.copy(alpha = 0.14f), forma).padding(tam * 0.11f), verticalArrangement = Arrangement.SpaceEvenly) {
        val l = c.apps.mapNotNull { Apps.de(it) }.take(9)
        for (f in 0..2) Row(Modifier.fillMaxWidth().weight(1f), horizontalArrangement = Arrangement.SpaceEvenly, verticalAlignment = Alignment.CenterVertically) {
            for (k in 0..2) Box(Modifier.size(tam * 0.23f)) { l.getOrNull(f * 3 + k)?.let { Image(it.icono, null, Modifier.fillMaxSize()) } }
        }
    }
}

@Composable
fun Globito(n: Int, modifier: Modifier) = Box(modifier.defaultMinSize(17.dp, 17.dp).clip(CircleShape).background(Color(0xFFE5393B)).padding(horizontal = 4.dp), contentAlignment = Alignment.Center) {
    Text(if (n > 99) "99+" else "$n", color = Color.White, fontSize = 10.sp, lineHeight = 12.sp, fontWeight = FontWeight.SemiBold)
}

@Composable
private fun WidgetCalendario() {
    val ctx = LocalContext.current; val c = MaterialTheme.colorScheme
    var mas by remember { mutableIntStateOf(0) }
    @Suppress("UNUSED_VARIABLE") val t = Axo.reloj
    val hoy = LocalDate.now(); val mes = hoy.withDayOfMonth(1).plusMonths(mas.toLong()); val inicio = mes.minusDays((mes.dayOfWeek.value - 1).toLong())
    Column(Modifier.fillMaxSize().padding(horizontal = 12.dp, vertical = 8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            BotonIcono(Icons.Rounded.ChevronLeft, "Mes anterior", tam = 32.dp) { mas-- }
            Text("${MESES[mes.monthValue - 1].replaceFirstChar { it.uppercase() }} ${mes.year}", Modifier.weight(1f).clickable { mas = 0 }, textAlign = TextAlign.Center, fontWeight = FontWeight.SemiBold, fontSize = 15.sp)
            BotonIcono(Icons.Rounded.ChevronRight, "Mes siguiente", tam = 32.dp) { mas++ }
        }
        Row { DIAS.forEach { Text(it.take(3), Modifier.weight(1f), textAlign = TextAlign.Center, fontSize = 10.5.sp, color = c.onSurfaceVariant) } }
        for (s in 0..5) { if (s > 0 && inicio.plusDays(s * 7L).let { it.month != mes.month }) break
            Row(Modifier.weight(1f)) { for (k in 0..6) { val f = inicio.plusDays(s * 7L + k); val es = f == hoy
                Box(Modifier.weight(1f).fillMaxHeight().clickable(remember { MutableInteractionSource() }, null) {
                    irA(ctx, Intent.ACTION_VIEW, "content://com.android.calendar/time/${f.atTime(12, 0).atZone(java.time.ZoneId.systemDefault()).toInstant().toEpochMilli()}") }, contentAlignment = Alignment.Center) {
                    if (es) Box(Modifier.fillMaxHeight(0.95f).aspectRatio(1f, true).clip(CircleShape).background(c.primary))
                    Text("${f.dayOfMonth}", fontSize = 13.5.sp, color = when { es -> c.onPrimary; f.month != mes.month -> c.onSurfaceVariant.copy(alpha = 0.4f); k > 4 -> c.onSurfaceVariant; else -> c.onSurface })
                } } } }
    }
}

@Composable
private fun WidgetMusica() = Row(Modifier.fillMaxSize().padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
    val arte = Musica.arte; val c = MaterialTheme.colorScheme
    Box(Modifier.fillMaxHeight().aspectRatio(1f, true).clip(RoundedCornerShape(18.dp)).background(c.primaryContainer), contentAlignment = Alignment.Center) {
        if (arte != null) Image(arte.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = androidx.compose.ui.layout.ContentScale.Crop)
        else Icon(Icons.Rounded.MusicNote, null, Modifier.size(36.dp), tint = c.onPrimaryContainer)
    }
    Spacer(Modifier.width(14.dp))
    Column(Modifier.weight(1f)) {
        Text(Musica.titulo.ifEmpty { "Nada sonando" }, fontWeight = FontWeight.SemiBold, fontSize = 15.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
        Text(Musica.artista.ifEmpty { "Pon música en cualquier app" }, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, color = c.onSurfaceVariant)
        Row(Modifier.padding(top = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            BotonIcono(Icons.Rounded.SkipPrevious, "Anterior") { Musica.anterior() }
            BotonIcono(if (Musica.sonando) Icons.Rounded.Pause else Icons.Rounded.PlayArrow, "Reproducir", tam = 44.dp, relleno = true) { Musica.tocar() }
            BotonIcono(Icons.Rounded.SkipNext, "Siguiente") { Musica.siguiente() }
        }
    }
}

@Composable
private fun WidgetAxo() = Column(Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 10.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
    val d = AxoDatos.datos; val c = MaterialTheme.colorScheme
    Text("Lo de hoy", fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
    val l = d.recordatorios.sortedBy { it.cuando }.map { Icons.Rounded.Alarm to "${Entender.fechaBonita(it.cuando)} · ${it.texto}" } + d.pendientes.filter { !it.hecho }.map { Icons.Rounded.RadioButtonUnchecked to it.texto } +
        d.habitos.map { Icons.Rounded.LocalFireDepartment to "${it.nombre} ${it.dias[AxoDatos.hoy()] ?: 0}/${it.meta}" }
    if (l.isEmpty()) Text("Nada pendiente. Toca aquí y dile algo a ${Ajustes.nombre}.", fontSize = 13.sp, color = c.onSurfaceVariant)
    l.take(4).forEach { (i, t) -> Row(verticalAlignment = Alignment.CenterVertically) { Icon(i, null, Modifier.size(16.dp), tint = c.primary); Spacer(Modifier.width(8.dp)); Text(t, fontSize = 13.sp, lineHeight = 15.sp, maxLines = 1, overflow = TextOverflow.Ellipsis) } }
}

/** Botoncito de vidrio a los lados de los puntos. */
@Composable
fun Redondo(icono: ImageVector, desc: String, modifier: Modifier, alTocar: () -> Unit) = Box(modifier.size(40.dp, 32.dp).vidrio(CircleShape, borde = false).clickable(onClick = alTocar), contentAlignment = Alignment.Center) {
    Icon(icono, desc, Modifier.size(17.dp), tint = MaterialTheme.colorScheme.onSurface) }

/** Puntos de página: el primero es Sistema. */
@Composable
fun Puntos(st: EstadoInicio, ir: (Int) -> Unit) = Row(Modifier.fillMaxWidth().height(22.dp), horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically) {
    for (i in 0 until st.pager.pageCount) {
        val sel = st.pager.currentPage == i
        Box(Modifier.size(22.dp).clickable(remember { MutableInteractionSource() }, null) { ir(i) }, contentAlignment = Alignment.Center) {
            if (i == 0) Icon(Icons.Rounded.Memory, "Sistema", Modifier.size(14.dp), tint = Color.White.copy(alpha = if (sel) 1f else 0.6f))
            else { val w by animateDpAsState(if (sel) 16.dp else 6.dp, label = "p"); Box(Modifier.size(w, 6.dp).clip(CircleShape).background(Color.White.copy(alpha = if (sel) 1f else 0.55f))) }
        }
    }
}

@Composable
fun Dock(st: EstadoInicio, abrirCarpeta: (Long) -> Unit, abrir: (String) -> Unit) {
    val c = MaterialTheme.colorScheme; val dock = st.vista.dock
    Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp).padding(bottom = 8.dp).widthIn(max = 520.dp).vidrio(RoundedCornerShape(30.dp)).padding(horizontal = 8.dp).height(74.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.padding(start = 4.dp, end = 4.dp).size(44.dp).clip(RoundedCornerShape(15.dp)).background(c.primaryContainer).clickable { abrir("menu") }, contentAlignment = Alignment.Center) {
            Icon(Icons.Rounded.Apps, "Todas las apps", tint = c.onPrimaryContainer) }
        BoxWithConstraints(Modifier.weight(1f).fillMaxHeight().onGloballyPositioned { st.dock = it.boundsInRoot() }) {
            val an = maxWidth / dock.size.coerceAtLeast(1); val alto = maxHeight
            if (dock.isEmpty()) Text("Arrastra aquí tus apps", Modifier.align(Alignment.Center), fontSize = 12.sp, color = c.onSurfaceVariant)
            Row(Modifier.fillMaxSize()) { dock.forEach { cosa -> key(cosa.id) { Box(Modifier.width(an).fillMaxHeight().tiembla(st.acomodar, cosa.id).graphicsLayer { alpha = if (st.arrastre?.cosa?.id == cosa.id) 0.25f else 1f }) {
                VistaCosa(cosa, minOf(an, 68.dp), alto, false, abrirCarpeta, abrir) } } } }
        }
    }
}

/** Lo que llevas en el dedo, la zona de quitar y el cambio de página en las orillas. */
@Composable
fun CapaArrastre(st: EstadoInicio, arribaDp: Dp) {
    val a = st.arrastre ?: return
    val d = LocalDensity.current
    val orilla = when { a.pos.x < st.rejilla.left + with(d) { 16.dp.toPx() } -> -1; a.pos.x > st.rejilla.right - with(d) { 16.dp.toPx() } -> 1; else -> 0 }
    // al quedarte un momento, las demás se recorren (si se van a juntar en carpeta, no se mueven)
    val (res, junta) = st.resultado(a)
    val meta = if (junta || a.pos.y < st.rejilla.top - 6) null else res
    LaunchedEffect(meta) { delay(if (st.previa == null) 160 else 90); st.previa = meta }
    DisposableEffect(Unit) { onDispose { st.previa = null } }
    LaunchedEffect(orilla) { while (orilla != 0) { delay(600)
        val ir = st.pager.currentPage + orilla
        if (ir >= st.pager.pageCount && Escritorio.estado.paginas.last().any { it.id != a.cosa.id }) { Escritorio.paginaNueva(); delay(60) }
        if (ir in 1 until st.pager.pageCount) st.pager.animateScrollToPage(ir) } }
    Box(Modifier.fillMaxSize().zIndex(5f)) {
        val quitar = a.pos.y < st.rejilla.top - 6
        Row(Modifier.align(Alignment.TopCenter).padding(top = arribaDp + 40.dp).clip(CircleShape).background(if (quitar) Color(0xFFE5393B) else Color.Black.copy(alpha = 0.6f)).padding(horizontal = 18.dp, vertical = 11.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(Icons.Rounded.Close, null, Modifier.size(18.dp), tint = Color.White); Spacer(Modifier.width(6.dp)); Text("Quitar de inicio", color = Color.White, fontSize = 14.sp) }
        val an = with(d) { (st.rejilla.width / Rejilla.COLS).toDp() }; val al = with(d) { (st.rejilla.height / Rejilla.FILAS).toDp() }
        val w = an * a.cosa.w; val h = al * a.cosa.h
        Box(Modifier.offset { IntOffset((a.pos.x - (a.agarre.first + 0.5f) * an.toPx()).toInt(), (a.pos.y - (a.agarre.second + 0.5f) * al.toPx()).toInt()) }.size(w, h).graphicsLayer { scaleX = 1.08f; scaleY = 1.08f; alpha = 0.92f }) {
            if (a.cosa.tipo == "android") Box(Modifier.fillMaxSize().padding(4.dp).vidrio(), contentAlignment = Alignment.Center) { Text(a.cosa.nombre) }
            else VistaCosa(a.cosa, w, h, false, {}, {}) }
    }
}

@Composable
private fun Opcion(icono: ImageVector, texto: String, alTocar: () -> Unit) = Row(Modifier.fillMaxWidth().clickable(onClick = alTocar).padding(horizontal = 16.dp, vertical = 11.dp), verticalAlignment = Alignment.CenterVertically) {
    Icon(icono, null, Modifier.size(20.dp), tint = MaterialTheme.colorScheme.primary); Spacer(Modifier.width(12.dp)); Text(texto, fontSize = 14.sp) }

/** Lo que mantuviste presionado: su menú y, en el escritorio, cuatro esquinas para estirarlo con el dedo. */
@Composable
fun MenuCosa(st: EstadoInicio, arriba: Dp, abrirCarpeta: (Long) -> Unit) {
    val (id, _) = st.menuDe ?: return
    val c = st.vista.todas.find { it.id == id } ?: run { st.menuDe = null; return }
    val ctx = LocalContext.current; val cerrar = { st.menuDe = null }
    val enDock = st.vista.dock.any { it.id == id }
    val haptico = LocalHapticFeedback.current; val col = MaterialTheme.colorScheme
    BoxWithConstraints(Modifier.fillMaxSize().zIndex(6f).background(Color.Black.copy(alpha = if (st.estirando) 0f else 0.25f)).clickable(remember { MutableInteractionSource() }, null, onClick = cerrar)) {
        val d = LocalDensity.current
        val meta = st.lugar(c); val res = spring<Float>(0.78f, 420f)
        val iz by animateFloatAsState(meta.left, res, label = "l"); val ar by animateFloatAsState(meta.top, res, label = "t")
        val de by animateFloatAsState(meta.right, res, label = "r"); val ab by animateFloatAsState(meta.bottom, res, label = "b")
        if (!enDock) {
            Box(Modifier.offset { IntOffset(iz.toInt(), ar.toInt()) }.size(with(d) { (de - iz).toDp() }, with(d) { (ab - ar).toDp() }).border(2.dp, Color.White, RoundedCornerShape(22.dp)))
            for (sx in listOf(-1, 1)) for (sy in listOf(-1, 1)) {
                val medio = with(d) { 22.dp.toPx() }
                Box(Modifier.offset { IntOffset(((if (sx < 0) iz else de) - medio).toInt(), ((if (sy < 0) ar else ab) - medio).toInt()) }.size(44.dp)
                    .pointerInput(id, sx, sy) {
                        var p = Offset.Zero
                        detectDragGestures(
                            onDragStart = { o -> val l = st.lugar(st.vista.todas.first { it.id == id }); st.estirando = true
                                // se arranca desde adentro de la esquina, para que crezca al entrar a la celda de junto
                                p = Offset((if (sx < 0) l.left else l.right) + o.x - medio, (if (sy < 0) l.top else l.bottom) + o.y - medio) },
                            onDragEnd = { st.previa?.let { Escritorio.poner(it) }; st.previa = null; st.estirando = false },
                            onDragCancel = { st.previa = null; st.estirando = false },
                        ) { ch, dp ->
                            ch.consume(); p += dp
                            val an = st.rejilla.width / Rejilla.COLS; val al = st.rejilla.height / Rejilla.FILAS
                            val (cx, cy) = st.celda(p - Offset(sx * an * 0.4f, sy * al * 0.4f))
                            val n = Rejilla.estirar(Escritorio.estado, id, sx, sy, cx, cy)
                            if (n != null && n != st.previa) { if (st.previa != null || n != Escritorio.estado) haptico.performHapticFeedback(HapticFeedbackType.TextHandleMove); st.previa = n }
                        }
                    }, contentAlignment = Alignment.Center) { Box(Modifier.size(20.dp).clip(CircleShape).background(Color.White).padding(4.dp).clip(CircleShape).background(col.primary)) }
            }
        }
        if (!st.estirando) {
            // el menú va debajo de la cosa; si no hay lugar, arriba; y si es muy alta, sobre el dock
            val alto = with(d) { 214.dp.toPx() }; val pant = with(d) { maxHeight.toPx() }; val hueco = with(d) { 18.dp.toPx() }
            val y = when { meta.bottom + hueco + alto < pant -> meta.bottom + hueco; meta.top - hueco - alto > with(d) { arriba.toPx() } -> meta.top - hueco - alto; else -> pant - alto - hueco }
            val x = with(d) { meta.center.x.toDp() }
            Box(Modifier.offset((x - 115.dp).coerceIn(8.dp, maxWidth - 238.dp), with(d) { y.toDp() }).size(230.dp, 214.dp), contentAlignment = if (y < meta.top) Alignment.BottomCenter else Alignment.TopCenter) {
                Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(22.dp)).background(col.surfaceContainerHigh).clickable(remember { MutableInteractionSource() }, null) {}.padding(vertical = 6.dp)) {
                    val app = Apps.de(c.clave)
                    when {
                        app != null -> { Opcion(Icons.Rounded.Info, "Información") { cerrar(); Apps.info(ctx, app) }; Opcion(Icons.Rounded.Close, "Quitar de inicio") { cerrar(); Escritorio.quitar(c) }
                            Opcion(Icons.Rounded.DeleteOutline, "Desinstalar") { cerrar(); Apps.desinstalar(ctx, app) } }
                        c.esCarpeta -> { Opcion(Icons.Rounded.FolderOpen, "Abrir y cambiar nombre") { cerrar(); abrirCarpeta(c.id) }; Opcion(Icons.Rounded.Close, "Quitar carpeta") { cerrar(); Escritorio.quitar(c) } }
                        else -> Opcion(Icons.Rounded.Close, "Quitar widget") { cerrar(); Escritorio.quitar(c) }
                    }
                    if (!st.acomodar) Opcion(Icons.Rounded.OpenWith, "Acomodar todo") { cerrar(); st.acomodar = true }
                }
            }
        }
    }
}

/** Letrero del modo acomodar. */
@Composable
fun BarraAcomodar(st: EstadoInicio, modifier: Modifier) = Row(modifier.clip(CircleShape).background(Color(0xFF1D1A1C)).padding(start = 18.dp, end = 6.dp).height(48.dp), verticalAlignment = Alignment.CenterVertically) {
    val p = LocalPaleta.current.oscuro
    Text("Pasa el dedo para mover; toca para estirar", Modifier.weight(1f, false), color = Color.White, fontSize = 13.sp)
    Spacer(Modifier.width(10.dp))
    Box(Modifier.clip(CircleShape).background(p.primary).clickable { st.acomodar = false }.padding(horizontal = 16.dp, vertical = 9.dp)) { Text("Listo", color = p.onPrimary, fontSize = 13.sp, fontWeight = FontWeight.SemiBold) }
}

/** Carpeta abierta: nombre editable, sus apps y agregar más. */
@Composable
fun VistaCarpeta(st: EstadoInicio, id: Long, cerrar: () -> Unit) {
    val c = Escritorio.estado.todas.find { it.id == id } ?: run { LaunchedEffect(Unit) { cerrar() }; return }
    val ctx = LocalContext.current; val col = MaterialTheme.colorScheme
    var nombre by remember(id) { mutableStateOf(c.nombre) }
    var agregando by remember(id) { mutableStateOf(false) }
    DisposableEffect(id) { onDispose { if (nombre.isNotBlank() && Escritorio.estado.todas.any { it.id == id && it.nombre != nombre }) Escritorio.renombrar(id, nombre.trim()); Escritorio.limpiar(Escritorio.estado).let { if (it != Escritorio.estado) Escritorio.poner(it) } } }
    Column(Modifier.fillMaxWidth().padding(18.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            BasicTextField(nombre, { nombre = it.take(24) }, Modifier.weight(1f), singleLine = true, textStyle = TextStyle(color = col.onSurface, fontSize = 22.sp, fontWeight = FontWeight.SemiBold), cursorBrush = SolidColor(col.primary))
            Boton(if (agregando) "Listo" else "Agregar", if (agregando) Icons.Rounded.Check else Icons.Rounded.Add, agregando) { agregando = !agregando }
        }
        Spacer(Modifier.height(14.dp))
        if (agregando) LazyColumn(Modifier.heightIn(max = 440.dp)) { items(Apps.lista, key = { it.clave }) { a ->
            Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).clickable { Escritorio.alternarEnCarpeta(id, a.clave) }.padding(vertical = 2.dp), verticalAlignment = Alignment.CenterVertically) {
                Image(a.icono, null, Modifier.size(36.dp)); Spacer(Modifier.width(12.dp)); Text(a.nombre, Modifier.weight(1f), fontSize = 14.sp); Checkbox(a.clave in c.apps, { Escritorio.alternarEnCarpeta(id, a.clave) }) } } }
        else AppsDeCarpeta(st, c, cerrar)
    }
}

/** Las apps de la carpeta: mantén presionado y arrastra para cambiar el orden; si sales de la carpeta, la app se va al inicio. */
@Composable
private fun AppsDeCarpeta(st: EstadoInicio, c: Cosa, cerrar: () -> Unit) {
    val ctx = LocalContext.current; val col = MaterialTheme.colorScheme; val haptico = LocalHapticFeedback.current
    val alDia by rememberUpdatedState(c); val cierra by rememberUpdatedState(cerrar)
    var orden by remember(c.id) { mutableStateOf<List<String>?>(null) }      // solo mientras arrastras
    var llevo by remember(c.id) { mutableStateOf<String?>(null) }
    var dedo by remember { mutableStateOf(Offset.Zero) }                      // dentro del marco
    var menu by remember(c.id) { mutableStateOf<String?>(null) }
    var marco by remember { mutableStateOf(Rect.Zero) }
    val rueda = rememberScrollState()
    val apps = (orden ?: c.apps).mapNotNull { Apps.de(it) }
    BoxWithConstraints(Modifier.fillMaxWidth()) {
        val an = maxWidth / 4; val al = 92.dp; val d = LocalDensity.current
        val anPx = with(d) { an.toPx() }; val alPx = with(d) { al.toPx() }
        fun lugar(p: Offset, n: Int) = (((p.y + rueda.value) / alPx).toInt().coerceAtLeast(0) * 4 + (p.x / anPx).toInt().coerceIn(0, 3)).coerceIn(0, (n - 1).coerceAtLeast(0))
        // cerca de la orilla de arriba o de abajo, la lista corre sola
        LaunchedEffect(llevo) { while (llevo != null && st.base == null) { val m = with(d) { 36.dp.toPx() }
            if (dedo.y < m) rueda.scrollBy(-14f) else if (dedo.y > marco.height - m) rueda.scrollBy(14f); delay(16) } }
        Box(Modifier.fillMaxWidth().heightIn(max = 460.dp).onGloballyPositioned { marco = it.boundsInRoot() }
            .pointerInput(c.id, anPx) {
                awaitEachGesture {
                    val abajo = awaitFirstDown(requireUnconsumed = false, pass = PointerEventPass.Initial)
                    val vis = alDia.apps.filter { Apps.de(it) != null }
                    val k = ((abajo.position.y + rueda.value) / alPx).toInt() * 4 + (abajo.position.x / anPx).toInt().coerceIn(0, 3)
                    val clave = vis.getOrNull(k) ?: return@awaitEachGesture
                    var tarde: androidx.compose.ui.input.pointer.PointerInputChange? = null
                    val soltoAntes = withTimeoutOrNull(300L) {
                        while (true) {
                            val ev = awaitPointerEvent(PointerEventPass.Initial)
                            if (ev.changes.size == 1 && ev.changes[0].uptimeMillis - abajo.uptimeMillis >= 300L) { tarde = ev.changes[0]; tarde!!.consume(); return@withTimeoutOrNull null }
                            if (ev.changes.size > 1 || ev.changes.none { it.pressed } || ev.changes.any { (it.position - abajo.position).getDistance() > viewConfiguration.touchSlop }) break
                        }
                        true
                    }
                    if (soltoAntes != null) return@awaitEachGesture
                    haptico.performHapticFeedback(HapticFeedbackType.LongPress)
                    var movio = false; var l = vis; dedo = abajo.position
                    while (tarde?.pressed != false) {
                        val ev = awaitPointerEvent(PointerEventPass.Initial); ev.changes.forEach { it.consume() }
                        val ch = ev.changes.firstOrNull { it.id == abajo.id } ?: break
                        dedo = ch.position
                        if (!movio && (dedo - abajo.position).getDistance() > viewConfiguration.touchSlop) { movio = true; llevo = clave; orden = l }
                        if (movio) {
                            val raiz = marco.topLeft + dedo
                            // al salir de la carpeta sigue el arrastre normal del inicio: páginas, dock y otras carpetas incluidas
                            if (st.base == null && !marco.inflate(44.dp.toPx()).contains(raiz)) st.base = Escritorio.estado.cambiar(alDia.id) { it.copy(apps = it.apps - clave) }
                            if (st.base != null) st.arrastre = Arrastre(Cosa(Escritorio.estado.idNuevo, "app", clave), raiz)
                            else { val n = Rejilla.mover(l, clave, lugar(dedo, l.size)); if (n != l) { l = n; orden = n; haptico.performHapticFeedback(HapticFeedbackType.TextHandleMove) } }
                        }
                        if (!ch.pressed) break
                    }
                    val a = st.arrastre; st.arrastre = null
                    when {
                        a != null -> { st.soltar(a); cierra() }
                        movio -> if (l != vis) Escritorio.ordenarCarpeta(alDia.id, l)
                        else -> menu = clave
                    }
                    llevo = null; orden = null
                }
            }.verticalScroll(rueda)) {
            Box(Modifier.fillMaxWidth().height(al * ((apps.size + 3) / 4))) { apps.forEachIndexed { i, a -> key(a.clave) {
                val res = spring<Dp>(0.75f, 420f); val mio = llevo == a.clave
                val x by animateDpAsState(an * (i % 4), res, label = "x"); val y by animateDpAsState(al * (i / 4), res, label = "y")
                val crece by animateFloatAsState(if (mio) 1.14f else 1f, spring(0.6f, 500f), label = "c")
                Box(Modifier.zIndex(if (mio) 1f else 0f).offset {
                    if (mio) IntOffset((dedo.x - anPx / 2).toInt(), (dedo.y + rueda.value - 35.dp.toPx()).toInt()) else IntOffset(x.roundToPx(), y.roundToPx()) }.size(an, al).graphicsLayer { scaleX = crece; scaleY = crece }) {
                    Column(Modifier.fillMaxSize().clip(RoundedCornerShape(18.dp)).clickable { Apps.abrir(ctx, a); cerrar() }.padding(top = 6.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                        Box { Image(a.icono, null, Modifier.size(54.dp)); (Globitos.cuenta[a.paquete] ?: 0).let { if (it > 0) Globito(it, Modifier.align(Alignment.TopEnd).offset(5.dp, (-4).dp)) } }
                        Text(a.nombre, Modifier.padding(top = 5.dp, start = 3.dp, end = 3.dp), fontSize = 12.sp, lineHeight = 14.sp, color = col.onSurface.copy(alpha = if (mio) 0f else 0.9f), maxLines = 1, overflow = TextOverflow.Ellipsis) }
                    androidx.compose.material3.DropdownMenu(menu == a.clave, { menu = null }) {
                        androidx.compose.material3.DropdownMenuItem({ Text("Sacar de la carpeta") }, { menu = null; Escritorio.sacarDeCarpeta(c.id, a.clave) })
                        androidx.compose.material3.DropdownMenuItem({ Text("Información") }, { menu = null; Apps.info(ctx, a) }) } }
            } } }
        }
    }
}

/** Opciones de inicio (mantener presionado en un hueco). */
@Composable
fun OpcionesInicio(st: EstadoInicio, abrir: (String?) -> Unit) = Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(vertical = 10.dp)) {
    Opcion(Icons.Rounded.OpenWith, "Acomodar iconos") { abrir(null); st.acomodar = true }
    Opcion(Icons.Rounded.Widgets, "Agregar widgets") { abrir("widgets") }
    Opcion(Icons.Rounded.CreateNewFolder, "Acomodar por secciones lo que falta") { abrir(null); Escritorio.completarSecciones() }
    Opcion(Icons.Rounded.Add, "Página nueva") { abrir(null); Escritorio.paginaNueva() }
    if (Escritorio.estado.paginas.size > 1 && Escritorio.estado.paginas.getOrNull(st.pagina)?.isEmpty() == true) Opcion(Icons.Rounded.DeleteOutline, "Quitar esta página vacía") { abrir(null); Escritorio.quitarPagina(st.pagina) }
    Opcion(Icons.Rounded.Tune, if (Ajustes.lateralVer) "Herramientas del dock derecho" else "Mostrar el dock derecho") { Ajustes.lateralVer = true; abrir("lateral") }
    Opcion(Icons.Rounded.Pets, "Elegir mascota") { Axo.pestana = "estilo"; abrir("axo") }
    Opcion(Icons.Rounded.Newspaper, "Noticias") { abrir("noticias") }
    Opcion(Icons.Rounded.PhotoLibrary, "Fotos del widget") { abrir("fotos") }
    Opcion(Icons.Rounded.Wallpaper, "Fondos de pantalla") { abrir("fondos") }
    Opcion(Icons.Rounded.Settings, "Ajustes de la capa") { abrir("ajustes") }
}

/** Elegir widget: los de la capa y los de cualquier app. */
@Composable
fun PanelWidgets(alElegir: (String) -> Unit, alAndroid: (android.appwidget.AppWidgetProviderInfo) -> Unit) {
    val ctx = LocalContext.current; val c = MaterialTheme.colorScheme
    val grupos = remember(Apps.lista) { WidgetsAndroid.lista(ctx).groupBy { i -> try { ctx.packageManager.getApplicationLabel(ctx.packageManager.getApplicationInfo(i.provider.packageName, 0)).toString() } catch (_: Exception) { i.provider.packageName } }.toSortedMap(compareBy { Apps.plano(it) }) }
    var abierto by remember { mutableStateOf("") }
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 14.dp), contentPadding = PaddingValues(vertical = 14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        item { Text("Widgets de la capa", fontSize = 17.sp, fontWeight = FontWeight.SemiBold) }
        items(Escritorio.WIDGETS) { (id, n, t) -> Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(c.surfaceContainerHighest.copy(alpha = 0.5f)).clickable { alElegir(id) }.padding(12.dp)) {
            Text(n, Modifier.weight(1f), fontSize = 14.sp); Text("${t.first}×${t.second}", fontSize = 13.sp, color = c.onSurfaceVariant) } }
        item { Text("De tus apps", Modifier.padding(top = 10.dp), fontSize = 17.sp, fontWeight = FontWeight.SemiBold) }
        if (grupos.isEmpty()) item { Text("Ninguna app instalada ofrece widgets.", fontSize = 13.sp, color = c.onSurfaceVariant) }
        grupos.forEach { (app, l) -> item(key = app) { Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(c.surfaceContainerHighest.copy(alpha = 0.5f))) {
            Row(Modifier.fillMaxWidth().clickable { abierto = if (abierto == app) "" else app }.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                Apps.lista.find { it.paquete == l[0].provider.packageName }?.let { Image(it.icono, null, Modifier.size(28.dp)); Spacer(Modifier.width(10.dp)) }
                Text(app, Modifier.weight(1f), fontSize = 14.sp, fontWeight = FontWeight.Medium); Text("${l.size}", fontSize = 13.sp, color = c.onSurfaceVariant) }
            AnimatedVisibility(abierto == app) { Column { l.forEach { i -> val (w, h) = WidgetsAndroid.celdas(ctx, i)
                Row(Modifier.fillMaxWidth().clickable { alAndroid(i) }.padding(start = 16.dp, end = 12.dp, top = 8.dp, bottom = 8.dp)) { Text(i.loadLabel(ctx.packageManager), Modifier.weight(1f), fontSize = 13.sp); Text("$w×$h", fontSize = 13.sp, color = c.onSurfaceVariant) } } } }
        } } }
    }
}

/** Aviso breve con «Deshacer». */
@Composable
fun AvisoInicio(modifier: Modifier) {
    // se guarda lo último para que el texto no desaparezca antes que el aviso
    var texto by remember { mutableStateOf("") }; var deshacer by remember { mutableStateOf(false) }
    val a = Escritorio.aviso
    LaunchedEffect(a) { if (a.isNotEmpty()) { texto = a; deshacer = Escritorio.sePuedeDeshacer } }
    AnimatedVisibility(a.isNotEmpty(), modifier, enter = fadeIn(), exit = fadeOut()) {
    val p = LocalPaleta.current.oscuro
    Row(Modifier.clip(CircleShape).background(Color(0xFF1D1A1C)).padding(start = 18.dp, end = 8.dp).heightIn(min = 44.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(texto, Modifier.weight(1f, false), color = Color.White, fontSize = 13.sp, maxLines = 2)
        if (deshacer) Text("Deshacer", Modifier.clip(CircleShape).clickable { Escritorio.deshacer() }.padding(12.dp), color = p.primary, fontSize = 13.sp, fontWeight = FontWeight.SemiBold) else Spacer(Modifier.width(10.dp))
    }
}
}
