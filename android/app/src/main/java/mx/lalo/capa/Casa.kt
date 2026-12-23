package mx.lalo.capa

import android.Manifest
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Bathtub
import androidx.compose.material.icons.rounded.Bedtime
import androidx.compose.material.icons.rounded.Bolt
import androidx.compose.material.icons.rounded.Favorite
import androidx.compose.material.icons.rounded.LightMode
import androidx.compose.material.icons.rounded.Lock
import androidx.compose.material.icons.rounded.Mic
import androidx.compose.material.icons.rounded.LocalFlorist
import androidx.compose.material.icons.rounded.Restaurant
import androidx.compose.material.icons.rounded.SportsEsports
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.positionChange
import androidx.compose.ui.layout.boundsInRoot
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.roundToInt
import kotlin.math.sin
import kotlin.random.Random

/** Comida o adorno del catálogo compartido (dibujos en 40 de alto, 40 × ancho de largo). */
@Composable
fun Dibujo(capas: List<Trozo>, modifier: Modifier) {
    val trazos = remember(capas) { capas.map { Triple(Color(it.color), PathParser().parsePathString(it.trazo).toPath(), it.grosor) } }
    Canvas(modifier) { scale(size.height / 40f, Offset.Zero) { trazos.forEach { (c, p, g) ->
        if (g == 0f) drawPath(p, c) else drawPath(p, c, style = Stroke(g, cap = StrokeCap.Round, join = StrokeJoin.Round)) } } }
}

private val PERSONALIDAD = mapOf("dormilon" to "Dormilón", "chismoso" to "Chismoso", "jugueton" to "Juguetón", "grunon" to "Gruñón", "tranquilo" to "Tranquilo")
private val PIDE = mapOf("pendientes" to "pendientes", "focos" to "focos", "habitos" to "hábitos cumplidos", "juegos" to "juegos", "caricias" to "caricias",
    "atrapar" to "puntos en Atrapar", "columpio" to "grados en el Columpio")

/** Casa de la mascota: se le da de comer, se baña, se duerme, repite lo que dices, juega y se decora (mascota/qml/MascotaCasa.qml). */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun Casa() {
    var juego by remember { mutableStateOf("") }
    if (juego.isNotEmpty()) { Juego(juego) { juego = "" }; return }
    val c = MaterialTheme.colorScheme; val ctx = LocalContext.current
    var modo by remember { mutableStateOf("comer") }
    var raiz by remember { mutableStateOf(Offset.Zero) }
    var boca by remember { mutableStateOf(Rect.Zero) }                    // la mascota, en la raíz
    var lleva by remember { mutableStateOf<Pair<Comida, Offset>?>(null) }  // comida en el dedo
    var eco by remember { mutableStateOf("") }
    val cerca = lleva?.second?.let { boca.inflate(40f).contains(it) } == true
    fun hablar() { Cuidados.rasgo("chismoso"); Eco.repetir { eco = if (it == "fin") "" else it
        if (it == "silencio") Axo.decirGlobo("No te oí…", 2500) else if (it == "sinmicro") Axo.decirGlobo("No pude usar el micrófono", 3000)
        if (it == "silencio" || it == "sinmicro") eco = "" } }
    val permiso = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { if (it) hablar() else Axo.decirGlobo("Sin el permiso de micrófono no puedo repetirte", 3500) }
    DisposableEffect(Unit) { onDispose { Eco.parar() } }

    Box(Modifier.fillMaxSize().onGloballyPositioned { raiz = it.positionInRoot() }) {
        Column(Modifier.fillMaxSize()) {
            Escena(Modifier.fillMaxWidth().height(250.dp), modo == "banar", when { cerca -> "sorpresa"; eco == "oyendo" -> "escucha"; eco == "hablando" -> "comiendo"; else -> null },
                alUbicar = { boca = it }) { modo = "comer" }
            Text(when (eco) { "oyendo" -> "Te escucho… di algo"; "hablando" -> "«…»"; else -> "${Axo.leyenda} · ${PERSONALIDAD[Cuidados.personalidad]}" },
                Modifier.fillMaxWidth().padding(top = 8.dp), fontSize = 13.sp, fontWeight = FontWeight.Medium, textAlign = TextAlign.Center, maxLines = 1)
            Row(Modifier.fillMaxWidth().padding(vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                Medidor(Icons.Rounded.Restaurant, "Comida", "comida"); Medidor(Icons.Rounded.Bolt, "Energía", "energia"); Medidor(Icons.Rounded.Favorite, "Cariño", "carino")
            }
            val dormida = Cuidados.dormida
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                Accion(Icons.Rounded.Restaurant, "Comer", modo == "comer") { modo = "comer" }
                Accion(Icons.Rounded.Bathtub, "Bañar", modo == "banar") { if (dormida) Cuidados.luz(true); modo = "banar" }
                Accion(if (dormida) Icons.Rounded.LightMode else Icons.Rounded.Bedtime, if (dormida) "Prender" else "Dormir", dormida) { Cuidados.luz(dormida); modo = "comer" }
                Accion(Icons.Rounded.Mic, "Repíteme", eco.isNotEmpty()) { if (eco.isNotEmpty()) Eco.parar() else { if (dormida) Cuidados.luz(true); if (Eco.permitido(ctx)) hablar() else permiso.launch(Manifest.permission.RECORD_AUDIO) } }
                Accion(Icons.Rounded.SportsEsports, "Jugar", modo == "jugar") { modo = "jugar" }
                Accion(Icons.Rounded.LocalFlorist, "Adornar", modo == "adornar") { modo = "adornar" }
            }
            Spacer(Modifier.height(10.dp))
            Column(Modifier.weight(1f).fillMaxWidth().verticalScroll(rememberScrollState())) {
                when (modo) {
                    "comer" -> { val hay = Cuidados.vida.despensa()
                        Text(if (hay.isEmpty()) "Despensa vacía. Gana comida con pendientes, focos, hábitos y juegos." else "Arrástrale la comida a la boca, o tócala.", fontSize = 12.sp, color = c.onSurfaceVariant)
                        Spacer(Modifier.height(6.dp))
                        FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            Cuidados.cat.comidas.filter { it.id in hay }.forEach { x ->
                                var aqui by remember { mutableStateOf(Offset.Zero) }
                                Box(Modifier.size(68.dp).clip(RoundedCornerShape(16.dp)).background(c.surfaceContainerHighest.copy(alpha = 0.5f))
                                    .onGloballyPositioned { aqui = it.positionInRoot() }
                                    .pointerInput(x.id) { detectDragGestures(onDragStart = { lleva = x to aqui + it }, onDragCancel = { lleva = null },
                                        onDragEnd = { val l = lleva; lleva = null; if (l != null && boca.inflate(40f).contains(l.second)) { if (Cuidados.dormida) Cuidados.luz(true); Cuidados.dar(x.id) } }) { ch, d -> ch.consume(); lleva = lleva?.let { it.first to it.second + d } } }
                                    .clickable { if (Cuidados.dormida) Cuidados.luz(true); Cuidados.dar(x.id) }, contentAlignment = Alignment.Center) {
                                    Dibujo(x.capas, Modifier.size(42.dp).alpha(if (lleva?.first == x) 0.3f else 1f))
                                    Text("${hay[x.id]}", Modifier.align(Alignment.BottomEnd).padding(end = 8.dp, bottom = 3.dp), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                                }
                            }
                        }
                    }
                    "banar" -> Text("Talla a ${Ajustes.nombre} con el dedo hasta que quede con mucha espuma.", fontSize = 13.sp, color = c.onSurfaceVariant)
                    "jugar" -> {
                        Text("Partidas de 30 segundos. Entre más puntos, más comida ganas.", fontSize = 12.sp, color = c.onSurfaceVariant); Spacer(Modifier.height(6.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) { listOf(Triple("atrapar", "Atrapar comida", "puntos"), Triple("columpio", "Columpio", "°")).forEach { (id, n, u) ->
                            Column(Modifier.weight(1f).clip(RoundedCornerShape(16.dp)).background(c.primary).clickable { if (Cuidados.dormida) Cuidados.luz(true); juego = id }.padding(14.dp)) {
                                Text(n, fontWeight = FontWeight.Bold, color = c.onPrimary); val r = Cuidados.vida.record[id]
                                Text(if (r == null) "Sin récord" else "Récord: $r" + if (u == "°") "°" else " $u", fontSize = 12.sp, color = c.onPrimary.copy(alpha = 0.8f)) } } }
                    }
                    "adornar" -> { val libres = Cuidados.vida.desbloqueados()
                        Text("Toca un adorno para ponerlo o quitarlo.", fontSize = 12.sp, color = c.onSurfaceVariant); Spacer(Modifier.height(6.dp))
                        Cuidados.cat.adornos.chunked(3).forEach { fila -> Row(Modifier.fillMaxWidth().padding(bottom = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            fila.forEach { a -> val libre = a.id in libres; val puesto = Cuidados.vida.casa[a.lugar]?.v == a.id
                                Column(Modifier.weight(1f).clip(RoundedCornerShape(16.dp)).background(c.surfaceContainerHighest.copy(alpha = 0.5f)).border(2.dp, if (puesto) c.primary else Color.Transparent, RoundedCornerShape(16.dp))
                                    .clickable(libre) { Cuidados.cambiar { v, t -> v.adornar(a.lugar, if (puesto) "" else a.id, t) } }.padding(8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                                    if (a.ancho > 1) Box(Modifier.height(42.dp), contentAlignment = Alignment.Center) { Dibujo(a.capas, Modifier.fillMaxWidth().aspectRatio(a.ancho.toFloat()).alpha(if (libre) 1f else 0.3f)) }
                                    else Dibujo(a.capas, Modifier.size(42.dp).alpha(if (libre) 1f else 0.3f))
                                    Text(a.nombre, fontSize = 11.sp, maxLines = 1, softWrap = false)
                                    if (!libre) a.pide.entries.first().let { (k, n) -> Row(verticalAlignment = Alignment.CenterVertically) { Icon(Icons.Rounded.Lock, null, Modifier.size(11.dp), tint = c.onSurfaceVariant)
                                        Text(" ${Cuidados.vida.llevas(k)}/$n", fontSize = 11.sp, color = c.onSurfaceVariant) }
                                        Text(PIDE[k] ?: k, fontSize = 10.sp, color = c.onSurfaceVariant, textAlign = TextAlign.Center, lineHeight = 12.sp) }
                                } }
                            repeat(3 - fila.size) { Spacer(Modifier.weight(1f)) }
                        } }
                    }
                }
            }
        }
        lleva?.let { (x, en) -> val d = LocalDensity.current; val lado = with(d) { 64.dp.toPx() }
            Dibujo(x.capas, Modifier.offset { IntOffset((en.x - raiz.x - lado / 2).roundToInt(), (en.y - raiz.y - lado * 0.8f).roundToInt()) }.size(64.dp)) }
    }
}

@Composable
private fun androidx.compose.foundation.layout.RowScope.Medidor(icono: ImageVector, nombre: String, clave: String) = Column(Modifier.weight(1f)) {
    val c = MaterialTheme.colorScheme; val n = Cuidados.nivel(clave); val tinte = if (n < 0.25f) c.error else c.primary
    Row(verticalAlignment = Alignment.CenterVertically) { Icon(icono, null, Modifier.size(13.dp), tint = tinte); Text(" $nombre", fontSize = 11.sp, maxLines = 1, color = c.onSurfaceVariant) }
    Box(Modifier.padding(top = 3.dp).fillMaxWidth().height(7.dp).clip(CircleShape).background(c.onSurface.copy(alpha = 0.15f))) { Box(Modifier.fillMaxWidth(n).height(7.dp).clip(CircleShape).background(tinte)) }
}

@Composable
private fun Accion(icono: ImageVector, nombre: String, activo: Boolean, alTocar: () -> Unit) = Column(Modifier.width(52.dp).clip(RoundedCornerShape(14.dp)).clickable(onClick = alTocar), horizontalAlignment = Alignment.CenterHorizontally) {
    val c = MaterialTheme.colorScheme
    Box(Modifier.size(42.dp).clip(CircleShape).background(if (activo) c.primary else c.secondaryContainer.copy(alpha = 0.85f)), contentAlignment = Alignment.Center) { Icon(icono, nombre, Modifier.size(22.dp), tint = if (activo) c.onPrimary else c.onSecondaryContainer) }
    Text(nombre, fontSize = 10.sp, maxLines = 1, softWrap = false)
}

/** Fondo de la casa: pecera para el ajolote, rincón con telaraña para la arañita. */
@Composable
fun FondoCasa(modifier: Modifier, reloj: () -> Float) {
    val c = MaterialTheme.colorScheme; val col = Axo.colores(); val arana = Ajustes.mascota == "arana"
    Canvas(modifier) {
        val w = size.width; val h = size.height; val t = reloj()
        if (arana) {
            drawRect(Brush.verticalGradient(listOf(c.secondaryContainer, c.surfaceContainerHigh)))
            drawRect(Brush.verticalGradient(listOf(c.tertiaryContainer.oscuro(1.15f), c.tertiaryContainer.oscuro(1.5f)), h * 0.86f, h), Offset(0f, h * 0.86f), Size(w, h * 0.14f))
            val seda = c.onSurface.copy(alpha = 0.2f)
            for ((ox, s) in listOf(0f to 1f, w to -1f)) { val r = h * 0.62f
                val rayos = (0..4).map { it * PI.toFloat() / 8 }
                rayos.forEach { a -> drawLine(seda, Offset(ox, 0f), Offset(ox + s * cos(a) * r, sin(a) * r), 2f) }
                for (k in 1..5) { val q = r * k / 5.4f; val p = Path().apply { rayos.forEachIndexed { i, a -> val x = ox + s * cos(a) * q; val y = sin(a) * q
                    if (i == 0) moveTo(x, y) else { val m = a - PI.toFloat() / 16; quadraticTo(ox + s * cos(m) * q * 0.86f, sin(m) * q * 0.86f, x, y) } } }; drawPath(p, seda, style = Stroke(2f)) }
            }
        } else {
            drawRect(Brush.verticalGradient(listOf(Color(0xFFA5E3F2), Color(0xFF4FA9CF), Color(0xFF2B6E9C))))
            for (k in 0..3) { val x = w * (0.12f + k * 0.26f) + sin(t * 0.4f + k) * 14f
                drawPath(Path().apply { moveTo(x, 0f); lineTo(x + w * 0.09f, 0f); lineTo(x + w * 0.02f, h); lineTo(x - w * 0.12f, h); close() }, Color.White.copy(alpha = 0.08f)) }
            drawPath(Path().apply { moveTo(0f, h * 0.88f); quadraticTo(w * 0.3f, h * 0.8f, w * 0.55f, h * 0.88f); quadraticTo(w * 0.8f, h * 0.95f, w, h * 0.86f); lineTo(w, h); lineTo(0f, h); close() }, Color(0xFFEED9A8))
            for (k in 0..8) { val f = (t * (0.05f + k * 0.008f) + k * 0.37f) % 1f
                drawCircle(Color.White.copy(alpha = 0.4f * (1 - f)), (3 + k % 4 * 2).dp.toPx() / 2, Offset(w * ((k * 0.137f + 0.08f) % 1f) + sin(t + k) * 6f, h * (0.88f - f * 0.88f))) }
        }
    }
}

@Composable
private fun Escena(modifier: Modifier, banar: Boolean, animoFijo: String?, alUbicar: (Rect) -> Unit, alEnjuagar: () -> Unit) {
    val d = LocalDensity.current; val alcance = rememberCoroutineScope()
    val dormida = Cuidados.dormida; val arana = Ajustes.mascota == "arana"
    var reloj by remember { mutableFloatStateOf(0f) }
    LaunchedEffect(Ajustes.optimizado) { while (!Ajustes.optimizado) { delay(66); reloj += 0.066f } }
    val brinco = remember { Animatable(0f) }; val sacude = remember { Animatable(0f) }
    val espuma = remember { mutableStateListOf<Offset>() }
    var mirar by remember { mutableStateOf(Offset.Zero) }
    var golpes by remember { mutableStateOf(listOf<Pair<String, Long>>()) }
    val banando by rememberUpdatedState(banar); val enjuagar by rememberUpdatedState(alEnjuagar); val arana2 by rememberUpdatedState(arana)
    LaunchedEffect(banar) { if (!banar) espuma.clear() }

    /** Cada parte reacciona distinto; x, y en unidades del dibujo (120 × 104). */
    fun tocar(x: Float, y: Float) {
        if (Cuidados.dormida) { Axo.decirGlobo("Zzz… prende la luz para despertarme", 2500); return }
        val k = if (arana2) 0.86f else 0.78f; val ex = (if (arana2) 20 else 25) * k; val ey = (if (arana2) 43 else 46) * k; val px = abs(x - 60)
        val zona = when { abs(px - ex) < 8 && abs(y - ey) < 8 -> "ojo"; y < 76 * k -> if (px > 44 * k) "lado" else "cabeza"; y < 98 * k -> "panza"; else -> "patas" }
        val ahora = System.currentTimeMillis(); golpes = (golpes + (zona to ahora)).filter { ahora - it.second < 1800 }
        val seguidos = golpes.count { it.first == zona }
        alcance.launch { if (zona == "panza") { repeat(4) { sacude.animateTo(if (it % 2 == 0) 7f else -7f, tween(70)) } } else sacude.snapTo(if (x < 60) 12f else -12f); sacude.animateTo(0f, spring(0.3f, 300f)) }
        when (zona) {
            "ojo" -> { Axo.sentir("enojado", 1300); Axo.decirGlobo("¡Mi ojo!", 1800); Cuidados.rasgo("grunon") }
            "panza" -> if (seguidos >= 4) { golpes = emptyList(); Axo.sentir("festeja", 2500); Axo.decirGlobo("¡Ja, ja, ja! ¡Ya, me haces cosquillas!", 2500); Cuidados.rasgo("jugueton"); Cuidados.acariciar() }
                else { Axo.sentir("feliz", 1200); Axo.decirGlobo("¡Ji, ji!", 1200) }
            "patas" -> { Axo.sentir("feliz", 1000); alcance.launch { brinco.animateTo(-46f, tween(170)); brinco.animateTo(0f, spring(0.4f, 260f)) } }
            else -> if (seguidos >= 5) { golpes = emptyList(); Axo.sentir("mareado", 2600); Axo.decirGlobo("¡Ay, todo me da vueltas!", 2500); Cuidados.rasgo("grunon", 2) }
                else if (Cuidados.personalidad == "grunon") { Axo.sentir("enojado", 1200); Axo.decirGlobo("¡Déjame!", 1500) } else { Axo.sentir("sorpresa", 900); Axo.decirGlobo("¡Ey!", 1000) }
        }
    }

    BoxWithConstraints(modifier.clip(RoundedCornerShape(24.dp))) {
        val anchoM = 150.dp; val altoM = anchoM * 104f / 120f; val ancho = maxWidth; val alto = maxHeight
        FondoCasa(Modifier.fillMaxSize()) { reloj }
        val casa = Cuidados.vida.casa
        fun adorno(l: String) = Cuidados.cat.adornos.find { it.id == casa[l]?.v }
        adorno("arriba")?.let { Dibujo(it.capas, Modifier.align(Alignment.TopCenter).size(alto * 0.22f * it.ancho * 1.35f, alto * 0.22f * 1.35f)) }
        adorno("izq")?.let { Dibujo(it.capas, Modifier.align(Alignment.BottomStart).padding(start = 10.dp, bottom = 12.dp).size(84.dp)) }
        adorno("der")?.let { Dibujo(it.capas, Modifier.align(Alignment.BottomEnd).padding(end = 10.dp, bottom = 12.dp).size(84.dp)) }
        val techo = alto * 0.3f
        if (arana) Canvas(Modifier.fillMaxSize()) { drawLine(Color.White.copy(alpha = 0.9f), Offset(size.width / 2, 0f), Offset(size.width / 2, techo.toPx() + brinco.value.dp.toPx() + 6.dp.toPx()), 1.6.dp.toPx()) }
        Box(Modifier.align(Alignment.TopCenter).offset { IntOffset(0, (techo.toPx() + brinco.value * density + sin(reloj * 1.3f) * 5 * density).roundToInt()) }.size(anchoM, altoM)
            .onGloballyPositioned { alUbicar(it.boundsInRoot()) }
            .pointerInput(Unit) { awaitEachGesture {
                val a = awaitFirstDown(); a.consume(); var camino = 0f; var fin = a.position; val u = size.width / 120f
                while (true) { val ev = awaitPointerEvent(); val ch = ev.changes.firstOrNull() ?: break; if (!ch.pressed) break
                    camino += ch.positionChange().getDistance(); val antes = fin; fin = ch.position; ch.consume()
                    mirar = Offset((fin.x / size.width * 2 - 1).coerceIn(-1f, 1f), (fin.y / size.height * 2 - 1).coerceIn(-1f, 1f))
                    if (banando) {
                        val n = ((fin - antes).getDistance() / (9 * u)).toInt().coerceAtLeast(1)      // rellena el trazo: rápido o lento, la misma espuma
                        for (k in 1..n) { val q = antes + (fin - antes) * (k / n.toFloat())
                            if (espuma.size >= 34 || espuma.lastOrNull()?.let { (it - q).getDistance() < 8.9f * u } == true || q.x !in 0f..size.width.toFloat() || q.y !in 0f..size.height.toFloat()) continue
                            espuma += q
                            if (espuma.size == 34) { Axo.sentir("festeja", 2600); Axo.decirGlobo("¡Rechinando de limpio!", 3000); Cuidados.cambiar { v, t -> v.banar(t) }; alcance.launch { delay(700); espuma.clear(); enjuagar() } } } }
                    else if (camino < 14 * u) continue
                    else if (camino > 60 * u && !Cuidados.dormida) { camino = 15 * u; Axo.sentir("enamorado", 1600); Cuidados.acariciar() } }
                mirar = Offset.Zero
                if (camino < 14 * u && !banando) tocar(a.position.x / u, a.position.y / u)
            } }) {
            Mascota(Modifier.fillMaxSize().graphicsLayer { rotationZ = sacude.value }, animoFijo ?: if (banar && espuma.isNotEmpty()) "feliz" else Axo.animo, Axo.accesorio, mirar, anilla = false)
            Canvas(Modifier.fillMaxSize()) { espuma.forEachIndexed { i, o -> val r = (7 + i * 7 % 6) * size.width / 120f
                drawCircle(Color.White.copy(alpha = 0.82f), r, o); drawCircle(Color(0xFF7DD3FC).copy(alpha = 0.5f), r, o, style = Stroke(r * 0.12f)); drawCircle(Color.White, r * 0.22f, o - Offset(r * 0.35f, r * 0.35f)) } }
        }
        adorno("piso")?.let { Dibujo(it.capas, Modifier.align(Alignment.BottomCenter).offset(x = (-58).dp).padding(bottom = 6.dp).size(46.dp)) }
        if (dormida) Box(Modifier.fillMaxSize().background(Color(0xFF0B1030).copy(alpha = 0.62f)).clickable(null, null) { Axo.decirGlobo("Zzz… prende la luz para despertarme", 2500) })
        if (Axo.globo.isNotEmpty()) Text(Axo.globo, Modifier.align(Alignment.TopCenter).padding(12.dp).clip(RoundedCornerShape(14.dp)).background(MaterialTheme.colorScheme.surface.copy(alpha = 0.92f))
            .padding(horizontal = 12.dp, vertical = 6.dp), fontSize = 13.sp, textAlign = TextAlign.Center)
    }
}

// ---------- minijuegos (mismas reglas que mascota/qml/MascotaJuego.qml) ----------
private class Cae(val comida: Comida?, val x: Float, var y: Float, val v: Float)       // comida = null: chile, quita puntos

@Composable
private fun Juego(cual: String, salir: () -> Unit) {
    var partida by remember { mutableIntStateOf(0) }
    var puntos by remember(partida) { mutableIntStateOf(0) }
    var falta by remember(partida) { mutableFloatStateOf(30f) }
    var final by remember(partida) { mutableStateOf<Pair<Boolean, List<String>>?>(null) }
    var cuadro by remember { mutableIntStateOf(0) }
    var animo by remember(partida) { mutableStateOf("normal") }
    val c = MaterialTheme.colorScheme
    fun acabar() { if (final == null) final = Cuidados.cambiar { v, t -> v.jugar(cual, puntos, t, AxoDatos.hoy(), Random) }.also { Axo.sentir("festeja", 3000) } }
    LaunchedEffect(animo, cuadro / 40) { if (animo != "normal") { delay(500); animo = "normal" } }

    Column(Modifier.fillMaxSize()) {
        Row(Modifier.fillMaxWidth().padding(bottom = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(if (cual == "atrapar") "$puntos " + if (puntos == 1) "punto" else "puntos" else "$puntos°", Modifier.weight(1f), fontSize = 22.sp, fontWeight = FontWeight.Bold, color = c.primary)
            Text("${kotlin.math.ceil(falta).toInt()} s", Modifier.padding(end = 10.dp), fontSize = 16.sp); Boton("Salir") { salir() }
        }
        BoxWithConstraints(Modifier.weight(1f).fillMaxWidth().clip(RoundedCornerShape(24.dp))) {
            val w = maxWidth.value; val h = maxHeight.value; val den = LocalDensity.current.density
            FondoCasa(Modifier.fillMaxSize()) { 0f }
            if (cual == "atrapar") {
                val caen = remember(partida) { ArrayList<Cae>() }
                var x by remember(partida) { mutableFloatStateOf(w / 2) }; val meta = remember(partida) { floatArrayOf(w / 2) }
                LaunchedEffect(partida) { var antes = 0L; var sig = 0.6f
                    while (falta > 0) withFrameNanos { t -> val dt = if (antes == 0L) 0f else minOf(0.05f, (t - antes) / 1e9f); antes = t
                        falta -= dt; val av = 1 - falta / 30; sig -= dt
                        if (sig <= 0) { sig = 0.75f - 0.35f * av; caen += Cae(if (Random.nextFloat() < 0.18f) null else Cuidados.cat.comidas.random(), 24 + Random.nextFloat() * (w - 48), -30f, 160 + 170 * av + Random.nextFloat() * 40) }
                        x += (meta[0] - x) * minOf(1f, dt * 16)
                        val it = caen.iterator(); while (it.hasNext()) { val k = it.next(); k.y += k.v * dt
                            if (k.y in h - 92..h - 36 && abs(k.x - x) < 42) { it.remove(); if (k.comida == null) { puntos = maxOf(0, puntos - 2); animo = "sudando" } else { puntos++; animo = "comiendo" } } else if (k.y > h + 30) it.remove() }
                        cuadro++ }
                    acabar() }
                Box(Modifier.fillMaxSize().pointerInput(partida) { awaitEachGesture { val a = awaitFirstDown(); meta[0] = a.position.x / den
                    while (true) { val e = awaitPointerEvent().changes.firstOrNull() ?: break; if (!e.pressed) break; e.consume(); meta[0] = (e.position.x / den).coerceIn(30f, w - 30f) } } }) {
                    @Suppress("UNUSED_EXPRESSION") cuadro
                    caen.forEach { k -> Dibujo(k.comida?.capas ?: Cuidados.cat.chile, Modifier.offset { cuadro; IntOffset(((k.x - 19) * den).roundToInt(), ((k.y - 19) * den).roundToInt()) }.size(38.dp)) }
                    Mascota(Modifier.offset { IntOffset(((x - 50) * den).roundToInt(), ((h - 92) * den).roundToInt()) }.size(100.dp, 87.dp), animo, "", Offset(0f, -0.8f), anilla = false)
                }
            } else {
                val ang = remember(partida) { floatArrayOf(0.25f, 0f) }                 // ángulo y velocidad
                var pista by remember(partida) { mutableStateOf("Toca cuando pase por abajo") }
                LaunchedEffect(partida) { var antes = 0L
                    while (falta > 0) withFrameNanos { t -> val dt = if (antes == 0L) 0f else minOf(0.05f, (t - antes) / 1e9f); antes = t; falta -= dt
                        repeat(4) { val p = dt / 4; ang[1] += (-9.8f * sin(ang[0]) - 0.15f * ang[1]) * p; ang[0] += ang[1] * p }
                        puntos = maxOf(puntos, minOf(180, (abs(ang[0]) * 180 / PI).toInt())); cuadro++ }
                    acabar() }
                val largo = minOf(h * 0.4f, w * 0.36f); val piv = h * 0.46f; val col = Axo.colores()
                Box(Modifier.fillMaxSize().pointerInput(partida) { awaitEachGesture { awaitFirstDown().consume(); if (falta <= 0) return@awaitEachGesture
                    val abajo = abs(sin(ang[0] / 2)) < 0.22f
                    if (abajo) { ang[1] += (if (ang[1] >= 0) 1 else -1) * 0.55f; pista = "¡Eso!"; animo = "feliz" } else { ang[1] *= 0.85f; pista = "¡A destiempo!"; animo = "sorpresa" } } }) {
                    Canvas(Modifier.fillMaxSize()) { cuadro; val o = Offset(size.width / 2, piv * den); drawLine(col.ojos.copy(alpha = 0.7f), o, o + Offset(sin(ang[0]), cos(ang[0])) * (largo * den), 2.dp.toPx(), StrokeCap.Round); drawCircle(col.branquias, 5.dp.toPx(), o) }
                    Mascota(Modifier.offset { cuadro; IntOffset(((w / 2 + sin(ang[0]) * largo - 42) * den).roundToInt(), ((piv + cos(ang[0]) * largo - 2) * den).roundToInt()) }.size(84.dp, 73.dp)
                        .graphicsLayer { cuadro; transformOrigin = androidx.compose.ui.graphics.TransformOrigin(0.5f, 0.03f); rotationZ = -ang[0] * 180 / PI.toFloat() }, animo, "")
                    Text(pista, Modifier.align(Alignment.TopCenter).padding(12.dp), fontWeight = FontWeight.Bold, color = if (Ajustes.mascota == "arana") c.onSurface else Color.White)
                }
            }
            final?.let { (record, premio) -> Column(Modifier.align(Alignment.Center).clip(RoundedCornerShape(22.dp)).background(c.surface.copy(alpha = 0.95f)).padding(20.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                Text(if (record) "¡Nuevo récord!" else "¡Se acabó!", fontSize = 20.sp, fontWeight = FontWeight.Bold)
                Text(if (cual == "atrapar") "$puntos " + if (puntos == 1) "punto" else "puntos" else "Llegaste a $puntos°", fontSize = 15.sp)
                Text(if (premio.isEmpty()) "Con más puntos ganas comida" else "Ganaste: ${premio.joinToString(", ")}", Modifier.padding(vertical = 8.dp), fontSize = 13.sp, textAlign = TextAlign.Center)
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Boton("Otra vez", activo = true) { partida++ }; Boton("A su casa") { salir() } } } }
        }
    }
}
