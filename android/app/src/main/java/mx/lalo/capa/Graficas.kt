package mx.lalo.capa

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.*
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin

/** Piezas del tablero: tarjetas tranquilas, un solo acento y gráficas delgadas. Los mismos dibujos están en comun/Graficas*.qml. */

/** Título ligero + número grande y delgado. */
@Composable
fun Cifra(v: String, u: String = "", tam: Int = 28) = Row {
    Text(v, Modifier.alignByBaseline(), fontSize = tam.sp, lineHeight = (tam + 4).sp, fontWeight = FontWeight.Normal, letterSpacing = (-0.5).sp, maxLines = 1)
    if (u.isNotEmpty()) Text(" $u", Modifier.alignByBaseline(), fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
}

@Composable
fun Pastilla(texto: String, aviso: Boolean = false) {
    val c = MaterialTheme.colorScheme; val t = if (aviso) c.error else c.primary
    Text(texto, Modifier.clip(RoundedCornerShape(50)).background(t.copy(alpha = 0.17f)).padding(horizontal = 9.dp, vertical = 3.dp), color = t, fontSize = 11.sp, lineHeight = 14.sp, fontWeight = FontWeight.Medium, maxLines = 1)
}

/** Tarjetita: nombre e icono arriba, cifra con su pastilla y la gráfica pegada abajo. */
@Composable
fun Ficha(nombre: String, icono: ImageVector, valor: String, unidad: String, estado: String, modifier: Modifier = Modifier, aviso: Boolean = false, fondo: Boolean = true,
          accion: @Composable () -> Unit = {}, grafica: @Composable BoxScope.() -> Unit) {
    val c = MaterialTheme.colorScheme; val f = RoundedCornerShape(20.dp)
    Column(modifier.clip(f).then(if (fondo) Modifier.background(Brush.verticalGradient(listOf(c.onSurface.copy(alpha = 0.035f), c.onSurface.copy(alpha = 0.075f)))).border(1.dp, c.onSurface.copy(alpha = 0.07f), f) else Modifier)) {
        Row(Modifier.padding(start = 14.dp, end = 10.dp, top = 10.dp).heightIn(min = 22.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(nombre, Modifier.weight(1f), fontSize = 12.5.sp, color = c.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
            accion(); Icon(icono, null, Modifier.size(15.dp), tint = c.onSurfaceVariant)
        }
        if (valor.isNotEmpty()) Row(Modifier.padding(start = 14.dp, end = 10.dp), verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.weight(1f)) { Cifra(valor, unidad, 25) }
            if (estado.isNotEmpty()) Pastilla(estado, aviso)
        }
        Box(Modifier.fillMaxWidth().weight(1f), content = grafica)
    }
}

/** Línea delgada que se llena de luz hacia abajo. puntos = cuadrícula de puntitos detrás. */
@Composable
fun Linea(h: List<Float>, modifier: Modifier, max: Float = 1f, puntos: Boolean = false) {
    val c = MaterialTheme.colorScheme.primary; val gris = MaterialTheme.colorScheme.onSurface
    Canvas(modifier) {
        if (puntos) { val p = 13.dp.toPx(); var y = p / 2; while (y < size.height) { var x = p; while (x < size.width - 4) { drawCircle(gris.copy(alpha = 0.16f), 1.dp.toPx(), Offset(x, y)); x += p }; y += p } }
        if (h.size < 2) return@Canvas
        val tope = if (max > 0) max else h.max().coerceAtLeast(1f)
        val paso = size.width / 39f; val x0 = size.width - paso * (h.size - 1)
        fun y(v: Float) = size.height * 0.94f - (v / tope).coerceIn(0f, 1f) * size.height * 0.86f
        val p = Path().apply { moveTo(x0, y(h[0])); for (i in 1 until h.size) { val x = x0 + paso * i; val xa = x - paso / 2; cubicTo(xa, y(h[i - 1]), xa, y(h[i]), x, y(h[i])) } }
        if (!puntos) drawPath(Path().apply { addPath(p); lineTo(size.width, size.height); lineTo(x0, size.height); close() }, Brush.verticalGradient(listOf(c.copy(alpha = 0.32f), Color.Transparent)))
        drawPath(p, c, style = Stroke(2.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round))
    }
}

/** Palitos con cabeza y la raya punteada del máximo; el más alto lleva el color. */
@Composable
fun Palitos(v: List<Float>, modifier: Modifier) {
    val c = MaterialTheme.colorScheme.primary; val gris = MaterialTheme.colorScheme.onSurface
    Canvas(modifier) {
        if (v.isEmpty()) return@Canvas
        val r = minOf(4.5.dp.toPx(), size.width / v.size / 3); val an = size.width / v.size; val alto = v.indices.maxBy { v[it] }
        fun y(f: Float) = size.height - 4.dp.toPx() - f.coerceIn(0.06f, 1f) * (size.height - r - 8.dp.toPx())
        drawLine(gris.copy(alpha = 0.28f), Offset(0f, y(1f)), Offset(size.width, y(1f)), 1.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(5.dp.toPx(), 5.dp.toPx())))
        v.forEachIndexed { i, f -> val x = an * (i + 0.5f); val t = if (i == alto) c else gris.copy(alpha = 0.85f)
            drawLine(Brush.verticalGradient(listOf(t, t.copy(alpha = 0.25f)), y(f), size.height), Offset(x, y(f)), Offset(x, size.height), 2.dp.toPx(), StrokeCap.Round); drawCircle(t, r, Offset(x, y(f))) }
    }
}

private fun DrawScope.arco(color: Color, r: Float, c: Offset, desde: Float, barre: Float, g: Float) =
    drawArc(color, desde, barre, false, Offset(c.x - r, c.y - r), Size(r * 2, r * 2), style = Stroke(g, cap = StrokeCap.Round))

/** Medio círculo con rayitas alrededor y la cifra en medio. */
@Composable
fun Medidor(f: Float, texto: String, pie: String, modifier: Modifier, aviso: Boolean = false) {
    val c = if (aviso) MaterialTheme.colorScheme.error else MaterialTheme.colorScheme.primary; val gris = MaterialTheme.colorScheme.onSurface
    val v by animateFloatAsState(f.coerceIn(0f, 1f), tween(if (Ajustes.optimizado) 0 else 700), label = "m")
    Box(modifier, contentAlignment = Alignment.BottomCenter) {
        Canvas(Modifier.fillMaxSize()) {
            val g = 9.dp.toPx(); val r = minOf(size.width / 2 - 14.dp.toPx(), size.height - 20.dp.toPx()).coerceAtLeast(4f); val o = Offset(size.width / 2, size.height - 8.dp.toPx())
            for (i in 0..36) { val a = PI + PI * i / 36; val l = if (i % 6 == 0) 6.dp.toPx() else 4.dp.toPx(); val r0 = r + 8.dp.toPx()
                drawLine(gris.copy(alpha = if (i / 36f <= v) 0.55f else 0.22f), o + Offset((cos(a) * r0).toFloat(), (sin(a) * r0).toFloat()), o + Offset((cos(a) * (r0 + l)).toFloat(), (sin(a) * (r0 + l)).toFloat()), 1.dp.toPx()) }
            arco(gris.copy(alpha = 0.12f), r, o, 180f, 180f, g); if (v > 0.005f) arco(c, r, o, 180f, 180f * v, g)
        }
        Column(horizontalAlignment = Alignment.CenterHorizontally) { Text(texto, fontSize = 21.sp, lineHeight = 23.sp); Text(pie.uppercase(), fontSize = 9.sp, lineHeight = 11.sp, letterSpacing = 0.8.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1) }
    }
}

/** Anillos uno dentro de otro (tres cuartos de vuelta), con cifra al centro. */
@Composable
fun Arcos(l: List<Pair<Float, Color>>, texto: String, pie: String, modifier: Modifier) {
    val gris = MaterialTheme.colorScheme.onSurface
    Box(modifier, contentAlignment = Alignment.Center) {
        Canvas(Modifier.fillMaxSize()) {
            val g = 8.dp.toPx(); val o = center
            l.forEachIndexed { i, (f, c) -> val r = size.minDimension / 2 - g / 2 - i * (g + 4.dp.toPx()); if (r > 0) { arco(gris.copy(alpha = 0.10f), r, o, 135f, 270f, g); if (f > 0.005f) arco(c, r, o, 135f, 270f * f.coerceIn(0f, 1f), g) } }
        }
        Column(horizontalAlignment = Alignment.CenterHorizontally) { Text(texto, fontSize = 16.sp, lineHeight = 18.sp); Text(pie.uppercase(), fontSize = 8.sp, lineHeight = 10.sp, letterSpacing = 0.6.sp, color = MaterialTheme.colorScheme.onSurfaceVariant) }
    }
}

/** Columna redonda sobre su carril; la destacada lleva el acento. */
@Composable
fun Columna(f: Float, destacada: Boolean, modifier: Modifier) {
    val c = MaterialTheme.colorScheme
    Canvas(modifier) {
        val an = minOf(size.width, 14.dp.toPx()); val x = (size.width - an) / 2; val r = CornerRadius(an / 2)
        drawRoundRect(c.onSurface.copy(alpha = 0.07f), Offset(x, 0f), Size(an, size.height), r)
        val h = (size.height * f.coerceIn(0f, 1f)).coerceAtLeast(an); val t = if (destacada) c.primary else c.onSurface.copy(alpha = 0.8f)
        drawRoundRect(Brush.verticalGradient(listOf(t, t.copy(alpha = if (destacada) 0.75f else 0.35f)), size.height - h, size.height), Offset(x, size.height - h), Size(an, h), r)
    }
}

/** Anillo delgado alrededor de un icono (dock de la derecha). */
@Composable
fun Aro(f: Float?, color: Color, modifier: Modifier, contenido: @Composable BoxScope.() -> Unit) {
    val gris = MaterialTheme.colorScheme.onSurface
    val v by animateFloatAsState((f ?: 0f).coerceIn(0f, 1f), tween(if (Ajustes.optimizado) 0 else 600), label = "a")
    Box(modifier, contentAlignment = Alignment.Center) {
        Canvas(Modifier.fillMaxSize()) { val g = 3.5.dp.toPx(); val r = size.minDimension / 2 - g / 2
            if (f == null) drawCircle(gris.copy(alpha = 0.09f), size.minDimension / 2) else { drawCircle(gris.copy(alpha = 0.15f), r, style = Stroke(g)); if (v > 0.005f) arco(color, r, center, -90f, 360f * v, g) } }
        contenido()
    }
}
