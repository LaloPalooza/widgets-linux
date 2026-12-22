package mx.lalo.capa

import androidx.compose.runtime.mutableFloatStateOf
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.repeatOnLifecycle
import android.graphics.Paint
import android.graphics.Typeface
import androidx.compose.foundation.Canvas
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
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
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import kotlinx.coroutines.delay
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.floor
import kotlin.math.sin
import kotlin.random.Random

/**
 * La mascota (arañita o ajolote, ver PERSONAJES): la cara y los accesorios se comparten, el cuerpo cambia.
 * El ajolote, dibujado con figuras (mismo diseño que mascota/qml/Ajolote.qml, en unidades de 1/120 del ancho).
 * animo: normal, feliz, festeja, sorpresa, enamorado, dormido, cansado, concentrado, sudando, musica, pensando, escucha, mareado, enojado
 * accesorio: "", audifonos, cafe, taco, chela, calavera, sombrero, gorro, banda
 */
@Composable
fun Mascota(
    modifier: Modifier,
    animo: String = "normal",
    accesorio: String = "",
    mirada: Offset = Offset.Zero,
    colores: Axo.Colores = Axo.colores(),
    ojos: String = Ajustes.ojosVivos,
    contorno: Boolean = Ajustes.contorno,
    animado: Boolean = !Ajustes.optimizado,
    personaje: String = Ajustes.mascota,
    mece: () -> Float = { 0f },
) {
    val primario = MaterialTheme.colorScheme.primary
    val rapido = animo == "musica"
    // Reloj propio en vez de animaciones infinitas: ~20 cuadros por segundo en calma, 30 en fiesta, y se detiene si la capa
    // no está al frente. Una animación infinita redibuja todo a 60-120 cuadros y gasta batería.
    val dueno = LocalLifecycleOwner.current
    val reloj = remember { mutableFloatStateOf(0f) }
    val quieto = !animado && animo in listOf("normal", "concentrado", "feliz")
    LaunchedEffect(quieto, animo) {
        if (!quieto) dueno.repeatOnLifecycle(Lifecycle.State.RESUMED) { while (true) { val ms = if (rapido || animo == "festeja") 33L else 50L; delay(ms); reloj.floatValue = (reloj.floatValue + ms / 1000f) % 3600f } }
    }
    fun onda(seg: Float) = -kotlin.math.cos(Math.PI.toFloat() * reloj.floatValue / seg)
    var parpadea by remember { mutableStateOf(false) }
    LaunchedEffect(animo) {
        while (animo in listOf("normal", "musica", "escucha", "sudando", "pensando", "sorpresa")) {
            delay(2600L + Random.nextLong(3200)); parpadea = true; delay(130); parpadea = false
        }
    }
    val texto = remember { Paint(Paint.ANTI_ALIAS_FLAG).apply { typeface = Typeface.DEFAULT_BOLD } }

    Canvas(modifier) {
        val respira = if (animado) (onda(if (rapido) 0.3f else 1.7f) + 1) / 2 else 0f
        val ondea = if (animado) onda(if (animo == "festeja" || rapido) 0.26f else 1.3f) else 0f
        val fase = (reloj.floatValue / 1.8f) % 1f
        val u = size.width / 120f
        dibujar(u, animo, accesorio, mirada, colores, ojos, contorno, respira, ondea, parpadea, primario, personaje == "arana", mece())
        // detalles que flotan (zzz, notas, corazones, destellos, «…»)
        val n = mapOf("dormido" to 3, "musica" to 2, "enamorado" to 3, "festeja" to 5, "pensando" to 3)[animo] ?: 0
        val sim = mapOf("dormido" to "z", "musica" to "♪", "enamorado" to "♥", "festeja" to "✦", "pensando" to "•")[animo] ?: ""
        for (i in 0 until n) {
            val t = (fase + i / 3f) % 1f
            val c = when (animo) {
                "enamorado" -> Color(0xFFE11D48)
                "festeja" -> listOf(Color(0xFFFACC15), primario, Color(0xFF38BDF8))[i % 3]
                "pensando" -> colores.ojos
                else -> primario
            }
            val x: Float; val y: Float; var a = 1f - t
            when (animo) {
                "pensando" -> { x = (96 + i * 7) * u; y = (8 - i * 3) * u; a = if (floor(fase * 3) >= i) 1f else 0.2f }
                "festeja" -> { x = (60 + cos(i * 1.3f) * 58 * (0.6f + t * 0.5f)) * u; y = (40 + sin(i * 1.3f) * 40 * (0.6f + t * 0.5f)) * u }
                else -> { x = (92 + i * 6 + sin(t * 6.28f) * 4) * u; y = (20 - t * 26) * u }
            }
            texto.color = c.copy(alpha = a.coerceIn(0f, 1f)).toArgb()
            texto.textSize = (if (animo == "pensando") 16f else 10f + i * 2) * u
            drawContext.canvas.nativeCanvas.drawText(sim, x, y + texto.textSize, texto)
        }
    }
}

private fun DrawScope.capsula(x: Float, y: Float, w: Float, h: Float, color: Color, u: Float, linea: Color?, radio: Float = h / 2) {
    drawRoundRect(color, Offset(x, y), Size(w, h), CornerRadius(radio))
    if (linea != null) drawRoundRect(linea, Offset(x, y), Size(w, h), CornerRadius(radio), style = Stroke(maxOf(1f, u * 0.9f)))
}

private fun DrawScope.dibujar(
    u: Float, animo: String, accesorio: String, mirada: Offset, col: Axo.Colores, ojos: String, contorno: Boolean,
    respira: Float, ondea: Float, parpadea: Boolean, primario: Color, arana: Boolean, mece: Float,
) {
    val cuerpo = col.cuerpo; val branquias = col.branquias; val oj = col.ojos
    val linea = if (contorno) oj.copy(alpha = 0.28f) else null
    val panza = cuerpo.claro(1.08f)
    val musica = animo == "musica"
    withTransform({
        rotate(if (musica) (respira - 0.5f) * 10 else 0f, Offset(60 * u, 0f))
        if (arana) scale(0.86f, 0.86f, Offset(60 * u, 0f))      // deja lugar para las patas
        scale(1 - (if (musica) 0.015f else 0.006f) * respira, 1 + (if (musica) 0.03f else 0.012f) * respira, Offset(60 * u, 104 * u))
    }) {
        // Anilla de la que cuelga
        drawCircle(branquias.oscuro(1.2f), 5.5f * u - 1.2f * u, Offset(60 * u, 5.5f * u), style = Stroke(2.4f * u))
        val sostiene = accesorio in listOf("cafe", "taco", "chela")
        if (arana) cuerpoArana(u, animo, col, linea, ondea, mece, sostiene) else {
        // Colita
        rotate(38 + ondea * 8, Offset(66 * u, 94 * u)) { capsula(66 * u, 88 * u, 26 * u, 12 * u, cuerpo.oscuro(1.05f), u, linea) }
        // Branquias: tres por lado
        for (i in 0 until 6) {
            val izq = i < 3; val n = i % 3
            val px = (if (izq) 22 else 98) * u; val py = (34 + n * 9) * u
            val rot = (if (izq) 1 else -1) * (-28f + n * 26) + (if (izq) -1 else 1) * ondea * (4 + n * 2) +
                (if (animo == "sorpresa") (if (izq) -12f else 12f) else 0f)
            rotate(rot, Offset(px, py)) {
                val w = (if (n == 1) 30 else 25) * u; val hh = 9 * u
                val x = if (izq) px - w + 4 * u else px - 4 * u
                capsula(x, py - hh / 2, w, hh, branquias, u, linea)
                for (k in 0 until 3) {
                    val fx = if (izq) x + (3 + k * 6) * u else x + w - (9 + k * 6) * u
                    drawCircle(branquias.claro(1.12f), 2.5f * u, Offset(fx + 2.5f * u, py - hh / 2 + 0.1f * u))
                }
            }
        }
        // Cuerpo y panza
        capsula(38 * u, 70 * u, 44 * u, 30 * u, cuerpo, u, linea, 14 * u)
        drawRoundRect(panza, Offset(47 * u, 78 * u), Size(26 * u, 18 * u), CornerRadius(9 * u))
        // Bracitos
        rotate(if (animo == "festeja") -50 + ondea * 15 else 20f, Offset(46 * u, 85 * u)) { capsula(31 * u, 80 * u, 15 * u, 10 * u, cuerpo, u, linea) }
        rotate(if (animo == "festeja") 50 - ondea * 15 else if (sostiene) -35f else -20f, Offset(74 * u, 85 * u)) {
            capsula(74 * u, 80 * u, 15 * u, 10 * u, cuerpo, u, linea)
        }
        }
        // Cabeza con degradado y brillo
        drawRoundRect(Brush.verticalGradient(listOf(cuerpo.claro(1.07f), cuerpo), 10 * u, 76 * u), Offset(18 * u, 10 * u),
            Size(84 * u, 66 * u), CornerRadius(30 * u))
        if (linea != null) drawRoundRect(linea, Offset(18 * u, 10 * u), Size(84 * u, 66 * u), CornerRadius(30 * u), style = Stroke(maxOf(1f, u * 1.1f)))
        rotate(-12f, Offset(43 * u, 20 * u)) { drawRoundRect(Color.White.copy(alpha = 0.35f), Offset(32 * u, 16 * u), Size(22 * u, 8 * u), CornerRadius(4 * u)) }
        // Día de Muertos
        if (accesorio == "calavera") for (cx in listOf(40f, 80f)) {
            drawCircle(Color.White.copy(alpha = 0.75f), 12 * u, Offset(cx * u, 44 * u))
            for (k in 0 until 8) {
                val a = k * PI.toFloat() / 4
                drawCircle(if (k % 2 == 1) Color(0xFFF59E0B) else Color(0xFFA855F7), 2.75f * u, Offset((cx + cos(a) * 14) * u, (44 + sin(a) * 14) * u))
            }
        }
        // Mejillas
        val alfaMej = if (animo in listOf("enamorado", "feliz", "festeja")) 0.95f else 0.6f
        for (cx in listOf(23f, 84f)) drawRoundRect(col.mejillas.copy(alpha = alfaMej), Offset(cx * u, 54 * u), Size(13 * u, 7.5f * u), CornerRadius(3.75f * u))
        // Ojos
        val forma = if (parpadea) "cerrado" else mapOf("feliz" to "arco", "festeja" to "arco", "dormido" to "cerrado", "cansado" to "medio",
            "enamorado" to "corazon", "mareado" to "flecha", "concentrado" to "medio", "enojado" to "enojado", "sorpresa" to "grande")[animo] ?: "abierto"
        val mx = if (animo == "pensando") 0.6f else mirada.x; val my = if (animo == "pensando") -0.8f else mirada.y
        for (der in listOf(false, true)) {
            val cx = (if (der) 80 else 40) * u + mx * 3.6f * u; val cy = 43 * u + my * 2.8f * u
            when (forma) {
                "abierto", "grande", "medio", "enojado" -> {
                    val s = if (forma == "grande") 1.3f else 1f
                    val w = (if (ojos == "pixel") 13 else if (ojos == "kawaii") 19 else 12) * u * s
                    val h = (if (ojos == "pixel") 15 else if (ojos == "kawaii") 22 else 14) * u * s * (if (forma == "medio") 0.55f else 1f)
                    val r = if (ojos == "pixel") 2.2f * u else w / 2
                    drawRoundRect(oj, Offset(cx - w / 2, cy - h / 2), Size(w, h), CornerRadius(r, if (ojos == "pixel") r else h / 2))
                    if (forma != "medio") {
                        val bw = w * (if (ojos == "pixel") 0.3f else if (ojos == "kawaii") 0.42f else 0.34f)
                        drawRoundRect(Color.White, Offset(cx - w / 2 + w * (if (ojos == "pixel") 0.52f else if (ojos == "kawaii") 0.46f else 0.5f), cy - h / 2 + h * 0.16f),
                            Size(bw, bw), CornerRadius(if (ojos == "pixel") 0.6f * u else bw / 2))
                        if (ojos == "brillantes" || ojos == "kawaii") drawCircle(Color.White.copy(alpha = 0.85f), w * (if (ojos == "kawaii") 0.12f else 0.09f), Offset(cx - w / 2 + w * 0.29f, cy - h / 2 + h * 0.62f + w * 0.09f))
                    }
                }
                "arco", "cerrado", "flecha" -> {
                    val p = Path()
                    when (forma) {
                        "flecha" -> { val sx = if (der) 5f else -5f; p.moveTo(cx + sx * u, cy - 5 * u); p.quadraticTo(cx - sx * u, cy, cx + sx * u, cy + 5 * u) }
                        "arco" -> { p.moveTo(cx - 6 * u, cy + 2 * u); p.quadraticTo(cx, cy - 7 * u, cx + 6 * u, cy + 2 * u) }
                        else -> { p.moveTo(cx - 6 * u, cy); p.quadraticTo(cx, cy + 3 * u, cx + 6 * u, cy) }
                    }
                    drawPath(p, oj, style = Stroke(3 * u, cap = StrokeCap.Round))
                }
                "corazon" -> {
                    val k = 1 + respira * 0.12f
                    val p = Path().apply {
                        moveTo(cx, cy + 6 * u * k)
                        cubicTo(cx - 9 * u * k, cy, cx - 6 * u * k, cy - 8 * u * k, cx, cy - 3 * u * k)
                        cubicTo(cx + 6 * u * k, cy - 8 * u * k, cx + 9 * u * k, cy, cx, cy + 6 * u * k)
                    }
                    drawPath(p, Color(0xFFE11D48))
                }
            }
            if (forma == "enojado" || animo == "concentrado") {
                rotate((if (der) -1 else 1) * (if (animo == "concentrado") 10f else 24f), Offset(cx, cy - 10.6f * u)) {
                    drawRoundRect(oj, Offset(cx - 6.5f * u, cy - 12 * u), Size(13 * u, 2.8f * u), CornerRadius(1.4f * u))
                }
            }
        }
        if (arana) caraArana(u, col, parpadea || animo == "dormido", Offset(mx, my), animo !in listOf("dormido", "sorpresa", "escucha", "festeja", "feliz", "mareado"))
        // Boca
        val bx = 60 * u; val by = 58 * u
        val boca = mapOf("sorpresa" to "o", "festeja" to "abierta", "feliz" to "abierta", "enamorado" to "sonrisa", "dormido" to "chica",
            "cansado" to "plana", "concentrado" to "plana", "sudando" to "ondulada", "mareado" to "ondulada", "enojado" to "triste",
            "escucha" to "o", "pensando" to "chica")[animo] ?: "sonrisa"
        when (boca) {
            "abierta" -> {
                val p = Path().apply {
                    addRoundRect(androidx.compose.ui.geometry.RoundRect(bx - 8 * u, by - 1 * u, bx + 8 * u, by + 8 * u,
                        CornerRadius(1.5f * u), CornerRadius(1.5f * u), CornerRadius(8 * u), CornerRadius(8 * u)))
                }
                drawPath(p, oj)
                drawContext.canvas.save(); drawContext.canvas.clipPath(p)
                drawCircle(Color(0xFFF45D8A), 4.8f * u, Offset(bx, by + 4.4f * u + 4.8f * u))
                drawContext.canvas.restore()
            }
            "o" -> {
                val w = (if (animo == "escucha") 6 else 8) * u; val h = (if (animo == "escucha") 6 else 10) * u
                drawOval(oj, Offset(bx - w / 2, by - 1 * u), Size(w, h))
            }
            else -> {
                val ch = boca == "chica"; val a = (if (ch) 4 else 9) * u
                val p = Path()
                val y0 = if (boca == "triste") by + 3 * u else by
                p.moveTo(bx - a, y0)
                when (boca) {
                    "ondulada" -> { p.quadraticTo(bx - 4.5f * u, by + 4 * u, bx, by); p.quadraticTo(bx + 4.5f * u, by - 4 * u, bx + a, by) }
                    "sonrisa" -> p.quadraticTo(bx, by + 7 * u, bx + a, by)
                    "triste" -> p.quadraticTo(bx, by - 3 * u, bx + a, y0)
                    "chica" -> p.quadraticTo(bx, by + 2.5f * u, bx + a, by)
                    else -> p.lineTo(bx + a, by)
                }
                drawPath(p, oj, style = Stroke(2.6f * u, cap = StrokeCap.Round))
            }
        }
        if (accesorio == "calavera") for (k in 0 until 3) drawRect(oj.copy(alpha = 0.7f), Offset(bx + (-6 + k * 6) * u - 0.8f * u, by - 2 * u), Size(1.6f * u, 7 * u))

        // ---------- accesorios ----------
        when (accesorio) {
            "banda" -> {
                val c = branquias.oscuro(1.35f)
                drawRoundRect(c, Offset(21 * u, 22 * u), Size(78 * u, 7 * u), CornerRadius(2 * u))
                rotate(30f, Offset(95 * u, 26 * u)) { drawRoundRect(c, Offset(95 * u, 24 * u), Size(12 * u, 4 * u), CornerRadius(2 * u)) }
            }
            "audifonos" -> {
                val p = Path().apply { moveTo(22 * u, 40 * u); cubicTo(22 * u, -6 * u, 98 * u, -6 * u, 98 * u, 40 * u) }
                drawPath(p, oj.oscuro(0.6f), style = Stroke(5 * u, cap = StrokeCap.Round))
                for (x in listOf(14f, 92f)) {
                    drawRoundRect(primario, Offset(x * u, 32 * u), Size(14 * u, 20 * u), CornerRadius(5 * u))
                    drawRoundRect(primario.oscuro(1.4f), Offset(x * u, 32 * u), Size(14 * u, 20 * u), CornerRadius(5 * u), style = Stroke(1.5f * u))
                }
            }
            "gorro" -> {
                val p = Path().apply { moveTo(34 * u, 22 * u); quadraticTo(55 * u, -14 * u, 104 * u, 6 * u); quadraticTo(82 * u, 4 * u, 88 * u, 22 * u); close() }
                drawPath(p, Color(0xFFDC2626))
                drawRoundRect(Color(0xFFF8FAFC), Offset(30 * u, 17 * u), Size(62 * u, 10 * u), CornerRadius(5 * u))
                drawCircle(Color(0xFFF8FAFC), 5.5f * u, Offset(104.5f * u, 6.5f * u))
            }
            "sombrero" -> {
                val paja = Color(0xFFE9C46A); val borde = Color(0xFFB08A2E)
                drawRoundRect(paja, Offset(6 * u, 10 * u), Size(108 * u, 14 * u), CornerRadius(7 * u))
                drawRoundRect(borde, Offset(6 * u, 10 * u), Size(108 * u, 14 * u), CornerRadius(7 * u), style = Stroke(1.4f * u))
                drawRoundRect(paja, Offset(40 * u, -8 * u), Size(40 * u, 24 * u), CornerRadius(12 * u))
                drawRoundRect(borde, Offset(40 * u, -8 * u), Size(40 * u, 24 * u), CornerRadius(12 * u), style = Stroke(1.4f * u))
                listOf(Color(0xFF15803D), Color(0xFFF8FAFC), Color(0xFFDC2626)).forEachIndexed { k, c ->
                    drawRect(c, Offset((40 + k * 13.33f) * u, 9 * u), Size(13.4f * u, 4 * u))
                }
            }
            "cafe" -> {
                val x = 86 * u; val y = 70 * u
                drawRoundRect(Color(0xFFB45309), Offset(x, y), Size(18 * u, 17 * u), CornerRadius(4 * u))
                drawRoundRect(Color(0xFF7C2D12), Offset(x, y), Size(18 * u, 17 * u), CornerRadius(4 * u), style = Stroke(1.2f * u))
                drawRoundRect(Color(0xFF7C2D12), Offset(x + 16 * u, y + 4 * u), Size(7 * u, 9 * u), CornerRadius(4 * u), style = Stroke(2 * u))
                drawRoundRect(Color(0xFF3F1D0B), Offset(x + 2 * u, y + 2 * u), Size(14 * u, 3 * u), CornerRadius(1.5f * u))
                for (k in 0 until 2) drawRoundRect(Color.White.copy(alpha = 0.55f - respira * 0.3f), Offset(x + (4 + k * 7) * u, y + (-8 - respira * 3) * u),
                    Size(2 * u, 6 * u), CornerRadius(u))
            }
            "taco" -> {
                val x = 84 * u; val y = 68 * u
                val tor = androidx.compose.ui.geometry.RoundRect(x, y, x + 24 * u, y + 14 * u, CornerRadius(7 * u), CornerRadius(7 * u), CornerRadius(12 * u), CornerRadius(12 * u))
                drawPath(Path().apply { addRoundRect(tor) }, Color(0xFFFACC15))
                drawPath(Path().apply { addRoundRect(tor) }, Color(0xFFCA8A04), style = Stroke(1.2f * u))
                drawRoundRect(Color(0xFFC2410C), Offset(x + 4 * u, y - 2 * u), Size(6 * u, 5 * u), CornerRadius(2 * u))
                drawRoundRect(Color(0xFF16A34A), Offset(x + 10 * u, y - 3 * u), Size(5 * u, 5 * u), CornerRadius(2 * u))
                drawRoundRect(Color(0xFFFDE047), Offset(x + 15 * u, y - 2 * u), Size(5 * u, 4 * u), CornerRadius(2 * u))
            }
            "chela" -> {
                val x = 86 * u; val y = 64 * u
                drawRoundRect(Color(0xFFF59E0B).copy(alpha = 0.92f), Offset(x, y + 4 * u), Size(16 * u, 22 * u), CornerRadius(3 * u))
                drawRoundRect(Color(0xFFB45309), Offset(x, y + 4 * u), Size(16 * u, 22 * u), CornerRadius(3 * u), style = Stroke(1.2f * u))
                drawRoundRect(Color(0xFFB45309), Offset(x + 14 * u, y + 9 * u), Size(7 * u, 11 * u), CornerRadius(3 * u), style = Stroke(2 * u))
                for (k in 0 until 3) drawCircle(Color(0xFFFFF7ED), 3 * u, Offset(x + (3 + k * 6) * u, y + 3 * u))
            }
        }
        if (animo == "sudando") for (k in 0 until 2) {
            val x = (if (k == 1) 96 else 20) * u; val y = (20 + k * 6 + respira * 4) * u
            rotate(45f, Offset(x + 3 * u, y + 4.5f * u)) {
                drawPath(Path().apply { addRoundRect(androidx.compose.ui.geometry.RoundRect(x, y, x + 6 * u, y + 9 * u,
                    CornerRadius(0.5f * u), CornerRadius(3 * u), CornerRadius(3 * u), CornerRadius(3 * u))) }, Color(0xFF7DD3FC))
            }
        }
    }
}
