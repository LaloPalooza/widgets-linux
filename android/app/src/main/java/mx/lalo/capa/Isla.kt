package mx.lalo.capa

import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.Icon
import androidx.compose.material3.LocalContentColor
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay

/**
 * La isla: rodea la cámara y sustituye a la barra de la capa (así no hay dos barras). En reposo es una pastilla negra;
 * con foco, música o cargador crece hacia abajo, sin tapar los iconos de Android; al tocarla se abre con los controles.
 */
@Composable
fun Isla(alto: Dp, anchoCamara: Dp, abierta: Boolean, alternar: () -> Unit, abrir: (String) -> Unit, alSistema: () -> Unit, modifier: Modifier = Modifier) {
    val foco = AxoDatos.datos.foco
    val musica = Musica.titulo.isNotEmpty() && Musica.sonando
    var carga by remember { mutableStateOf(false) }
    var antes by remember { mutableStateOf(Sistema.cargando) }
    LaunchedEffect(Sistema.cargando) { if (Sistema.cargando && !antes) { carga = true; delay(4500); carga = false }; antes = Sistema.cargando }
    val activa = foco != null || musica || carga
    if (musica) OlaActiva()
    val pantalla = LocalConfiguration.current.screenWidthDp.dp
    val radio by animateDpAsState(if (abierta) 34.dp else if (activa) 20.dp else 18.dp, label = "r")
    val claro = LocalPaleta.current.oscuro.primary
    CompositionLocalProvider(LocalContentColor provides Color(0xFFF3EFF1)) {
        // Android se queda con los toques sobre su barra: en reposo la isla también responde un poco más abajo (el hilo de Axo)
        if (!activa && !abierta) Box(modifier.padding(top = alto).size(110.dp, 20.dp).clickable(remember { MutableInteractionSource() }, null, onClick = alternar))
        Box(modifier.padding(top = 3.dp).clip(RoundedCornerShape(radio)).background(Color.Black)
            .clickable(remember { MutableInteractionSource() }, null, onClick = alternar)
            .animateContentSize(if (Ajustes.optimizado) tween(140) else spring(dampingRatio = 0.72f, stiffness = 380f)),
            contentAlignment = Alignment.TopCenter) {
            when {
                abierta -> Column(Modifier.width(minOf(pantalla - 16.dp, 430.dp)).padding(top = alto, start = 16.dp, end = 16.dp, bottom = 14.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    if (Musica.titulo.isNotEmpty()) FilaMusica(claro) { abrir("musica") }
                    if (foco != null) FilaFoco(foco, claro)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Medida("RAM", "${(Sistema.ram * 100).toInt()} %", Sistema.ram, claro, Modifier.weight(1f), alSistema)
                        Medida("Batería", "${Sistema.bateria} %", Sistema.bateria / 100f, claro, Modifier.weight(1f), alSistema)
                        Medida("Espacio", "${(Sistema.disco * 100).toInt()} %", Sistema.disco, claro, Modifier.weight(1f), alSistema)
                    }
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        Accion(Icons.Rounded.Pets, Ajustes.nombre) { abrir("axo") }
                        Accion(Icons.Rounded.MusicNote, "Música") { abrir("musica") }
                        Accion(Icons.Rounded.Memory, "Sistema", alSistema)
                        Accion(Icons.Rounded.Widgets, "Widgets") { abrir("widgets") }
                        Accion(Icons.Rounded.Settings, "Ajustes") { abrir("ajustes") }
                    }
                }
                activa -> Row(Modifier.width(188.dp).padding(top = alto - 4.dp, start = 12.dp, end = 12.dp, bottom = 5.dp).height(24.dp), verticalAlignment = Alignment.CenterVertically) {
                    @Suppress("UNUSED_VARIABLE") val t = Axo.reloj
                    when {
                        carga -> { Icon(Icons.Rounded.Bolt, null, Modifier.size(18.dp), tint = Color(0xFF7FE08A)); Spacer(Modifier.width(6.dp))
                            Text("Cargando", Modifier.weight(1f), fontSize = 13.sp); Text("${Sistema.bateria} %", fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = Color(0xFF7FE08A)) }
                        foco != null -> { Icon(if (foco.pausado != null) Icons.Rounded.Pause else Icons.Rounded.Timer, null, Modifier.size(17.dp), tint = claro); Spacer(Modifier.width(6.dp))
                            Text(foco.etiqueta.ifEmpty { "Foco" }, Modifier.weight(1f), fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(restante(foco), fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = claro) }
                        else -> { Caratula(22.dp); Spacer(Modifier.width(8.dp)); Text(Musica.titulo, Modifier.weight(1f), fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis); Spacer(Modifier.width(6.dp)); if (Ola.viva) DibujoOla(claro, Modifier.size(34.dp, 16.dp)) else Barritas(claro) }
                    }
                }
                else -> Spacer(Modifier.size(maxOf(anchoCamara + 14.dp, 46.dp), (alto - 6.dp).coerceAtLeast(16.dp)))
            }
        }
    }
}

private fun restante(f: Foco): String {
    val r = maxOf(0, if (f.pausado != null) f.fin - f.pausado else f.fin - AxoDatos.ahora())
    return "%d:%02d".format(r / 60, r % 60)
}

@Composable
private fun Caratula(tam: Dp) {
    val arte = Musica.arte
    Box(Modifier.size(tam).clip(RoundedCornerShape(tam / 4)).background(Color(0xFF2B2629)), contentAlignment = Alignment.Center) {
        if (arte != null) Image(arte.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop) else Icon(Icons.Rounded.MusicNote, null, Modifier.size(tam * 0.6f))
    }
}

/** Barritas que se mueven mientras suena (es adorno: Android no da el audio de otras apps sin micrófono). */
@Composable
private fun Barritas(color: Color) {
    val t = rememberInfiniteTransition(label = "b")
    Row(Modifier.height(14.dp), horizontalArrangement = Arrangement.spacedBy(2.dp), verticalAlignment = Alignment.CenterVertically) {
        listOf(420, 300, 520, 360).forEach { ms ->
            val f by t.animateFloat(0.25f, 1f, infiniteRepeatable(tween(ms, easing = LinearEasing), RepeatMode.Reverse), label = "b$ms")
            Box(Modifier.width(3.dp).fillMaxHeight().graphicsLayer { scaleY = f }.clip(RoundedCornerShape(2.dp)).background(color))
        }
    }
}

@Composable
private fun FilaMusica(color: Color, abrir: () -> Unit) = Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
    Row(Modifier.weight(1f).clickable(onClick = abrir), verticalAlignment = Alignment.CenterVertically) {
        Caratula(52.dp); Spacer(Modifier.width(12.dp))
        Column { Text(Musica.titulo, fontSize = 15.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            Text(Musica.artista, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, color = Color(0xFFB9B1B5)) }
    }
    val blanco = LocalContentColor.current
    BotonIcono(Icons.Rounded.SkipPrevious, "Anterior", tinte = blanco) { Musica.anterior() }
    BotonIcono(if (Musica.sonando) Icons.Rounded.Pause else Icons.Rounded.PlayArrow, "Reproducir", tam = 46.dp, tinte = color) { Musica.tocar() }
    BotonIcono(Icons.Rounded.SkipNext, "Siguiente", tinte = blanco) { Musica.siguiente() }
}

@Composable
private fun FilaFoco(f: Foco, color: Color) = Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
    @Suppress("UNUSED_VARIABLE") val t = Axo.reloj
    Column(Modifier.weight(1f)) { Text(if (f.etiqueta.isEmpty()) "Foco" else f.etiqueta.replaceFirstChar { it.uppercase() }, fontSize = 13.sp, color = Color(0xFFB9B1B5))
        Text(restante(f), fontSize = 28.sp, fontWeight = FontWeight.SemiBold, color = color) }
    val blanco = LocalContentColor.current
    if (f.pausado == null) BotonIcono(Icons.Rounded.Pause, "Pausa", tinte = blanco) { AxoDatos.focoPausa() } else BotonIcono(Icons.Rounded.PlayArrow, "Seguir", tinte = blanco) { AxoDatos.focoSeguir() }
    BotonIcono(Icons.Rounded.Stop, "Cortar", tinte = blanco) { AxoDatos.focoCortar() }
}

@Composable
private fun Medida(n: String, v: String, f: Float, color: Color, modifier: Modifier, alTocar: () -> Unit) =
    Column(modifier.clip(RoundedCornerShape(16.dp)).background(Color(0xFF1D1A1C)).clickable(onClick = alTocar).padding(horizontal = 12.dp, vertical = 9.dp)) {
        Text(n, fontSize = 11.sp, color = Color(0xFFB9B1B5)); Text(v, fontSize = 17.sp, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(4.dp))
        Box(Modifier.fillMaxWidth().height(4.dp).clip(RoundedCornerShape(2.dp)).background(Color(0xFF3A3538))) { Box(Modifier.fillMaxWidth(f.coerceIn(0f, 1f)).fillMaxHeight().background(color)) }
    }

@Composable
private fun Accion(icono: ImageVector, nombre: String, alTocar: () -> Unit) =
    Column(Modifier.clip(RoundedCornerShape(14.dp)).clickable(onClick = alTocar).widthIn(min = 58.dp).padding(vertical = 6.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Icon(icono, null, Modifier.size(24.dp)); Spacer(Modifier.height(3.dp)); Text(nombre, fontSize = 11.sp, maxLines = 1)
    }
