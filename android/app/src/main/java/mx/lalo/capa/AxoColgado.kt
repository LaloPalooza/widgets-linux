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
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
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
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.translate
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
import kotlin.math.cos
import kotlin.math.exp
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
    val alcance = rememberCoroutineScope()
    val arana = Ajustes.mascota == "arana"
    val f = remember { Cuerda(Ajustes.hilo).also { it.soltarDesde(3f, 2f) } }      // en dp
    var cuadro by remember { mutableIntStateOf(0) }           // cambia con cada paso de la física
    var arrastrando by remember { mutableStateOf(false) }
    val meta = remember { floatArrayOf(Float.NaN, Float.NaN) }  // a dónde la jala el dedo
    var raiz by remember { mutableStateOf(Offset.Zero) }      // posición del clavo en la pantalla
    val bajada = remember { Animatable(0f) }                  // 0 = guardado arriba
    val trepa = remember { Animatable(1f) }                   // la arañita recoge su hilo
    val panza = altoPx / d.density * 0.45f                    // de la anilla al centro del cuerpo, dp
    val incl = rememberInclinacion(Ajustes.inclinar && !Axo.panelAbierto && !Axo.escondido) { f.vx += if (Random.nextBoolean()) 620f else -620f; f.vy -= 260f; Axo.sentir("mareado", 2200) }
    var miradaAzar by remember { mutableStateOf(Offset.Zero) }
    var toques by remember { mutableStateOf(listOf<Long>()) }
    var ultimoToque by remember { mutableLongStateOf(0L) }

    // Se deja caer al iniciar (rebota en su hilo) y se sube cuando su panel está abierto
    LaunchedEffect(Axo.panelAbierto || Axo.escondido || Axo.deChisme) {
        if (Axo.panelAbierto || Axo.escondido || Axo.deChisme) bajada.animateTo(0f, tween(240))
        else { delay(150); f.soltarDesde(if (Random.nextBoolean()) 5f else -5f, 2f); f.vGiro = Random.nextFloat() * 3 - 1.5f; bajada.snapTo(1f) }
    }
    LaunchedEffect(Unit) {
        var antes = 0L; var calma = 0; var inclAntes = 9f
        while (true) {
            val guardada = bajada.value == 0f
            // quieta un rato: no se piden cuadros hasta que algo la mueva
            if (guardada || (calma > 24 && !arrastrando && f.quieta && abs(incl.floatValue - inclAntes) < 0.006f && f.largo == Ajustes.hilo * trepa.value)) { antes = 0L; delay(50); continue }
            withFrameNanos { t ->
                val dt = if (antes == 0L) 0.016f else (t - antes) / 1e9f; antes = t
                f.largo = Ajustes.hilo * trepa.value
                f.avanzar(dt, incl.floatValue, meta[0], meta[1], if (Ajustes.optimizado) 1.6f else 0.75f)
                calma = if (f.quieta) calma + 1 else 0
                if (calma > 24) inclAntes = incl.floatValue
                cuadro++
            }
        }
    }
    // Brisa: de vez en cuando se mece sola
    LaunchedEffect(Ajustes.columpio) {
        while (Ajustes.columpio) { delay((6000L + Random.nextLong(9000)) / if (Cuidados.personalidad == "jugueton") 2 else 1); if (arrastrando || bajada.value < 1f) continue
            // la arañita a veces trepa por su hilo y vuelve a bajar
            if (Ajustes.mascota == "arana" && Random.nextFloat() < 0.4f && Axo.animo == "normal") { trepa.animateTo(0.35f, tween(900)); delay(500); trepa.animateTo(1f, tween(260)) }
            else f.viento = (if (Random.nextBoolean()) 1 else -1) * (140f + Random.nextFloat() * 260f) }
    }
    // Mirada al azar si no hay dedo
    LaunchedEffect(Unit) {
        while (true) { delay(1800L + Random.nextLong(2600)); miradaAzar = if (Random.nextFloat() < 0.35f) Offset.Zero
            else Offset(Random.nextFloat() * 2 - 1, Random.nextFloat() * 1.4f - 0.4f) }
    }
    val animo = Axo.animo
    LaunchedEffect(animo) {
        if (animo == "festeja") repeat(4) { f.vy = -330f; f.vGiro += if (it % 2 == 0) 5f else -5f; delay(420) }
        else if (animo == "sorpresa") f.vy = -220f
    }

    // centro del cuerpo respecto al clavo, en px
    fun centro() = Offset(f.x + sin(f.giro) * panza, f.y + cos(f.giro) * panza) * d.density
    val mirada = if (Ajustes.seguirDedo && dedo != null)
        ((dedo - raiz - centro()) / 260f).let { Offset(it.x.coerceIn(-1f, 1f), it.y.coerceIn(-1f, 1f)) } else miradaAzar

    fun tocar() {
        val ahora = System.currentTimeMillis()
        toques = (toques + ahora).filter { ahora - it < 1500 }
        if (animo == "dormido") Axo.sentir("sorpresa", 2500)
        when {
            toques.size >= 5 -> { Axo.sentir("enojado", 3000); Axo.decirGlobo("¡Ya, ya!", 2500); Cuidados.rasgo("grunon"); toques = emptyList() }
            ahora - ultimoToque < 320 -> { Axo.sentir("enamorado", 3000); Cuidados.acariciar(); f.vy = -300f; f.vGiro += 4f }
            else -> alcance.launch { delay(330); if (System.currentTimeMillis() - ultimoToque >= 320 && toques.size < 5) alAbrir() }
        }
        ultimoToque = ahora
    }

    Box(Modifier.width(ancho * 1.5f).height(largo + alto + 4.dp)
        .onGloballyPositioned { raiz = it.positionInRoot() + Offset(it.size.width / 2f, 0f) }
        .pointerInput(panza) {
            awaitEachGesture {
                val abajo = awaitFirstDown(requireUnconsumed = false)
                val piv = Offset(size.width / 2f, 0f)
                val c = piv + centro()
                if (hypot(abajo.position.x - c.x, abajo.position.y - c.y) > anchoPx * 0.75f || bajada.value < 0.5f) return@awaitEachGesture
                abajo.consume()
                var movio = false; val agarre = abajo.position - piv - Offset(f.x, f.y) * d.density
                while (true) {
                    val ev = awaitPointerEvent(); val ch = ev.changes.firstOrNull() ?: break
                    if (!ch.pressed) break
                    if (!movio && (ch.position - abajo.position).getDistance() > 12f) { movio = true; arrastrando = true }
                    if (movio) {
                        // el hilo es elástico: da de sí cada vez menos entre más lo jalas
                        val p = (ch.position - piv - agarre) / d.density; val r = hypot(p.x, p.y).coerceAtLeast(1f)
                        val tope = if (r > f.largo) f.largo + 170f * (1 - exp(-(r - f.largo) / 170f)) else r
                        meta[0] = p.x / r * tope; meta[1] = p.y / r * tope
                    }
                    if (movio || ch.positionChange() != Offset.Zero) ch.consume()
                }
                if (movio) {
                    val jalon = hypot(f.x, f.y) / f.largo.coerceAtLeast(1f)
                    arrastrando = false; meta[0] = Float.NaN; meta[1] = Float.NaN
                    if (hypot(f.vx, f.vy) > 650f || jalon > 2.4f) Axo.sentir("mareado", 2500)
                } else { f.vGiro += if (abajo.position.x < c.x) 3f else -3f; tocar() }
            }
        }) {
        val col = Axo.colores()
        val sube = { -(largoPx + altoPx + 60.dp.toPx(d.density)) * (1 - bajada.value) }
        // Hilo: sigue los puntos de la cuerda, así que se curva cuando se afloja
        Canvas(Modifier.fillMaxSize().graphicsLayer { translationY = sube(); alpha = bajada.value.coerceIn(0f, 1f) }) {
            @Suppress("UNUSED_EXPRESSION") cuadro
            val m = size.width / 2; val n = Cuerda.PUNTOS
            fun p(i: Int) = Offset(m + f.hiloX[i] * density, f.hiloY[i] * density)
            if (!arana && Ajustes.tipoHilo == "cadena") {
                val paso = 7.dp.toPx(); var falta = 0f
                for (i in 0 until n - 1) { val a = p(i); val b = p(i + 1); val l = (b - a).getDistance().coerceAtLeast(0.01f)
                    while (falta < l) { drawCircle(col.branquias.oscuro(1.25f), 2.2.dp.toPx(), a + (b - a) * (falta / l)); falta += paso }; falta -= l }
            } else {
                val r = Path().apply { moveTo(p(0).x, p(0).y); for (i in 1 until n - 1) { val a = p(i); val b = (a + p(i + 1)) / 2f; quadraticTo(a.x, a.y, b.x, b.y) }; lineTo(p(n - 1).x, p(n - 1).y) }
                if (arana) { translate(1f, 1f) { drawPath(r, Color.Black.copy(alpha = 0.25f), style = Stroke(2.4.dp.toPx(), cap = StrokeCap.Round)) }
                    drawPath(r, Color.White.copy(alpha = 0.95f), style = Stroke(1.4.dp.toPx(), cap = StrokeCap.Round)) }
                else drawPath(r, col.ojos.copy(alpha = 0.55f), style = Stroke(1.6.dp.toPx(), cap = StrokeCap.Round))
            }
        }
        Mascota(Modifier.align(Alignment.TopCenter).size(ancho, alto).graphicsLayer {
            @Suppress("UNUSED_EXPRESSION") cuadro
            alpha = bajada.value.coerceIn(0f, 1f)
            transformOrigin = TransformOrigin(0.5f, 0.03f)
            translationX = f.x * density; translationY = (f.y - 2f) * density + sube()
            rotationZ = -Math.toDegrees(f.giro.toDouble()).toFloat()
            scaleX = 1f - f.estira * 0.8f; scaleY = 1f + f.estira
        }, animo, Axo.accesorio, mirada, col, mece = { cuadro; f.mece }, cae = { f.cae })
    }
}

private fun androidx.compose.ui.unit.Dp.toPx(densidad: Float) = value * densidad
