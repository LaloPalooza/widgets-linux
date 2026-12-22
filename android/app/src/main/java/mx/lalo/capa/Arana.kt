package mx.lalo.capa

import android.content.Context
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.MutableFloatState
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.sqrt

/** Personajes que pueden colgar de la isla. Para agregar otro: una fila aquí y su cuerpo en Ajolote.kt (la cara se comparte). */
val PERSONAJES = listOf("arana" to "Arañita", "ajolote" to "Ajolote")

object Inclinacion {
    /**
     * Hacia dónde es «abajo» en la pantalla, en radianes (0 = celular derecho, + = hacia la derecha). gx y gy son las del acelerómetro
     * (x a la derecha, y hacia arriba). Acostado en la mesa casi no hay gravedad en la pantalla: por eso el mínimo, para que no brinque.
     */
    fun angulo(gx: Float, gy: Float) = atan2(-gx, gy.coerceAtLeast(3f)).coerceIn(-1f, 1f)
    fun sacudida(x: Float, y: Float, z: Float) = sqrt(x * x + y * y + z * z) > 24f
}

/** Escucha el acelerómetro solo mientras la capa está al frente y la mascota se ve. */
@Composable
fun rememberInclinacion(activa: Boolean, alSacudir: () -> Unit): MutableFloatState {
    val ctx = LocalContext.current; val dueno = LocalLifecycleOwner.current
    val angulo = remember { mutableFloatStateOf(0f) }
    DisposableEffect(activa, dueno) {
        val sm = ctx.getSystemService(Context.SENSOR_SERVICE) as SensorManager
        val sensor = if (activa) sm.getDefaultSensor(Sensor.TYPE_ACCELEROMETER) else null
        var suave = angulo.floatValue; var ultima = 0L
        val oido = object : SensorEventListener {
            override fun onAccuracyChanged(s: Sensor?, p: Int) {}
            override fun onSensorChanged(e: SensorEvent) {
                suave += (Inclinacion.angulo(e.values[0], e.values[1]) - suave) * 0.35f
                if (abs(suave - angulo.floatValue) > 0.02f) angulo.floatValue = suave      // el ruido del sensor no gasta cuadros
                val t = System.currentTimeMillis()
                if (Inclinacion.sacudida(e.values[0], e.values[1], e.values[2]) && t - ultima > 2500) { ultima = t; alSacudir() }
            }
        }
        val obs = LifecycleEventObserver { _, ev -> when (ev) {
            Lifecycle.Event.ON_RESUME -> if (sensor != null) sm.registerListener(oido, sensor, SensorManager.SENSOR_DELAY_UI)
            Lifecycle.Event.ON_PAUSE -> sm.unregisterListener(oido)
            else -> {} } }
        dueno.lifecycle.addObserver(obs)       // si ya está al frente, le llega ON_RESUME de inmediato
        if (!activa) angulo.floatValue = 0f
        onDispose { dueno.lifecycle.removeObserver(obs); sm.unregisterListener(oido) }
    }
    return angulo
}

/** Lo que va detrás de la cara: abdomen, ocho patas y cabeza peludita. Mismas unidades que el ajolote (1/120 del ancho). */
fun DrawScope.cuerpoArana(u: Float, animo: String, col: Axo.Colores, linea: Color?, ondea: Float, mece: Float, sostiene: Boolean, cae: Float = 0f) {
    val pata = col.branquias
    // Abdomen, con su manchita de corazón
    val ab = Offset((60 - mece * 6) * u, 78 * u)
    drawOval(col.cuerpo.oscuro(1.12f), Offset(ab.x - 25 * u, ab.y - 19 * u), Size(50 * u, 40 * u))
    if (linea != null) drawOval(linea, Offset(ab.x - 25 * u, ab.y - 19 * u), Size(50 * u, 40 * u), style = Stroke(maxOf(1f, u)))
    val h = Offset(ab.x, ab.y + 13 * u)
    drawPath(Path().apply { moveTo(h.x, h.y + 5 * u); cubicTo(h.x - 8 * u, h.y, h.x - 5 * u, h.y - 6 * u, h.x, h.y - 2 * u); cubicTo(h.x + 5 * u, h.y - 6 * u, h.x + 8 * u, h.y, h.x, h.y + 5 * u) }, pata)
    // Patas: cuatro por lado, con rodilla arriba y la punta hacia abajo; se quedan atrás cuando se mece
    for (i in 0 until 8) {
        val lado = if (i < 4) -1f else 1f; val n = i % 4
        val fiesta = animo == "festeja" && n == 0
        val vaiven = ondea * (if (n % 2 == 0) 2.2f else -2.2f) - cae * (5f + n)
        val x0 = 60 + lado * (34 - n * 3); val y0 = 44f + n * 8
        val rx = 60 + lado * (58 - n * 1.5f) - mece * 5; val ry = (if (fiesta) 26f else 21f + n * 15.5f) + vaiven
        val recoge = if (sostiene && lado > 0 && n == 2) -8f else 0f
        val px = 60 + lado * (68 - n * 4.5f + recoge) - mece * 11; val py = if (fiesta) 2f + ondea * 5 else 50f + n * 16 + vaiven * 1.6f
        val p = Path().apply { moveTo(x0 * u, y0 * u); quadraticTo((rx - lado * 7) * u, (ry - 3) * u, rx * u, ry * u); quadraticTo((rx + lado * 7) * u, (ry + (py - ry) * 0.4f) * u, px * u, py * u) }
        if (linea != null) drawPath(p, linea, style = Stroke(7f * u, cap = StrokeCap.Round, join = StrokeJoin.Round))
        drawPath(p, pata, style = Stroke(5.4f * u, cap = StrokeCap.Round, join = StrokeJoin.Round))
        drawCircle(pata.claro(1.25f), 3.6f * u, Offset(px * u, py * u))       // calcetín
    }
    // Pelitos en la coronilla
    for (k in -2..2) {
        val x = 60f + k * 7
        drawLine(col.cuerpo.oscuro(1.15f), Offset(x * u, (13 + k * k * 0.8f) * u), Offset((x + k * 2.4f - mece * 4) * u, (4.5f + k * k * 1.3f) * u), 3.4f * u, StrokeCap.Round)
    }
}

/** Los dos ojitos extra de arriba y los colmillitos. */
fun DrawScope.caraArana(u: Float, col: Axo.Colores, cerrados: Boolean, mirada: Offset, colmillos: Boolean) {
    for (x in listOf(49f, 71f)) {
        val c = Offset((x + mirada.x * 1.4f) * u, (22 + mirada.y) * u)
        if (cerrados) drawLine(col.ojos, c - Offset(3 * u, 0f), c + Offset(3 * u, 0f), 2 * u, StrokeCap.Round)
        else { drawCircle(col.ojos, 4.2f * u, c); drawCircle(Color.White, 1.5f * u, c + Offset(1.3f * u, -1.4f * u)) }
    }
    if (colmillos) for (s in listOf(-1f, 1f)) drawRoundRect(Color.White, Offset((60 + s * 4.2f - 1.5f) * u, 61.2f * u), Size(3 * u, 4.4f * u), CornerRadius(1.5f * u))
}
