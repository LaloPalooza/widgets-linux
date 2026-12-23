package mx.lalo.capa

import android.os.Build
import androidx.compose.foundation.border
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ColorScheme
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.dynamicDarkColorScheme
import androidx.compose.material3.dynamicLightColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Outline
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.layout.onGloballyPositioned
import androidx.compose.ui.layout.positionInRoot
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.LayoutDirection
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

// ---------- colores ----------
fun hsl(h: Float, s: Float, l: Float, a: Float = 1f): Color {
    val c = (1 - kotlin.math.abs(2 * l - 1)) * s
    val hh = ((h % 360) + 360) % 360 / 60f
    val x = c * (1 - kotlin.math.abs(hh % 2 - 1))
    val (r, g, b) = when (hh.toInt()) {
        0 -> Triple(c, x, 0f); 1 -> Triple(x, c, 0f); 2 -> Triple(0f, c, x)
        3 -> Triple(0f, x, c); 4 -> Triple(x, 0f, c); else -> Triple(c, 0f, x)
    }
    val m = l - c / 2
    return Color((r + m).coerceIn(0f, 1f), (g + m).coerceIn(0f, 1f), (b + m).coerceIn(0f, 1f), a)
}

fun Color.aHsl(): FloatArray {
    val mx = maxOf(red, green, blue); val mn = minOf(red, green, blue)
    val l = (mx + mn) / 2
    if (mx == mn) return floatArrayOf(0f, 0f, l)
    val d = mx - mn
    val s = if (l > 0.5f) d / (2 - mx - mn) else d / (mx + mn)
    val h = when (mx) {
        red -> (green - blue) / d + (if (green < blue) 6 else 0)
        green -> (blue - red) / d + 2
        else -> (red - green) / d + 4
    } * 60
    return floatArrayOf(h, s, l)
}

/** Igual que Qt.darker / Qt.lighter (trabajan sobre el valor HSV). */
fun Color.oscuro(f: Float): Color {
    val hsv = FloatArray(3); android.graphics.Color.colorToHSV(toArgb(), hsv)
    hsv[2] = (hsv[2] / f).coerceIn(0f, 1f)
    return Color(android.graphics.Color.HSVToColor((alpha * 255).toInt(), hsv))
}
fun Color.claro(f: Float): Color {
    val hsv = FloatArray(3); android.graphics.Color.colorToHSV(toArgb(), hsv)
    var v = hsv[2] * f
    if (v > 1f) { hsv[1] = (hsv[1] - (v - 1f)).coerceAtLeast(0f); v = 1f }
    hsv[2] = v
    return Color(android.graphics.Color.HSVToColor((alpha * 255).toInt(), hsv))
}
fun colorDe(hex: String, def: Color = Color(0xFFF7B6CF)): Color =
    try { Color(android.graphics.Color.parseColor(hex)) } catch (_: Exception) { def }
fun Color.hex(): String = String.format("#%06x", toArgb() and 0xFFFFFF)

/** Esquema completo a partir de un tono (rosa = 330). Sirve para «rosa», «propio» y para Android < 12. */
fun esquemaDeTono(h: Float, oscuro: Boolean): ColorScheme = if (oscuro) darkColorScheme(
    primary = hsl(h, .70f, .80f), onPrimary = hsl(h, .55f, .20f),
    primaryContainer = hsl(h, .45f, .32f), onPrimaryContainer = hsl(h, .80f, .90f),
    inversePrimary = hsl(h, .50f, .42f),
    secondary = hsl(h, .25f, .78f), onSecondary = hsl(h, .25f, .20f),
    secondaryContainer = hsl(h, .18f, .30f), onSecondaryContainer = hsl(h, .30f, .90f),
    tertiary = hsl(h + 40, .40f, .78f), onTertiary = hsl(h + 40, .40f, .20f),
    background = hsl(h, .12f, .07f), onBackground = hsl(h, .15f, .90f),
    surface = hsl(h, .12f, .08f), onSurface = hsl(h, .15f, .90f),
    surfaceVariant = hsl(h, .12f, .26f), onSurfaceVariant = hsl(h, .12f, .78f),
    surfaceContainer = hsl(h, .12f, .12f), surfaceContainerHigh = hsl(h, .12f, .16f),
    surfaceContainerHighest = hsl(h, .12f, .21f), surfaceContainerLow = hsl(h, .12f, .10f),
    outline = hsl(h, .08f, .56f), outlineVariant = hsl(h, .10f, .30f),
) else lightColorScheme(
    primary = hsl(h, .45f, .42f), onPrimary = Color.White,
    primaryContainer = hsl(h, .80f, .90f), onPrimaryContainer = hsl(h, .60f, .15f),
    inversePrimary = hsl(h, .70f, .80f),
    secondary = hsl(h, .15f, .40f), onSecondary = Color.White,
    secondaryContainer = hsl(h, .40f, .90f), onSecondaryContainer = hsl(h, .30f, .15f),
    tertiary = hsl(h + 40, .35f, .40f), onTertiary = Color.White,
    background = hsl(h, .60f, .98f), onBackground = hsl(h, .15f, .11f),
    surface = hsl(h, .60f, .98f), onSurface = hsl(h, .15f, .11f),
    surfaceVariant = hsl(h, .30f, .90f), onSurfaceVariant = hsl(h, .10f, .30f),
    surfaceContainer = hsl(h, .35f, .94f), surfaceContainerHigh = hsl(h, .30f, .92f),
    surfaceContainerHighest = hsl(h, .28f, .89f), surfaceContainerLow = hsl(h, .40f, .96f),
    outline = hsl(h, .08f, .50f), outlineVariant = hsl(h, .15f, .80f),
)

/** Los dos esquemas (claro y oscuro) del origen elegido: el claro da los colores de Axo, como primaryFixed en end-4. */
@Composable
fun esquemas(): Pair<ColorScheme, ColorScheme> {
    val ctx = LocalContext.current
    val dinamico = Build.VERSION.SDK_INT >= 31 && Ajustes.origenColor == "fondo"
    @Suppress("UNUSED_VARIABLE") val cambio = Fondo.version   // al cambiar el fondo se recalcula
    return if (dinamico) dynamicLightColorScheme(ctx) to dynamicDarkColorScheme(ctx)
    else {
        val h = if (Ajustes.origenColor == "propio") Ajustes.tonoPropio else (Fondo.tono ?: 330f).let {
            if (Ajustes.origenColor == "rosa") 330f else it
        }
        esquemaDeTono(h, false) to esquemaDeTono(h, true)
    }
}

class Paleta(val claro: ColorScheme, val oscuro: ColorScheme, val esOscuro: Boolean)
val LocalPaleta = staticCompositionLocalOf<Paleta> { error("sin paleta") }

@Composable
fun TemaCapa(contenido: @Composable () -> Unit) {
    val (claro, oscuro) = esquemas()
    val esOscuro = when (Ajustes.esquema) { "claro" -> false; "oscuro" -> true; else -> isSystemInDarkTheme() }
    val tipo = Typography()
    CompositionLocalProvider(LocalPaleta provides Paleta(claro, oscuro, esOscuro)) {
        MaterialTheme(colorScheme = if (esOscuro) oscuro else claro, typography = tipo.copy(
            labelSmall = tipo.labelSmall.copy(fontSize = 11.sp, letterSpacing = 0.6.sp)
        )) {
            // sin esto, el texto sin color propio sale negro aunque el esquema sea oscuro
            CompositionLocalProvider(LocalContentColor provides MaterialTheme.colorScheme.onSurface, content = contenido)
        }
    }
}

// ---------- vidrio ----------
/** Fondo de pantalla ya difuminado (como el «desenfoque prerenderizado» de Linux): el vidrio lo dibuja debajo. */
object Vidrio {
    var difuso by mutableStateOf<ImageBitmap?>(null)
}

/** Mismo vidrio en todo: color de superficie con la transparencia de Ajustes; en modo normal, el fondo difuminado debajo. */
@Composable
fun Modifier.vidrio(forma: Shape = RoundedCornerShape(24.dp), borde: Boolean = true): Modifier {
    val c = MaterialTheme.colorScheme
    var pos by remember { mutableStateOf(Offset.Zero) }
    val img = if (Ajustes.optimizado) null else Vidrio.difuso
    val opa = if (Ajustes.optimizado) (Ajustes.opacidad + 0.18f).coerceAtMost(1f) else Ajustes.opacidad
    return this
        .then(if (img != null) Modifier.onGloballyPositioned { pos = it.positionInRoot() } else Modifier)
        .clip(forma)
        .drawBehind {
            if (img != null) {
                // el fondo difuminado cubre la pantalla; se dibuja la parte que queda debajo de este elemento
                val sw = (size.width * img.width / Fondo.anchoPantalla.coerceAtLeast(1)).toInt().coerceIn(1, img.width)
                val sh = (size.height * img.height / Fondo.altoPantalla.coerceAtLeast(1)).toInt().coerceIn(1, img.height)
                drawImage(img, srcOffset = IntOffset((pos.x * img.width / Fondo.anchoPantalla.coerceAtLeast(1)).toInt().coerceIn(0, img.width - sw),
                    (pos.y * img.height / Fondo.altoPantalla.coerceAtLeast(1)).toInt().coerceIn(0, img.height - sh)),
                    srcSize = IntSize(sw, sh),
                    dstSize = IntSize(size.width.toInt(), size.height.toInt()))
            }
            drawRect(c.surfaceContainer.copy(alpha = opa))
        }
        .then(if (borde) Modifier.border(1.dp, c.outlineVariant.copy(alpha = 0.45f), forma) else Modifier)
}

@Composable
fun Cristal(modifier: Modifier = Modifier, forma: Shape = RoundedCornerShape(24.dp), contenido: @Composable BoxScope.() -> Unit) {
    Box(modifier.vidrio(forma), content = contenido)
}

/** Forma «líquida»: el panel escurre de la barra (esquinas cóncavas arriba, redondas abajo), como los popups de end-4. */
class FormaLiquida(private val curva: Float = 22f, private val radio: Float = 26f) : Shape {
    override fun createOutline(size: Size, layoutDirection: LayoutDirection, density: Density): Outline {
        val r = curva * density.density; val R = radio * density.density
        val w = size.width; val h = size.height
        val p = Path().apply {
            moveTo(0f, 0f); lineTo(w, 0f)
            quadraticTo(w - r, 0f, w - r, r)
            lineTo(w - r, h - R); quadraticTo(w - r, h, w - r - R, h)
            lineTo(r + R, h); quadraticTo(r, h, r, h - R)
            lineTo(r, r); quadraticTo(r, 0f, 0f, 0f); close()
        }
        return Outline.Generic(p)
    }
}
