package mx.lalo.capa

import android.media.audiofx.Visualizer
import androidx.compose.foundation.Canvas
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.repeatOnLifecycle
import kotlinx.coroutines.awaitCancellation
import kotlin.math.hypot
import kotlin.math.ln
import kotlin.math.pow

/**
 * Ola (ola/ de Linux, ahí con cava): el espectro de lo que suena en el celular. Android lo da con Visualizer sobre la mezcla de salida, que pide el
 * permiso de micrófono aunque no escuche el micrófono. Solo corre mientras algo la dibuja; hay celulares que no la dan (queda en ceros).
 */
object Ola {
    const val BANDAS = 24
    var bandas by mutableStateOf(FloatArray(BANDAS))
    /** Llegó sonido de verdad (si no, se usan las barritas de adorno). */
    var viva by mutableStateOf(false)
    var falla by mutableStateOf("")
    private var v: Visualizer? = null
    private var usan = 0
    private var ultimo = 0L

    fun puede(ctx: android.content.Context) = Ajustes.olaReal && Eco.permitido(ctx)

    /** De la FFT de Visualizer (bytes real, imaginario) a bandas 0..1 repartidas como oye el oído (40 Hz a 12 kHz). */
    fun repartir(fft: ByteArray, ritmo: Int, n: Int = BANDAS): FloatArray {
        val m = fft.size / 2; val hz = ritmo / 2f / m
        fun borde(i: Int) = (40f * (12_000f / 40f).pow(i.toFloat() / n) / hz)
        return FloatArray(n) { i ->
            val a = borde(i).toInt().coerceIn(1, m - 1); val b = borde(i + 1).toInt().coerceIn(a, m - 1)
            var mx = 0f
            for (k in a..b) mx = maxOf(mx, hypot(fft[2 * k].toFloat(), fft[2 * k + 1].toFloat()))
            (ln(1f + mx * (0.6f + 1.4f * i / n)) / ln(1f + 181f)).coerceIn(0f, 1f)
        }
    }

    fun entrar() { if (usan++ > 0) return
        try {
            v = Visualizer(0).apply {
                enabled = false; captureSize = 1024.coerceIn(Visualizer.getCaptureSizeRange()[0], Visualizer.getCaptureSizeRange()[1])
                setDataCaptureListener(object : Visualizer.OnDataCaptureListener {
                    override fun onWaveFormDataCapture(x: Visualizer?, w: ByteArray?, r: Int) {}
                    override fun onFftDataCapture(x: Visualizer?, fft: ByteArray?, r: Int) {
                        val n = repartir(fft ?: return, r / 1000); val antes = bandas
                        // sube rápido y baja suave, como cava
                        bandas = FloatArray(BANDAS) { if (n[it] > antes[it]) antes[it] + (n[it] - antes[it]) * 0.7f else antes[it] * 0.86f }
                        val t = System.currentTimeMillis(); if (n.any { it > 0.08f }) ultimo = t
                        viva = t - ultimo < 1500
                    }
                }, minOf(Visualizer.getMaxCaptureRate(), if (Ajustes.optimizado) 12_000 else 20_000), false, true)
                enabled = true
            }
            falla = ""
        } catch (e: Throwable) { falla = "Este celular no deja ver el sonido"; soltar() }
    }
    fun salir() { usan = (usan - 1).coerceAtLeast(0); if (usan == 0) soltar() }
    private fun soltar() { try { v?.enabled = false; v?.release() } catch (_: Exception) { }; v = null; viva = false; bandas = FloatArray(BANDAS) }
}

/** Enciende el espectro mientras esto esté en pantalla y suene algo. */
@Composable
fun OlaActiva() {
    val ctx = LocalContext.current; val vida = LocalLifecycleOwner.current
    if (Ola.puede(ctx) && Musica.sonando) LaunchedEffect(vida) { vida.repeatOnLifecycle(Lifecycle.State.RESUMED) { Ola.entrar(); try { awaitCancellation() } finally { Ola.salir() } } }
}

@Composable
fun DibujoOla(color: Color, modifier: Modifier) = Canvas(modifier) {
    val b = Ola.bandas; val h = size.height; val paso = size.width / (b.size + 1)
    val linea = Path().apply {
        moveTo(0f, h); var ax = 0f; var ay = h
        for (i in 0..b.size) { val x = paso * (i + 1); val y = if (i < b.size) h - 2f - b[i] * (h - 4f) else h
            quadraticTo(ax, ay, (ax + x) / 2, (ay + y) / 2); ax = x; ay = y }
        lineTo(size.width, h)
    }
    drawPath(Path().apply { addPath(linea); close() }, Brush.verticalGradient(listOf(color.copy(alpha = 0.55f), color.copy(alpha = 0.06f)), 0f, h))
    drawPath(linea, color, style = Stroke(2.dp.toPx()))
    drawLine(color.copy(alpha = 0.35f), Offset(0f, h), Offset(size.width, h), 1.dp.toPx())
}
