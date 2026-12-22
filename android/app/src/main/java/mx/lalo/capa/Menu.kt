package mx.lalo.capa

import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.Image
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowRight
import androidx.compose.material.icons.automirrored.rounded.KeyboardArrowLeft
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.Settings
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

/** Menú de inicio estilo Windows 11 (menu/qml/MenuApps.qml): buscador, ancladas y todas las apps de la A a la Z. */
@Composable
fun MenuApps(pagina: Int, alCerrar: () -> Unit, alAjustes: () -> Unit) {
    val ctx = LocalContext.current
    var buscar by rememberSaveable { mutableStateOf("") }
    var todas by rememberSaveable { mutableStateOf(false) }
    val q = Apps.plano(buscar.trim())
    val lista = when {
        q.isNotEmpty() -> Apps.lista.filter { Apps.plano(it.nombre).contains(q) || it.paquete.contains(q) }
            .sortedBy { if (Apps.plano(it.nombre).startsWith(q)) 0 else 1 }
        todas -> Apps.lista
        else -> Apps.ancladasOPorDefecto()
    }
    fun abrir(a: Apps.App) { Apps.abrir(ctx, a); alCerrar() }

    Column(Modifier.fillMaxSize().padding(16.dp)) {
        Campo(buscar, { buscar = it }, "Busca apps", alEnviar = { lista.firstOrNull()?.let(::abrir) }) {
            Icon(Icons.Rounded.Search, null, Modifier.padding(end = 10.dp), tint = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Spacer(Modifier.height(14.dp))
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text(if (q.isNotEmpty()) "Resultados" else if (todas) "Todas las apps" else "Ancladas", fontWeight = FontWeight.SemiBold,
                fontSize = 15.sp, modifier = Modifier.weight(1f))
            if (q.isEmpty()) Boton(if (todas) "Atrás" else "Todas", if (todas) Icons.AutoMirrored.Rounded.KeyboardArrowLeft else Icons.AutoMirrored.Rounded.KeyboardArrowRight) { todas = !todas }
        }
        Spacer(Modifier.height(8.dp))
        LazyVerticalGrid(GridCells.Fixed(if (todas && q.isEmpty()) 1 else 4), Modifier.weight(1f), contentPadding = PaddingValues(vertical = 4.dp),
            verticalArrangement = Arrangement.spacedBy(if (todas) 0.dp else 10.dp)) {
            if (todas && q.isEmpty()) {
                var letra = ""
                lista.forEach { a ->
                    val l = Apps.plano(a.nombre).firstOrNull()?.uppercase() ?: "#"
                    if (l != letra) { letra = l; item(span = { GridItemSpan(1) }, key = "letra$l") {
                        Text(l, Modifier.padding(start = 8.dp, top = 10.dp, bottom = 2.dp), color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.Bold) } }
                    item(key = a.clave) { IconoApp(a, true, pagina, ::abrir) }
                }
            } else items(lista, key = { it.clave }) { IconoApp(it, false, pagina, ::abrir) }
        }
        // Pie: nombre y ajustes (como el usuario y el botón de apagado del menú de Windows 11)
        Row(Modifier.fillMaxWidth().padding(top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            Ajolote(Modifier.size(40.dp, 35.dp), "normal", "")
            Spacer(Modifier.width(8.dp))
            Text(Ajustes.nombre, Modifier.weight(1f), fontWeight = FontWeight.Medium)
            BotonIcono(Icons.Rounded.Settings, "Ajustes de la capa", onClick = alAjustes)
        }
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun IconoApp(a: Apps.App, fila: Boolean, pagina: Int, abrir: (Apps.App) -> Unit) {
    val ctx = LocalContext.current
    var menu by remember { mutableStateOf(false) }
    Box {
        val mod = Modifier.clip(RoundedCornerShape(14.dp)).combinedClickable(onClick = { abrir(a) }, onLongClick = { menu = true })
        if (fila) Row(mod.fillMaxWidth().padding(horizontal = 8.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
            Image(a.icono, null, Modifier.size(36.dp)); Spacer(Modifier.width(12.dp)); Text(a.nombre, fontSize = 14.sp)
        } else Column(mod.padding(4.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Image(a.icono, null, Modifier.size(46.dp))
            Spacer(Modifier.height(4.dp))
            Text(a.nombre, fontSize = 11.sp, maxLines = 1, overflow = TextOverflow.Ellipsis, textAlign = TextAlign.Center, modifier = Modifier.fillMaxWidth())
        }
        DropdownMenu(menu, { menu = false }) {
            DropdownMenuItem({ Text("Poner en inicio") }, { Escritorio.agregarApp(a, pagina.coerceAtLeast(0)); menu = false })
            DropdownMenuItem({ Text(if (Apps.anclada(a)) "Desanclar del menú" else "Anclar en el menú") }, { Apps.alternarAncla(a); menu = false })
            DropdownMenuItem({ Text("Información de la app") }, { Apps.info(ctx, a); menu = false })
            DropdownMenuItem({ Text("Desinstalar") }, { Apps.desinstalar(ctx, a); menu = false })
        }
    }
}
