package mx.lalo.capa

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.util.LruCache
import androidx.compose.animation.Crossfade
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Brush
import androidx.compose.material.icons.rounded.Refresh
import androidx.compose.material.icons.rounded.Star
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Semaphore
import kotlinx.coroutines.sync.withPermit
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import org.w3c.dom.Element
import java.io.ByteArrayInputStream
import java.io.File
import java.text.SimpleDateFormat
import java.util.Locale
import javax.xml.parsers.DocumentBuilderFactory

/** Noticias de espectáculos y belleza (noticias/noticias.py): RSS en español, sin cuentas; copia guardada y descarga cada 30 min al verlas. */
object Noticias {
    data class Nota(val titulo: String, val enlace: String, val fecha: Long, val fuente: String, val categoria: String, val imagen: String)

    // las mismas fuentes que noticias.py
    val FUENTES = listOf(
        Triple("Vogue México", "belleza", "https://www.vogue.mx/feed/rss"),
        Triple("Glamour México", "belleza", "https://www.glamour.mx/feed/rss"),
        Triple("Elle España", "belleza", "https://www.elle.com/es/rss/all.xml/"),
        Triple("Cosmopolitan", "belleza", "https://www.cosmopolitan.com/es/rss/all.xml/"),
        Triple("¡Hola!", "espectaculos", "https://www.hola.com/feeds/rss/any/any/50.xml"),
        Triple("Quién", "espectaculos", "https://www.quien.com/rss"),
        Triple("Infobae Teleshow", "espectaculos", "https://www.infobae.com/arc/outboundfeeds/rss/category/teleshow/"),
    )
    private const val CADA = 30 * 60_000L
    private const val MAXIMO = 80

    var lista by mutableStateOf<List<Nota>>(emptyList())
    var errores by mutableStateOf<List<String>>(emptyList())
    var cargando by mutableStateOf(false)
    private var actualizado = 0L
    private var leida = false

    suspend fun abrir(ctx: Context, forzar: Boolean = false) {
        if (cargando) return
        val f = File(ctx.filesDir, "noticias.json")
        if (!leida) {
            leida = true
            withContext(Dispatchers.IO) { try { JSONObject(f.readText()) } catch (_: Exception) { null } }?.let { o ->
                actualizado = o.optLong("actualizado"); val a = o.optJSONArray("noticias") ?: JSONArray()
                lista = (0 until a.length()).map { a.getJSONObject(it) }.map { Nota(it.getString("titulo"), it.getString("enlace"), it.optLong("fecha"), it.optString("fuente"), it.optString("categoria"), it.optString("imagen")) }
            }
        }
        if (!forzar && lista.isNotEmpty() && System.currentTimeMillis() - actualizado in 0 until CADA) return
        cargando = true
        try {
            val r = coroutineScope { FUENTES.map { (n, c, u) -> async(Dispatchers.IO) { n to try { parsear(Fondo.descargar(u), n, c) } catch (_: Exception) { null } } }.awaitAll() }
            errores = r.filter { it.second == null }.map { it.first }
            val nuevas = juntar(r.mapNotNull { it.second }.flatten())
            if (nuevas.isEmpty()) return            // sin red: se queda lo anterior
            lista = nuevas; actualizado = System.currentTimeMillis()
            withContext(Dispatchers.IO) { try {
                f.writeText(JSONObject().put("actualizado", actualizado).put("noticias", JSONArray(nuevas.map { JSONObject().put("titulo", it.titulo).put("enlace", it.enlace)
                    .put("fecha", it.fecha).put("fuente", it.fuente).put("categoria", it.categoria).put("imagen", it.imagen) })).toString())
            } catch (_: Exception) { } }
        } finally { cargando = false }
    }

    fun juntar(l: List<Nota>) = l.sortedByDescending { it.fecha }.distinctBy { it.enlace }.take(MAXIMO)

    // ---------- RSS y Atom ----------
    private const val MEDIA = "http://search.yahoo.com/mrss/"
    private const val CONTENT = "http://purl.org/rss/1.0/modules/content/"
    private val ENTIDADES = mapOf("amp" to "&", "lt" to "<", "gt" to ">", "quot" to "\"", "apos" to "'", "nbsp" to " ", "aacute" to "á", "eacute" to "é", "iacute" to "í",
        "oacute" to "ó", "uacute" to "ú", "ntilde" to "ñ", "iquest" to "¿", "iexcl" to "¡", "hellip" to "…", "ldquo" to "“", "rdquo" to "”", "lsquo" to "‘", "rsquo" to "’", "ndash" to "–", "mdash" to "—", "laquo" to "«", "raquo" to "»")
    fun sinEntidades(t: String) = Regex("&(#x?[0-9a-fA-F]+|[a-zA-Z]+);").replace(t) { m ->
        val e = m.groupValues[1]
        if (e.startsWith("#")) try { String(Character.toChars(if (e[1] == 'x' || e[1] == 'X') e.drop(2).toInt(16) else e.drop(1).toInt())) } catch (_: Exception) { "" } else ENTIDADES[e] ?: m.value }
    fun limpiar(t: String, largo: Int = 160): String {
        val s = sinEntidades(sinEntidades(t).replace(Regex("<[^>]+>"), " ")).replace(Regex("\\s+"), " ").trim()
        return if (s.length <= largo) s else s.take(largo).substringBeforeLast(' ') + "…"
    }
    fun fecha(t: String): Long {
        for (f in listOf("EEE, dd MMM yyyy HH:mm:ss Z", "EEE, dd MMM yyyy HH:mm:ss zzz", "yyyy-MM-dd'T'HH:mm:ssXXX", "yyyy-MM-dd'T'HH:mm:ss.SSSXXX"))
            try { return SimpleDateFormat(f, Locale.US).parse(t.trim())!!.time } catch (_: Exception) { }
        return 0
    }
    private fun Element.hijos(ns: String?, n: String): List<Element> = (0 until childNodes.length).mapNotNull { childNodes.item(it) as? Element }
        .filter { it.localName == n && (ns == null || it.namespaceURI == ns) }
    private fun Element.dice(n: String, ns: String? = null) = hijos(ns, n).firstOrNull { it.namespaceURI != MEDIA }?.textContent?.trim().orEmpty()

    fun parsear(xml: ByteArray, fuente: String, categoria: String): List<Nota> {
        val d = DocumentBuilderFactory.newInstance().apply { isNamespaceAware = true }.newDocumentBuilder().parse(ByteArrayInputStream(xml))
        val items = d.getElementsByTagNameNS("*", "item").let { if (it.length > 0) it else d.getElementsByTagNameNS("*", "entry") }
        return (0 until minOf(items.length, 25)).mapNotNull { k ->
            val it = items.item(k) as Element
            val enlace = it.dice("link").ifEmpty { it.hijos(null, "link").firstOrNull()?.getAttribute("href").orEmpty() }
            val titulo = limpiar(it.dice("title"))
            if (titulo.isEmpty() || !enlace.startsWith("http")) return@mapNotNull null
            val cuerpo = it.dice("encoded", CONTENT).ifEmpty { it.dice("description").ifEmpty { it.dice("summary") } }
            val medios = it.getElementsByTagNameNS(MEDIA, "content").let { l -> (0 until l.length).map { i -> l.item(i) as Element } } +
                it.getElementsByTagNameNS(MEDIA, "thumbnail").let { l -> (0 until l.length).map { i -> l.item(i) as Element } }
            val foto = medios.firstOrNull { m -> m.getAttribute("url").isNotEmpty() && (m.getAttribute("medium") in listOf("", "image")) && !m.getAttribute("type").startsWith("video") }?.getAttribute("url")
                ?: it.hijos(null, "enclosure").firstOrNull { e -> e.getAttribute("type").startsWith("image") }?.getAttribute("url")
                ?: Regex("<img[^>]+src=[\"']([^\"']+)").find(sinEntidades(cuerpo))?.groupValues?.get(1).orEmpty()
            Nota(titulo, enlace, fecha(listOf("pubDate", "updated", "published", "date").firstNotNullOfOrNull { n -> it.dice(n).ifEmpty { null } }.orEmpty()), fuente, categoria, foto.replace("http://", "https://"))
        }
    }

    fun hace(t: Long): String { if (t == 0L) return ""
        val m = ((System.currentTimeMillis() - t) / 60_000).coerceAtLeast(0); return if (m < 60) "hace $m min" else if (m < 1440) "hace ${m / 60} h" else "hace ${m / 1440} d" }
}

/** Imágenes de internet en chiquito: se bajan de a cuatro y se recuerdan las últimas (unos 12 MB). */
object Miniaturas {
    private val cache = object : LruCache<String, ImageBitmap>(12_000) { override fun sizeOf(k: String, v: ImageBitmap) = (v.width * v.height * 4 / 1024).coerceAtLeast(1) }
    private val turno = Semaphore(4)
    fun ya(url: String): ImageBitmap? = cache.get(url)
    suspend fun traer(url: String, ancho: Int): ImageBitmap? = cache.get(url) ?: turno.withPermit { withContext(Dispatchers.IO) {
        try { Fotos.chica(Fondo.descargar(url), ancho)?.asImageBitmap()?.also { cache.put(url, it) } } catch (_: Exception) { null } } }
}

@Composable
fun FotoRed(url: String, icono: ImageVector, modifier: Modifier, ancho: Int = 320) {
    var img by remember(url) { mutableStateOf(if (url.isEmpty()) null else Miniaturas.ya(url)) }
    LaunchedEffect(url) { if (img == null && url.startsWith("https://")) img = Miniaturas.traer(url, ancho) }
    Box(modifier.background(MaterialTheme.colorScheme.secondaryContainer), contentAlignment = Alignment.Center) {
        Crossfade(img, label = "foto") { i -> if (i != null) Image(i, null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            else Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { Icon(icono, null, Modifier.size(24.dp), tint = MaterialTheme.colorScheme.onSecondaryContainer) } }
    }
}

private fun iconoDe(n: Noticias.Nota) = if (n.categoria == "belleza") Icons.Rounded.Brush else Icons.Rounded.Star
fun abrirEnlace(ctx: Context, url: String) = try { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (_: Exception) { Escritorio.avisar("No hay app para abrir eso") }

@Composable
fun PanelNoticias() {
    val ctx = LocalContext.current; val c = MaterialTheme.colorScheme; val alcance = rememberCoroutineScope()
    var filtro by rememberSaveable { mutableStateOf("") }
    LaunchedEffect(Unit) { Noticias.abrir(ctx) }
    val l = Noticias.lista.filter { filtro.isEmpty() || it.categoria == filtro }
    Column(Modifier.fillMaxSize().padding(horizontal = 14.dp, vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(Modifier.weight(1f)) { Opciones(listOf("" to "Todo", "espectaculos" to "Espectáculos", "belleza" to "Belleza"), filtro) { filtro = it } }
            BotonIcono(Icons.Rounded.Refresh, "Actualizar noticias") { alcance.launch { Noticias.abrir(ctx, true) } }
        }
        if (l.isEmpty()) Text(if (Noticias.cargando) "Buscando noticias…" else "Sin noticias por ahora. Revisa la conexión y toca actualizar.", Modifier.padding(8.dp), fontSize = 14.sp, color = c.onSurfaceVariant)
        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(8.dp)) { items(l, key = { it.enlace }) { n ->
            Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(c.surfaceContainerHighest.copy(alpha = 0.5f)).clickable { abrirEnlace(ctx, n.enlace) }.padding(8.dp), verticalAlignment = Alignment.CenterVertically) {
                FotoRed(n.imagen, iconoDe(n), Modifier.size(112.dp, 80.dp).clip(RoundedCornerShape(13.dp))); Spacer(Modifier.width(12.dp))
                Column(Modifier.weight(1f)) { Text(n.titulo, fontSize = 14.sp, lineHeight = 18.sp, fontWeight = FontWeight.Medium, maxLines = 3, overflow = TextOverflow.Ellipsis)
                    Text("${n.fuente} · ${Noticias.hace(n.fecha)}", Modifier.padding(top = 3.dp), fontSize = 12.sp, color = c.onSurfaceVariant, maxLines = 1) } } } }
        if (Noticias.errores.isNotEmpty()) Text("Sin respuesta de: " + Noticias.errores.joinToString(), fontSize = 11.sp, color = c.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

/** Widget: la noticia más nueva en grande y las dos que siguen. */
@Composable
fun WidgetNoticias() {
    val ctx = LocalContext.current; val c = MaterialTheme.colorScheme
    LaunchedEffect(Unit) { Noticias.abrir(ctx) }
    val l = Noticias.lista.take(3)
    if (l.isEmpty()) { Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { Text(if (Noticias.cargando) "Buscando noticias…" else "Sin noticias por ahora", fontSize = 13.sp, color = c.onSurfaceVariant) }; return }
    Column(Modifier.fillMaxSize().padding(10.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) { l.forEach { n ->
        Row(Modifier.fillMaxWidth().weight(1f).clip(RoundedCornerShape(14.dp)).clickable { abrirEnlace(ctx, n.enlace) }, verticalAlignment = Alignment.CenterVertically) {
            FotoRed(n.imagen, iconoDe(n), Modifier.fillMaxHeight().aspectRatio(1.35f, true).clip(RoundedCornerShape(12.dp))); Spacer(Modifier.width(10.dp))
            Column(Modifier.weight(1f)) { Text(n.titulo, fontSize = 13.sp, lineHeight = 16.sp, maxLines = 2, overflow = TextOverflow.Ellipsis); Text("${n.fuente} · ${Noticias.hace(n.fecha)}", fontSize = 11.sp, lineHeight = 14.sp, color = c.onSurfaceVariant, maxLines = 1) } } } }
}
