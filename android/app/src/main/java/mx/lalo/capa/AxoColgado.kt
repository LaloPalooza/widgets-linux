package mx.lalo.capa

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.withFrameNanos
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.positionChange
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.hypot
import kotlin.math.sin
import kotlin.random.Random

/**
 * Axo colgando del centro de la barra (mascota/qml/Mascota.qml): se columpia, se arrastra, se marea si lo mueves fuerte,
 * mira hacia tu dedo, y con un toque abre su panel. Doble toque: se enamora. Cinco toques seguidos: se enoja.
 */
@Composable
fun AxoColgado(dedo: Offset?, alAbrir: () -> Unit) {
    val d = LocalDensity.current
    val ancho = 92.dp * Ajustes.tamano
    val alto = ancho * (104f / 120f)
    val largo = Ajustes.hilo.dp
    val anchoPx = with(d) { ancho.toPx() }; val altoPx = with(d) { alto.toPx() }; val largoPx = with(d) { largo.toPx() }
    val L = largoPx + altoPx * 0.45f            // del clavo al centro del ajolote

    var angulo by remember { mutableFloatStateOf(0f) }
    var vel by remember { mutableFloatStateOf(0f) }
    var arrastrando by remember { mutableStateOf(false) }
    var raiz by remember { mutableStateOf(Offset.Zero) }      // posición del clavo en la pantalla
    val bajada = remember { Animatable(0f) }
    val brinco = remember { Animatable(0f) }
    val alcance = rememberCoroutineScope()
    val arana = Ajustes.mascota == "arana"
    // «abajo» según el celular: ahí descansa el péndulo
    val incl = rememberInclinacion(Ajustes.inclinar && !Axo.panelAbierto && !Axo.escondido) { vel += if (Random.nextBoolean()) 5f else -5f; Axo.sentir("mareado", 2200) }
    var miradaAzar by remember { mutableStateOf(Offset.Zero) }
    var toques by remember { mutableStateOf(listOf<Long>()) }
    var ultimoToque by remember { mutableLongStateOf(0L) }

    // Se baja al iniciar y se sube cuando su panel está abierto
    LaunchedEffect(Axo.panelAbierto || Axo.escondido) {
        if (Axo.panelAbierto || Axo.escondido) bajada.animateTo(0f, tween(260))
        else { delay(150); bajada.animateTo(1f, spring(dampingRatio = 0.45f, stiffness = Spring.StiffnessLow)); vel += 1.2f }
    }
    // Física de péndulo
    LaunchedEffect(Unit) {
        var antes = 0L
        while (true) {
            // quieto: no se piden cuadros hasta que algo lo mueva
            if (!arrastrando && angulo == incl.floatValue && vel == 0f) { antes = 0L; delay(60); continue }
            withFrameNanos { t ->
            val dt = if (antes == 0L) 0.016f else ((t - antes) / 1e9f).coerceAtMost(0.05f); antes = t
            if (!arrastrando) {
                val amort = if (Ajustes.optimizado) 2.6f else 1.5f
                val acc = -(2600f / (L / d.density)) * sin(angulo - incl.floatValue) - amort * vel
                vel += acc * dt; angulo += vel * dt
                if (abs(angulo - incl.floatValue) < 0.004f && abs(vel) < 0.015f) { angulo = incl.floatValue; vel = 0f }
            }
            }
        }
    }
    // Brisa: de vez en cuando se mece solo
    LaunchedEffect(Ajustes.columpio) {
        while (Ajustes.columpio) { delay(6000L + Random.nextLong(9000)); if (arrastrando) continue
            // la arañita a veces trepa por su hilo y vuelve a bajar
            if (Ajustes.mascota == "arana" && Random.nextFloat() < 0.4f && Axo.animo == "normal") { brinco.animateTo(1.6f, tween(700)); delay(500); brinco.animateTo(0f, spring(0.5f, Spring.StiffnessLow)) }
            else vel += (Random.nextFloat() - 0.5f) * 0.5f }
    }
    // Mirada al azar si no hay dedo
    LaunchedEffect(Unit) {
        while (true) { delay(1800L + Random.nextLong(2600)); miradaAzar = if (Random.nextFloat() < 0.35f) Offset.Zero
            else Offset(Random.nextFloat() * 2 - 1, Random.nextFloat() * 1.4f - 0.4f) }
    }
    val animo = Axo.animo
    LaunchedEffect(animo) {
        if (animo == "festeja") repeat(4) { brinco.animateTo(1f, tween(140)); brinco.animateTo(0f, tween(180)) }
    }

    // centro del ajolote en pantalla (para mirar al dedo y para saber si lo tocaste)
    val centro = raiz + Offset(sin(angulo) * L, cos(angulo) * L * bajada.value)
    val mirada = if (Ajustes.seguirDedo && dedo != null)
        ((dedo - centro) / 260f).let { Offset(it.x.coerceIn(-1f, 1f), it.y.coerceIn(-1f, 1f)) } else miradaAzar

    fun tocar() {
        val ahora = System.currentTimeMillis()
        toques = (toques + ahora).filter { ahora - it < 1500 }
        if (animo == "dormido") Axo.sentir("sorpresa", 2500)
        when {
            toques.size >= 5 -> { Axo.sentir("enojado", 3000); Axo.decirGlobo("¡Ya, ya!", 2500); toques = emptyList() }
            ahora - ultimoToque < 320 -> { Axo.sentir("enamorado", 3000); vel += 1.5f }
            else -> alcance.launch { delay(330); if (System.currentTimeMillis() - ultimoToque >= 320 && toques.size < 5) alAbrir() }
        }
        ultimoToque = ahora
    }

    Box(Modifier.width(ancho * 1.5f).height(largo + alto + 4.dp)
        .onGloballyPositioned { raiz = it.positionInRoot() + Offset(it.size.width / 2f, 0f) }
        .pointerInput(L) {
            awaitEachGesture {
                val abajo = awaitFirstDown(requireUnconsumed = false)
                val piv = Offset(size.width / 2f, 0f)
                val c = piv + Offset(sin(angulo) * L, cos(angulo) * L * bajada.value)
                if (hypot(abajo.position.x - c.x, abajo.position.y - c.y) > anchoPx * 0.75f || bajada.value < 0.5f) return@awaitEachGesture
                abajo.consume()
                var movio = false; var ultimo = abajo.position; var tUlt = abajo.uptimeMillis; var vAng = 0f
                while (true) {
                    val ev = awaitPointerEvent(); val ch = ev.changes.firstOrNull() ?: break
                    if (!ch.pressed) break
                    if (!movio && (ch.position - abajo.position).getDistance() > 12f) { movio = true; arrastrando = true }
                    if (movio) {
                        val p = ch.position - piv
                        val nuevo = atan2(p.x, p.y.coerceAtLeast(1f)).coerceIn(-1.4f, 1.4f)
                        val dt = ((ch.uptimeMillis - tUlt) / 1000f).coerceAtLeast(0.001f)
                        vAng = (nuevo - angulo) / dt; angulo = nuevo; tUlt = ch.uptimeMillis; ultimo = ch.position
                        ch.consume()
                    }
                    if (ch.positionChange() != Offset.Zero) ch.consume()
                }
                if (movio) {
                    arrastrando = false; vel = vAng.coerceIn(-8f, 8f)
                    if (abs(angulo) > 0.7f || abs(vel) > 6f) { Axo.sentir("mareado", 2500) }
                } else tocar()
            }
        }) {
        // Cadena + ajolote (gira alrededor del clavo)
        Column(Modifier.align(Alignment.TopCenter)
            .graphicsLayer {
                alpha = bajada.value.coerceIn(0f, 1f)
                rotationZ = -Math.toDegrees(angulo.toDouble()).toFloat()
                transformOrigin = TransformOrigin(0.5f, 0f)
                translationY = -(largoPx + altoPx + 40.dp.toPx()) * (1 - bajada.value) - brinco.value * 10.dp.toPx()
            }, horizontalAlignment = Alignment.CenterHorizontally) {
            val col = Axo.colores()
            Canvas(Modifier.size(8.dp, largo + 2.dp)) {
                val x = size.width / 2
                if (arana) {          // hilo de telaraña
                    drawLine(Color.Black.copy(alpha = 0.25f), Offset(x + 1f, 0f), Offset(x + 1f, size.height), 2.4.dp.toPx())
                    drawLine(Color.White.copy(alpha = 0.95f), Offset(x, 0f), Offset(x, size.height), 1.4.dp.toPx())
                } else if (Ajustes.tipoHilo == "cadena") {
                    var y = 2f; val paso = 7.dp.toPx()
                    while (y < size.height) { drawCircle(col.branquias.oscuro(1.25f), 2.2.dp.toPx(), Offset(x, y)); y += paso }
                } else drawLine(col.ojos.copy(alpha = 0.55f), Offset(x, 0f), Offset(x, size.height), 1.6.dp.toPx(), StrokeCap.Round)
            }
            Mascota(Modifier.size(ancho, alto).offset(y = (-2).dp), animo, Axo.accesorio, mirada, col, mece = { (vel * 0.22f).coerceIn(-1f, 1f) })
        }
    }
}
