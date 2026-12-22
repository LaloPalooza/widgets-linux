package mx.lalo.capa

import kotlin.math.PI
import kotlin.math.abs
import kotlin.math.atan2
import kotlin.math.cos
import kotlin.math.exp
import kotlin.math.hypot
import kotlin.math.sin

/**
 * Física de la mascota (sin nada de Android: se prueba en CuerdaTest). La misma está en mascota/qml/Cuerda.qml.
 * Son tres cosas encadenadas, en dp y segundos, con (0, 0) en el clavo y +y hacia abajo:
 *  1. el peso cuelga de un hilo elástico: si se estira, rebota; si lo empujas hacia arriba, el hilo se afloja y cae;
 *  2. el cuerpo es otro péndulo colgado de la anilla: gira con su propia inercia, no pegado al hilo;
 *  3. branquias, cola y patas van con resorte: se quedan atrás y luego se pasan un poquito.
 */
class Cuerda(var largo: Float) {
    companion object { const val G = 2600f; const val PUNTOS = 9; private const val H = 1f / 240f }

    var x = 0f; var y = largo; var vx = 0f; var vy = 0f
    /** Giro del cuerpo: 0 = derecho, + = los pies hacia la derecha. */
    var giro = 0f; var vGiro = 0f
    /** -1..1: hacia dónde se quedan atrás las partes sueltas. */
    var mece = 0f; private var vMece = 0f
    /** + se estira a lo alto, - se aplasta. */
    var estira = 0f; private var vEstira = 0f
    /** -1..1: + va cayendo (las branquias se levantan). */
    var cae = 0f
    var viento = 0f
    var hiloX = FloatArray(PUNTOS); var hiloY = FloatArray(PUNTOS) { largo * it / (PUNTOS - 1) }
    private val antesX = FloatArray(PUNTOS); private val antesY = hiloY.copyOf()
    private var resto = 0f

    val quieta get() = abs(vx) + abs(vy) < 1.2f && abs(vGiro) < 0.02f && abs(vMece) < 0.02f && abs(mece) < 0.01f && abs(viento) < 1f

    fun soltarDesde(px: Float, py: Float) {
        x = px; y = py; vx = 0f; vy = 0f; giro = 0f; vGiro = 0f; mece = 0f; vMece = 0f; estira = 0f; vEstira = 0f
        for (i in 0 until PUNTOS) { hiloX[i] = px * i / (PUNTOS - 1); hiloY[i] = py * i / (PUNTOS - 1); antesX[i] = hiloX[i]; antesY[i] = hiloY[i] }
    }

    /** Avanza dt segundos. inclina = hacia dónde es «abajo»; (mx, my) = a dónde la jala el dedo, o NaN. */
    fun avanzar(dt: Float, inclina: Float = 0f, mx: Float = Float.NaN, my: Float = Float.NaN, aire: Float = 0.8f) {
        resto += dt.coerceAtMost(0.05f)
        while (resto >= H) { resto -= H; paso(inclina, mx, my, aire) }
    }

    private fun paso(inclina: Float, mx: Float, my: Float, aire: Float) {
        val gx = sin(inclina) * G; val gy = cos(inclina) * G
        var ax = gx + viento; var ay = gy
        viento *= exp(-H * 1.6f)
        val d = hypot(x, y).coerceAtLeast(0.01f); val ux = x / d; val uy = y / d
        if (d > largo) {                       // el hilo solo jala, nunca empuja
            val t = 900f * (d - largo) + 13f * (vx * ux + vy * uy)
            if (t > 0) { ax -= ux * t; ay -= uy * t }
        }
        if (!mx.isNaN()) { ax += (mx - x) * 2200f - vx * 80f; ay += (my - y) * 2200f - vy * 80f }
        // lo que «siente» el cuerpo: gravedad menos su aceleración. Es lo que lo endereza o lo voltea
        val sx = gx - ax; val sy = gy - ay
        vx += ax * H; vy += ay * H
        val f = exp(-aire * H); vx *= f; vy *= f
        x += vx * H; y += vy * H
        val s = hypot(sx, sy).coerceAtMost(3f * G)
        val hacia = if (s > 1f) atan2(sx, sy) else giro
        var dif = giro - hacia; while (dif > PI) dif -= 2 * PI.toFloat(); while (dif < -PI) dif += 2 * PI.toFloat()
        vGiro += (-(s / 34f) * sin(dif) - 3.4f * vGiro - 6f * giro) * H
        vGiro = vGiro.coerceIn(-22f, 22f); giro += vGiro * H
        // partes con resorte
        val meta = (vx / 380f + vGiro * 0.14f).coerceIn(-1.3f, 1.3f)
        vMece += ((meta - mece) * 170f - vMece * 7.5f) * H; mece = (mece + vMece * H).coerceIn(-1.6f, 1.6f)
        val mEst = ((s / G - 1f) * 0.05f).coerceIn(-0.06f, 0.09f)
        vEstira += ((mEst - estira) * 420f - vEstira * 15f) * H; estira += vEstira * H
        cae += ((vy / 520f).coerceIn(-1f, 1f) - cae) * 9f * H
        hilo(gx, gy, d)
    }

    /** El hilo que se ve: puntos ligeros entre el clavo y la anilla; con la cuerda floja se curva. */
    private fun hilo(gx: Float, gy: Float, d: Float) {
        val n = PUNTOS - 1
        for (i in 1 until n) {
            val nx = hiloX[i] + (hiloX[i] - antesX[i]) * 0.985f + gx * H * H; val ny = hiloY[i] + (hiloY[i] - antesY[i]) * 0.985f + gy * H * H
            antesX[i] = hiloX[i]; antesY[i] = hiloY[i]; hiloX[i] = nx; hiloY[i] = ny
        }
        hiloX[0] = 0f; hiloY[0] = 0f; hiloX[n] = x; hiloY[n] = y
        val seg = maxOf(largo, d) / n
        repeat(10) { for (i in 0 until n) {
            val ex = hiloX[i + 1] - hiloX[i]; val ey = hiloY[i + 1] - hiloY[i]; val e = hypot(ex, ey).coerceAtLeast(0.001f)
            if (e <= seg) continue
            val c = (e - seg) / e; val a = if (i == 0) 0f else if (i == n - 1) 1f else 0.5f
            hiloX[i] += ex * c * a; hiloY[i] += ey * c * a
            val b = 1f - a
            if (i + 1 < n) { hiloX[i + 1] -= ex * c * b; hiloY[i + 1] -= ey * c * b }
        } }
    }
}
