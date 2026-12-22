package mx.lalo.capa

import android.accessibilityservice.AccessibilityService
import android.app.usage.UsageEvents
import android.app.usage.UsageStatsManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.view.accessibility.AccessibilityEvent
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/** Servicio de accesibilidad que aprieta botones del sistema. No puede ver la pantalla (res/xml/atajos.xml); solo al dividirla pregunta qué app quedó al frente. */
class Atajos : AccessibilityService() {
    companion object {
        var vivo by mutableStateOf<Atajos?>(null)
        /** Hace la acción o, si falta activarlo, lleva a su ajuste. */
        fun hacer(ctx: Context, accion: Int, desde: Int = 24): Boolean {
            if (Build.VERSION.SDK_INT < desde) { Escritorio.avisar("Tu versión de Android no lo permite"); return false }
            vivo?.let { return it.performGlobalAction(accion) }
            Escritorio.avisar("Activa «Atajos de la Capa de Lalo» en Accesibilidad")
            irA(ctx, Settings.ACTION_ACCESSIBILITY_SETTINGS); return false
        }
    }
    override fun onServiceConnected() { vivo = this }
    override fun onUnbind(intent: Intent?): Boolean { vivo = null; return super.onUnbind(intent) }
    private var esperando: ((String) -> Unit)? = null
    private fun oir(f: ((String) -> Unit)?) {
        esperando = f
        serviceInfo = serviceInfo?.apply { eventTypes = if (f != null) AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED else 0 }
    }
    override fun onAccessibilityEvent(e: AccessibilityEvent?) { e?.packageName?.let { esperando?.invoke(it.toString()) } }

    /** Con «a» ya abierta: divide y, cuando el sistema terminó de acomodarse, manda «lado» a la otra mitad. */
    fun dividir(a: String, lado: Intent) {
        val mano = Handler(Looper.getMainLooper()); var paso = 0
        fun segunda() { if (paso != 2) return; paso = 3; oir(null); mano.postDelayed({ try { startActivity(lado) } catch (_: Exception) { } }, 500) }
        fun primera() { if (paso != 0) return; paso = 1
            mano.postDelayed({ paso = 2; if (!performGlobalAction(GLOBAL_ACTION_TOGGLE_SPLIT_SCREEN)) { Escritorio.avisar("Esa app no deja dividir la pantalla"); paso = 3; oir(null) } else mano.postDelayed({ segunda() }, 2500) }, 500) }
        oir { p -> if (paso == 0 && p == a) primera() else if (paso == 2 && p != a) segunda() }
        mano.postDelayed({ primera() }, 5000)       // por si no llegó el aviso
    }
    override fun onInterrupt() {}
}

/** Lo último que usaste y tus parejas de pantalla dividida. */
object Recientes {
    data class Reciente(val app: Apps.App, val cuando: Long, val hoy: Long)
    var lista by mutableStateOf<List<Reciente>>(emptyList())
    val parejas get() = Ajustes.parejas.split("|").mapNotNull { p -> p.split(">").takeIf { it.size == 2 }?.let { it[0] to it[1] } }

    /** Android solo cuenta lo que usas si diste «Datos de uso»; sin eso queda lo que abriste desde la capa. */
    fun anotar(clave: String) {
        val l = listOf("$clave=${System.currentTimeMillis()}") + Ajustes.historial.split("|").filter { it.isNotEmpty() && it.substringBefore('=') != clave }
        Ajustes.historial = l.take(16).joinToString("|")
    }

    suspend fun cargar(ctx: Context) = withContext(Dispatchers.IO) {
        val visto = LinkedHashMap<String, Long>()
        Ajustes.historial.split("|").forEach { h -> if ('=' in h) visto[h.substringBefore('/')] = h.substringAfter('=').toLongOrNull() ?: 0L }
        val hoy = HashMap<String, Long>()
        if (Sistema.usoPermitido(ctx)) {
            val us = ctx.getSystemService(UsageStatsManager::class.java); val t = System.currentTimeMillis()
            val ev = us.queryEvents(t - 86_400_000L, t); val e = UsageEvents.Event()
            while (ev.hasNextEvent()) { ev.getNextEvent(e); if (e.eventType == UsageEvents.Event.MOVE_TO_FOREGROUND) visto[e.packageName] = e.timeStamp }
            val desde = java.time.LocalDate.now().atStartOfDay(java.time.ZoneId.systemDefault()).toInstant().toEpochMilli()
            us.queryAndAggregateUsageStats(desde, t).values.forEach { hoy[it.packageName] = it.totalTimeInForeground }
        }
        lista = visto.entries.sortedByDescending { it.value }.mapNotNull { (p, c) -> Apps.lista.find { it.paquete == p }?.let { Reciente(it, c, hoy[p] ?: 0L) } }.take(12)
    }

    fun hace(t: Long, ahora: Long = System.currentTimeMillis()): String { val m = (ahora - t) / 60_000
        return when { m < 1 -> "ahora"; m < 60 -> "hace $m min"; m < 1440 -> "hace ${m / 60} h"; else -> "ayer" } }

    private fun intento(a: Apps.App) = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setComponent(ComponentName(a.paquete, a.clase)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)

    /**
     * Abre las dos en pantalla dividida. Con el servicio: abre la primera, «aprieta» dividir y manda la segunda al otro lado.
     * Sin él, se le pide a Android con FLAG_ACTIVITY_LAUNCH_ADJACENT, que en varios celulares solo funciona desde Android 12L.
     */
    fun juntas(ctx: Context, a: Apps.App, b: Apps.App) {
        val mano = Handler(Looper.getMainLooper()); val app = ctx.applicationContext
        val lado = intento(b).addFlags(Intent.FLAG_ACTIVITY_LAUNCH_ADJACENT)
        try {
            anotar(b.clave); anotar(a.clave)
            val s = Atajos.vivo
            // desde el servicio, Android deja abrir la segunda aunque la capa ya no esté al frente
            if (s != null) { s.dividir(a.paquete, lado); ctx.startActivity(intento(a)) }
            else { ctx.startActivity(intento(a)); mano.postDelayed({ try { (if (ctx is android.app.Activity) ctx else app).startActivity(lado) } catch (_: Exception) { } }, 350) }
        } catch (_: Exception) { Escritorio.avisar("Android no dejó abrirlas juntas") }
    }
    fun guardarPareja(a: String, b: String) { Ajustes.parejas = (listOf(a to b) + parejas.filterNot { setOf(it.first, it.second) == setOf(a, b) }).take(6).joinToString("|") { "${it.first}>${it.second}" } }
    fun quitarPareja(p: Pair<String, String>) { Ajustes.parejas = (parejas - p).joinToString("|") { "${it.first}>${it.second}" } }
}

@Composable
fun PanelRecientes(cerrar: () -> Unit) {
    val ctx = LocalContext.current; val c = MaterialTheme.colorScheme
    var primera by remember { mutableStateOf<Apps.App?>(null) }        // eligiendo pareja
    var editar by remember { mutableStateOf(false) }
    LaunchedEffect(Apps.lista) { Recientes.cargar(ctx) }
    val l = Recientes.lista; val parejas = Recientes.parejas.mapNotNull { p -> val a = Apps.de(p.first); val b = Apps.de(p.second); if (a != null && b != null) Triple(p, a, b) else null }
    Column(Modifier.fillMaxSize().padding(horizontal = 16.dp).padding(top = 18.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) { Text(if (primera == null) "Recientes" else "Elige la otra app", fontSize = 24.sp, lineHeight = 28.sp)
                Text(primera?.let { "Va junto a ${it.nombre}" } ?: "${l.size} en las últimas 24 h", fontSize = 12.5.sp, color = c.onSurfaceVariant) }
            if (primera != null) Boton("Cancelar") { primera = null }
            else Boton("Ventanas abiertas", Icons.Rounded.ViewCarousel) { if (Atajos.hacer(ctx, AccessibilityService.GLOBAL_ACTION_RECENTS)) cerrar() }
        }
        Spacer(Modifier.height(16.dp))
        if (parejas.isNotEmpty() && primera == null) {
            Row(verticalAlignment = Alignment.CenterVertically) { Text("Pantalla dividida", Modifier.weight(1f), fontSize = 13.sp, color = c.onSurfaceVariant); Text(if (editar) "Listo" else "Editar", Modifier.clip(RoundedCornerShape(50)).clickable { editar = !editar }.padding(horizontal = 10.dp, vertical = 4.dp), fontSize = 13.sp, color = c.primary) }
            Row(Modifier.padding(top = 6.dp, bottom = 16.dp).horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                parejas.forEach { (p, a, b) -> Row(Modifier.clip(RoundedCornerShape(20.dp)).background(c.onSurface.copy(alpha = 0.06f)).border(1.dp, c.onSurface.copy(alpha = 0.07f), RoundedCornerShape(20.dp))
                    .clickable { if (editar) Recientes.quitarPareja(p) else { cerrar(); Recientes.juntas(ctx, a, b) } }.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                    Image(a.icono, a.nombre, Modifier.size(38.dp)); Box(Modifier.padding(horizontal = 7.dp).size(1.dp, 26.dp).background(c.onSurface.copy(alpha = 0.25f))); Image(b.icono, b.nombre, Modifier.size(38.dp))
                    if (editar) Icon(Icons.Rounded.Close, "Quitar pareja", Modifier.padding(start = 8.dp).size(18.dp), tint = c.error) } }
            }
        }
        val opciones = if (primera == null) l else l.filter { it.app != primera } + Apps.lista.filter { a -> a != primera && l.none { it.app == a } }.map { Recientes.Reciente(it, 0L, 0L) }
        LazyVerticalGrid(GridCells.Fixed(2), Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(10.dp), horizontalArrangement = Arrangement.spacedBy(10.dp), contentPadding = PaddingValues(bottom = 16.dp)) {
            if (!Sistema.usoPermitido(ctx) && primera == null) item(span = { GridItemSpan(2) }) { Row(Modifier.clip(RoundedCornerShape(20.dp)).background(c.onSurface.copy(alpha = 0.05f)).padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("Solo se ven las apps que abriste desde la capa. Con «Datos de uso» salen todas.", Modifier.weight(1f), fontSize = 13.sp, lineHeight = 17.sp, color = c.onSurfaceVariant); Spacer(Modifier.width(10.dp)); Boton("Dar acceso") { irA(ctx, Settings.ACTION_USAGE_ACCESS_SETTINGS) } } }
            items(opciones, key = { it.app.clave }) { r ->
                val f = RoundedCornerShape(22.dp)
                Column(Modifier.fillMaxWidth().clip(f).background(c.onSurface.copy(alpha = 0.055f)).border(1.dp, c.onSurface.copy(alpha = 0.07f), f)
                    .clickable { val p = primera; cerrar(); if (p == null) Apps.abrir(ctx, r.app) else { Recientes.guardarPareja(p.clave, r.app.clave); Recientes.juntas(ctx, p, r.app) } }.padding(12.dp)) {
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.Top) {
                        Image(r.app.icono, null, Modifier.size(44.dp)); Spacer(Modifier.weight(1f))
                        if (primera == null) { BotonIcono(Icons.Rounded.VerticalSplit, "Dividir pantalla con ${r.app.nombre}", tam = 34.dp, tinte = c.onSurfaceVariant) { primera = r.app }
                            BotonIcono(Icons.Rounded.Info, "Detener o ver ${r.app.nombre}", tam = 34.dp, tinte = c.onSurfaceVariant) { Apps.info(ctx, r.app) } }
                    }
                    Text(r.app.nombre, Modifier.padding(top = 12.dp), fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    if (r.cuando > 0) Text(Recientes.hace(r.cuando) + if (r.hoy >= 60_000) " · ${Sistema.duracion(r.hoy / 1000)} hoy" else "", fontSize = 11.5.sp, color = c.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
            }
            if (l.isEmpty() && primera == null) item(span = { GridItemSpan(2) }) { Text("Aquí van a salir las apps que abras.", Modifier.padding(8.dp), fontSize = 14.sp, color = c.onSurfaceVariant) }
        }
    }
}
