package mx.lalo.capa

import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.rotate
import kotlin.math.hypot

/** Una branquia: tallo curvo que se adelgaza y plumitas a los dos lados, más largas a la mitad. */
private fun DrawScope.branquia(u: Float, b: Offset, c: Offset, p: Offset, tallo: Color, pluma: Color) {
    fun en(t: Float) = Offset((1 - t) * (1 - t) * b.x + 2 * (1 - t) * t * c.x + t * t * p.x, (1 - t) * (1 - t) * b.y + 2 * (1 - t) * t * c.y + t * t * p.y)
    for (k in 1..8) {
        val t = 0.16f + k * 0.105f
        val o = en(t); val d = en((t + 0.04f).coerceAtMost(1.04f)) - en(t - 0.04f); val n = hypot(d.x, d.y).coerceAtLeast(0.01f)
        val dir = Offset(d.x / n, d.y / n); val largo = (10.5f - kotlin.math.abs(t - 0.5f) * 11f)
        for (s in listOf(-1f, 1f)) {
            // perpendicular al tallo, peinada hacia la punta
            val f = o + Offset(-dir.y * s * 0.8f + dir.x * 0.6f, dir.x * s * 0.8f + dir.y * 0.6f) * largo
            drawLine(pluma, o * u, f * u, 2.9f * u, StrokeCap.Round)
        }
    }
    for (k in 0..11) { val t = k / 12f; drawLine(tallo, en(t) * u, en(t + 1 / 12f) * u, (7.2f - t * 4.2f) * u, StrokeCap.Round) }
}

/** Patita con tres dedos. */
private fun DrawScope.patita(u: Float, hombro: Offset, angulo: Float, largo: Float, color: Color, linea: Color?) = rotate(angulo, hombro * u) {
    val punta = hombro + Offset(largo, 0f)
    val dedos = listOf(Offset(4.6f, -4.2f), Offset(6.2f, 0f), Offset(4.6f, 4.2f))
    if (linea != null) { drawLine(linea, hombro * u, punta * u, 10.4f * u, StrokeCap.Round); dedos.forEach { drawLine(linea, punta * u, (punta + it) * u, 5.6f * u, StrokeCap.Round) } }
    drawLine(color, hombro * u, punta * u, 8.6f * u, StrokeCap.Round); dedos.forEach { drawLine(color, punta * u, (punta + it) * u, 3.9f * u, StrokeCap.Round) }
}

/** El cuerpo del ajolote: cola con aleta, tronco, patitas, seis branquias y la cabeza ancha y chata. La cara se dibuja después. */
fun DrawScope.cuerpoAjolote(u: Float, animo: String, col: Axo.Colores, linea: Color?, ondea: Float, mece: Float, sostiene: Boolean, cae: Float = 0f, entero: Boolean = true) {
    val fiesta = animo == "festeja"
    val borde = Stroke(maxOf(1f, u * 1.1f))
    fun figura(f: Path.() -> Unit) = Path().apply(f)
    // Cola larga con su aleta transparente
    if (entero) rotate(ondea * 5 + mece * 17 - cae * 10, Offset(60 * u, 90 * u)) {
        val aleta = figura { moveTo(50 * u, 98 * u); cubicTo(58 * u, 134 * u, 108 * u, 142 * u, 131 * u, 88 * u); cubicTo(114 * u, 99 * u, 98 * u, 96 * u, 76 * u, 88 * u); close() }
        drawPath(aleta, col.branquias.copy(alpha = 0.55f))
        val cola = figura { moveTo(45 * u, 90 * u); cubicTo(50 * u, 124 * u, 96 * u, 130 * u, 125 * u, 95 * u); cubicTo(102 * u, 112 * u, 80 * u, 110 * u, 75 * u, 86 * u); close() }
        drawPath(cola, col.cuerpo.oscuro(1.05f)); if (linea != null) drawPath(cola, linea, style = borde)
    }
    // Patitas de atrás, tronco y panza
    if (entero) { patita(u, Offset(47f, 98f), 128f + ondea * 4 + mece * 20 + cae * 14, 7f, col.cuerpo.oscuro(1.05f), linea); patita(u, Offset(71f, 98f), 62f - ondea * 4 + mece * 20 - cae * 14, 7f, col.cuerpo.oscuro(1.05f), linea) }
    val tronco = figura { moveTo(38 * u, 66 * u); cubicTo(36 * u, 90 * u, 42 * u, 106 * u, 60 * u, 106 * u); cubicTo(78 * u, 106 * u, 84 * u, 90 * u, 82 * u, 66 * u); close() }
    drawPath(tronco, col.cuerpo); if (linea != null) drawPath(tronco, linea, style = borde)
    drawOval(col.cuerpo.claro(1.09f), Offset(47 * u, 74 * u), Size(26 * u, 28 * u))
    // Manitas
    if (entero) patita(u, Offset(42f, 84f), if (fiesta) 218f + ondea * 14 else 152f + ondea * 3 + mece * 12 + cae * 22, 11f, col.cuerpo, linea)
    if (entero) patita(u, Offset(78f, 84f), if (fiesta) -38f - ondea * 14 else if (sostiene) -12f else 28f - ondea * 3 + mece * 12 - cae * 22, 11f, col.cuerpo, linea)
    // Tres branquias por lado, hacia arriba y hacia afuera
    val sube = if (animo == "sorpresa" || fiesta) -6f else if (animo == "cansado" || animo == "dormido" || animo == "triste") 9f else 0f
    val aire = sube - cae * 11      // al caer se levantan; al frenar se doblan hacia abajo
    for (lado in listOf(-1f, 1f)) for (n in 2 downTo 0) {
        val v = ondea * (2.2f + n) * (if (n == 1) -1 else 1)
        fun p(x: Float, y: Float) = Offset(60 + lado * x, y)
        val (b, c, q) = when (n) {
            0 -> Triple(p(34f, 27f), p(44f, 6f), p(60f, 1f))
            1 -> Triple(p(41f, 38f), p(58f, 26f), p(75f, 25f))
            else -> Triple(p(44f, 51f), p(60f, 50f), p(74f, 55f))
        }
        branquia(u, b, c + Offset(-mece * 4, aire * 0.4f), q + Offset(-mece * 9, aire + v), col.branquias.oscuro(1.18f), col.branquias)
    }
    // Cabeza: más ancha que alta, con cachetes abajo
    val cabeza = figura {
        moveTo(60 * u, 13 * u); cubicTo(84 * u, 13 * u, 99 * u, 24 * u, 105 * u, 43 * u); cubicTo(111 * u, 64 * u, 92 * u, 76 * u, 60 * u, 76 * u)
        cubicTo(28 * u, 76 * u, 9 * u, 64 * u, 15 * u, 43 * u); cubicTo(21 * u, 24 * u, 36 * u, 13 * u, 60 * u, 13 * u); close()
    }
    drawPath(cabeza, Brush.verticalGradient(listOf(col.cuerpo.claro(1.08f), col.cuerpo), 12 * u, 76 * u)); if (linea != null) drawPath(cabeza, linea, style = borde)
    rotate(-14f, Offset(42 * u, 23 * u)) { drawRoundRect(Color.White.copy(alpha = 0.35f), Offset(32 * u, 20 * u), Size(20 * u, 6.5f * u), CornerRadius(3.2f * u)) }
    // Pequitas
    for ((x, y, r) in listOf(Triple(66f, 21f, 1.7f), Triple(73f, 25f, 2.2f), Triple(81f, 24f, 1.4f), Triple(77f, 31f, 1.3f), Triple(48f, 30f, 1.3f)))
        drawCircle(col.branquias.copy(alpha = 0.45f), r * u, Offset(x * u, y * u))
}
