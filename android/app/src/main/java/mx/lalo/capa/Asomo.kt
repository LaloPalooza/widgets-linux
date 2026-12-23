package mx.lalo.capa

import android.app.NotificationManager
import android.content.Context
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.delay
import kotlin.math.cos
import kotlin.math.sin
import kotlin.random.Random

enum class Borde { IZQ, DER, ABAJO }

/** Cuándo se asoma la mascota a chismosear (mismas frecuencias que en mascota/qml/MascotaAsomo.qml). */
object Chisme {
    /** Minutos entre una asomada y otra. */
    val LAPSOS = mapOf("poco" to 15..30, "normal" to 5..12, "mucho" to 1..3)
    fun espera(): Long? = LAPSOS[Ajustes.chisme]?.let { (Random.nextLong(it.first * 60_000L, it.last * 60_000L) * if (Cuidados.personalidad == "chismoso") 0.6 else 1.0).toLong() }
    /** Al salir del inicio a otra app, a veces va pronto detrás de ti (segundos en ms); si no, le toca cuando diga espera(). */
    fun pronto(): Long? = when (Ajustes.chisme) { "mucho" -> 8_000L..25_000L; "normal" -> if (Random.nextFloat() < 0.25f) 10_000L..60_000L else null; "poco" -> if (Random.nextFloat() < 0.08f) 15_000L..90_000L else null; else -> null }?.random()
    /** Por qué no saldría sola en este momento; null = sí puede. */
    fun motivo(ctx: Context): String? = when {
        !Ajustes.mostrarAxo -> "está apagada en la isla"
        Axo.animo == "dormido" -> "está dormida"
        Axo.animo == "concentrado" -> "hay un foco corriendo"
        Ajustes.chismeRespeta && ctx.getSystemService(NotificationManager::class.java).currentInterruptionFilter.let { it != NotificationManager.INTERRUPTION_FILTER_ALL && it != NotificationManager.INTERRUPTION_FILTER_UNKNOWN } -> "está activo «No molestar»"
        else -> null
    }
    fun tam(b: Borde): DpSize { val u = unidad(); return if (b == Borde.ABAJO) DpSize(u * 150, u * 84) else DpSize(u * 100, u * 150) }
    fun unidad(): Dp = 92.dp * Ajustes.tamano / 120f
}

/**
 * Solo la cabecita, saliendo de la orilla: asoma los ojos, duda, sale, voltea a ver qué haces y se mete. Si la tocas, se asusta.
 * Medidas en unidades de 1/120 del ancho, como el dibujo.
 */
@Composable
fun Asomado(borde: Borde, alTerminar: () -> Unit) {
    val tam = Chisme.tam(borde); val col = Axo.colores(); val arana = Ajustes.mascota == "arana"
    val sale = remember { Animatable(0f) }; val ladea = remember { Animatable(0f) }
    var mirada by remember { mutableStateOf(Offset.Zero) }; var susto by remember { mutableStateOf(false) }
    val adentro = when (borde) { Borde.IZQ -> Offset(1f, 0f); Borde.DER -> Offset(-1f, 0f); Borde.ABAJO -> Offset(0f, -0.8f) }
    fun angulo() = when (borde) { Borde.IZQ -> 92f - 28f * sale.value; Borde.DER -> -92f + 28f * sale.value; Borde.ABAJO -> 0f } + ladea.value
    LaunchedEffect(Unit) {
        delay(80); mirada = adentro
        sale.animateTo(0.52f, spring(0.75f, 130f)); delay(900)                                    // primero los ojos
        if (Random.nextBoolean()) { sale.animateTo(0.1f, tween(170)); delay(800) }                 // «¡me vieron!»
        sale.animateTo(1f, spring(0.55f, 170f))
        repeat(Random.nextInt(3, 6)) {
            mirada = if (Random.nextFloat() < 0.6f) adentro + Offset(Random.nextFloat() - 0.5f, Random.nextFloat() - 0.5f) else Offset(Random.nextFloat() * 2 - 1, Random.nextFloat() * 2 - 1)
            ladea.animateTo(Random.nextFloat() * 18 - 9, spring(0.6f, 90f)); delay(600L + Random.nextLong(900))
        }
        sale.animateTo(0f, tween(340)); alTerminar()
    }
    LaunchedEffect(susto) { if (susto) { delay(280); sale.animateTo(0f, tween(150)); alTerminar() } }
    Box(Modifier.size(tam).clipToBounds().pointerInput(Unit) { detectTapGestures { if (!susto) Cuidados.rasgo("chismoso"); susto = true } }) {
        Mascota(Modifier.wrapContentSize(Alignment.TopStart, unbounded = true).size(Chisme.unidad() * 120, Chisme.unidad() * 104).graphicsLayer {
            val u = size.width / 120f; val s = sale.value
            // el cuello es el que va pegado a la orilla
            transformOrigin = TransformOrigin(0.5f, 60f / 104f)
            val fuera = 4f + (1 - s) * 78f
            val x = when (borde) { Borde.IZQ -> -fuera; Borde.DER -> 100f + fuera; Borde.ABAJO -> 75f }
            val y = if (borde == Borde.ABAJO) 84f + fuera else 75f
            translationX = (x - 60f) * u; translationY = (y - 60f) * u; rotationZ = angulo()
        }, if (susto) "sorpresa" else if (Axo.animo == "musica") "musica" else "normal", Axo.accesorio.takeIf { it !in listOf("cafe", "taco", "chela") } ?: "",
            // la mirada va en la pantalla; el dibujo está girado
            mirada = Math.toRadians(-angulo().toDouble()).let { a -> Offset((mirada.x * cos(a) - mirada.y * sin(a)).toFloat().coerceIn(-1f, 1f), (mirada.x * sin(a) + mirada.y * cos(a)).toFloat().coerceIn(-1f, 1f)) },
            colores = col, cuelga = false)
        // manitas agarradas de la orilla (de lado, solo la de abajo: la otra le tapa un ojo)
        Canvas(Modifier.fillMaxSize()) {
            val u = size.width / (if (borde == Borde.ABAJO) 150f else 100f); val k = ((sale.value - 0.2f) / 0.3f).coerceIn(0f, 1f)
            val color = if (arana) col.branquias else col.cuerpo; val linea = col.ojos.copy(alpha = 0.3f)
            val giro = when (borde) { Borde.ABAJO -> 0f; Borde.IZQ -> 90f; Borde.DER -> -90f }
            val base = when (borde) { Borde.ABAJO -> Offset(75f, 84f); Borde.IZQ -> Offset(0f, 75f); Borde.DER -> Offset(100f, 75f) } * u
            if (k > 0f) rotate(giro, base) { for (lado in when (borde) { Borde.ABAJO -> listOf(-1, 1); Borde.IZQ -> listOf(1); Borde.DER -> listOf(-1) }) for (n in -1..1) {
                val alto = (if (n == 0) 11f else 9f) * k
                val o = base + Offset(lado * 33f + n * 6.6f - 3.2f, -alto) * u; val t = Size(6.4f * u, 20f * u); val r = CornerRadius(3.2f * u)
                drawRoundRect(color, o, t, r); drawRoundRect(linea, o, t, r, style = Stroke(maxOf(1f, 0.9f * u)))
            } }
        }
    }
}
