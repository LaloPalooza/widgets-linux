package mx.lalo.capa

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.ExpandMore
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

@Composable
fun Boton(texto: String, icono: ImageVector? = null, activo: Boolean = false, modifier: Modifier = Modifier, onClick: () -> Unit) {
    val c = MaterialTheme.colorScheme
    Row(modifier.clip(RoundedCornerShape(50)).background(if (activo) c.primary else c.secondaryContainer.copy(alpha = 0.85f))
        .clickable(onClick = onClick).padding(horizontal = 14.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        if (icono != null) Icon(icono, null, Modifier.size(18.dp), tint = if (activo) c.onPrimary else c.onSecondaryContainer)
        Text(texto, color = if (activo) c.onPrimary else c.onSecondaryContainer, fontSize = 13.sp, fontWeight = FontWeight.Medium, maxLines = 1)
    }
}

@Composable
fun BotonIcono(icono: ImageVector, desc: String?, modifier: Modifier = Modifier, tam: Dp = 40.dp, relleno: Boolean = false,
               tinte: Color = MaterialTheme.colorScheme.onSurface, onClick: () -> Unit) {
    val c = MaterialTheme.colorScheme
    Box(modifier.size(tam).clip(CircleShape).then(if (relleno) Modifier.background(c.primary) else Modifier).clickable(onClick = onClick),
        contentAlignment = Alignment.Center) {
        Icon(icono, desc, Modifier.size(tam * 0.55f), tint = if (relleno) c.onPrimary else tinte)
    }
}

@Composable
fun Etiqueta(texto: String, modifier: Modifier = Modifier) =
    Text(texto.uppercase(), modifier, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)

@Composable
fun Tarjeta(modifier: Modifier = Modifier, contenido: @Composable ColumnScope.() -> Unit) {
    Column(modifier.clip(RoundedCornerShape(16.dp)).background(MaterialTheme.colorScheme.surfaceContainerHighest.copy(alpha = 0.55f))
        .padding(12.dp), content = contenido)
}

@Composable
fun Campo(valor: String, alCambiar: (String) -> Unit, pista: String, modifier: Modifier = Modifier, alEnviar: (() -> Unit)? = null,
          teclado: KeyboardOptions = KeyboardOptions(imeAction = if (alEnviar != null) ImeAction.Send else ImeAction.Default),
          final: @Composable RowScope.() -> Unit = {}) {
    val c = MaterialTheme.colorScheme
    Row(modifier.clip(RoundedCornerShape(50)).background(c.surfaceContainerHighest.copy(alpha = 0.7f)).padding(start = 16.dp, end = 4.dp),
        verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.weight(1f).padding(vertical = 12.dp)) {
            if (valor.isEmpty()) Text(pista, color = c.onSurfaceVariant.copy(alpha = 0.7f), fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
            BasicTextField(valor, alCambiar, singleLine = true, textStyle = MaterialTheme.typography.bodyMedium.copy(color = c.onSurface),
                cursorBrush = SolidColor(c.primary), keyboardOptions = teclado,
                keyboardActions = KeyboardActions(onSend = { alEnviar?.invoke() }, onDone = { alEnviar?.invoke() }), modifier = Modifier.fillMaxWidth())
        }
        final()
    }
}

@Composable
fun Interruptor(texto: String, valor: Boolean, detalle: String? = null, alCambiar: (Boolean) -> Unit) {
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).clickable { alCambiar(!valor) }.padding(vertical = 6.dp, horizontal = 4.dp),
        verticalAlignment = Alignment.CenterVertically) {
        Column(Modifier.weight(1f)) {
            Text(texto, fontSize = 14.sp, color = MaterialTheme.colorScheme.onSurface)
            if (detalle != null) Text(detalle, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Switch(valor, alCambiar, colors = SwitchDefaults.colors(checkedTrackColor = MaterialTheme.colorScheme.primary))
    }
}

@Composable
fun Deslizador(texto: String, valor: Float, rango: ClosedFloatingPointRange<Float>, mostrar: String, alCambiar: (Float) -> Unit) {
    Column(Modifier.fillMaxWidth().padding(horizontal = 4.dp)) {
        Row { Text(texto, fontSize = 14.sp, modifier = Modifier.weight(1f)); Text(mostrar, fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant) }
        Slider(valor, alCambiar, valueRange = rango, colors = SliderDefaults.colors(thumbColor = MaterialTheme.colorScheme.primary,
            activeTrackColor = MaterialTheme.colorScheme.primary))
    }
}

@Composable
fun Opciones(opciones: List<Pair<String, String>>, valor: String, alCambiar: (String) -> Unit) {
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(50)).background(MaterialTheme.colorScheme.surfaceContainerHighest.copy(alpha = 0.6f)).padding(3.dp)) {
        opciones.forEach { (id, nombre) ->
            val sel = id == valor
            Box(Modifier.weight(1f).clip(RoundedCornerShape(50)).background(if (sel) MaterialTheme.colorScheme.primary else Color.Transparent)
                .clickable { alCambiar(id) }.padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
                Text(nombre, fontSize = 13.sp, color = if (sel) MaterialTheme.colorScheme.onPrimary else MaterialTheme.colorScheme.onSurface, maxLines = 1)
            }
        }
    }
}

/** Sección plegable (como comun/Secciones.qml del panel de Ajustes en Linux). */
@Composable
fun Seccion(titulo: String, icono: ImageVector, abiertaAlInicio: Boolean = false, contenido: @Composable ColumnScope.() -> Unit) {
    var abierta by rememberSaveable(titulo) { mutableStateOf(abiertaAlInicio) }
    val giro by animateFloatAsState(if (abierta) 180f else 0f, label = "g")
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(MaterialTheme.colorScheme.surfaceContainerHighest.copy(alpha = 0.45f))) {
        Row(Modifier.fillMaxWidth().clickable { abierta = !abierta }.padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Icon(icono, null, tint = MaterialTheme.colorScheme.primary)
            Spacer(Modifier.width(12.dp))
            Text(titulo, fontWeight = FontWeight.SemiBold, fontSize = 15.sp, modifier = Modifier.weight(1f))
            Icon(Icons.Rounded.ExpandMore, null, Modifier.rotate(giro))
        }
        AnimatedVisibility(abierta) {
            Column(Modifier.padding(start = 14.dp, end = 14.dp, bottom = 14.dp), verticalArrangement = Arrangement.spacedBy(8.dp), content = contenido)
        }
    }
}

@Composable
fun Barra(fraccion: Float, modifier: Modifier = Modifier, color: Color = MaterialTheme.colorScheme.primary, alto: Dp = 8.dp) {
    Box(modifier.fillMaxWidth().height(alto).clip(RoundedCornerShape(4.dp)).background(MaterialTheme.colorScheme.surfaceContainerHighest)) {
        Box(Modifier.fillMaxWidth(fraccion.coerceIn(0f, 1f)).height(alto).clip(RoundedCornerShape(4.dp)).background(color))
    }
}
