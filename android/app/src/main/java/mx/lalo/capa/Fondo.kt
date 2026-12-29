package mx.lalo.capa

import android.app.WallpaperManager
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Rect
import android.graphics.drawable.BitmapDrawable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.toArgb
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

/** Fondo de pantalla: vidrio difuminado (desenfoque prerenderizado) y fondos de Wallhaven (módulo «fondos» de Linux). */
object Fondo {
    var version by mutableIntStateOf(0)
    var tono by mutableStateOf<Float?>(null)
    var anchoPantalla = 1080
    var altoPantalla = 2400

    /** Igual desde la app o la pantalla, y aunque el celular esté acostado: si cambiara, el vidrio se haría otra vez. */
    fun medir(ctx: Context) {
        val dm = ctx.applicationContext.resources.displayMetrics
        anchoPantalla = minOf(dm.widthPixels, dm.heightPixels); altoPantalla = maxOf(dm.widthPixels, dm.heightPixels)
    }
    private fun guardado(ctx: Context) = File(ctx.filesDir, "fondo.jpg")

    /** Lee el fondo (el que puso la capa, o el del sistema si hay permiso), lo difumina en chiquito y saca su tono. */
    private val turno = Mutex()
    private var hecho = ""
    /** Lo mismo que ya está hecho no se repite: ni al volver al inicio ni al arrancar (vidrio.png guarda el último). */
    private fun sello(ctx: Context): String {
        if (Vivos.puesto(ctx)) return "vivo ${Ajustes.vivoTono.toInt()} $anchoPantalla $altoPantalla"
        val f = guardado(ctx)
        val de = if (f.exists()) "copia ${f.lastModified()} ${f.length()}" else "sistema " + WallpaperManager.getInstance(ctx).getWallpaperId(WallpaperManager.FLAG_SYSTEM)
        return "1 $de $anchoPantalla $altoPantalla ${Ajustes.desenfoque.toInt()}"
    }
    private fun deDisco(ctx: Context, s: String): Boolean = try {
        val (cual, t) = File(ctx.filesDir, "vidrio.txt").readText().split("\n")
        val b = if (cual == s) BitmapFactory.decodeFile(File(ctx.filesDir, "vidrio.png").path) else null
        if (b != null) { tono = t.toFloat(); Vidrio.difuso = b.asImageBitmap() }
        b != null
    } catch (_: Exception) { false }

    suspend fun cargar(ctx: Context) = withContext(Dispatchers.Default) { turno.withLock {
        val s = sello(ctx)
        if (s == hecho && Vidrio.difuso != null) return@withLock
        if (Vidrio.difuso == null && deDisco(ctx, s)) { hecho = s; return@withLock }
        if (s.startsWith("vivo")) {             // el animado no se puede leer: vidrio con sus mismos colores
            val (a, b, f) = Vivos.colores(Ajustes.vivoTono); val chico = Bitmap.createBitmap(90, 200, Bitmap.Config.ARGB_8888); val k = Canvas(chico); val p = android.graphics.Paint()
            p.shader = android.graphics.LinearGradient(0f, 0f, 90f, 200f, intArrayOf(f.toArgb(), a.toArgb(), b.toArgb(), f.toArgb()), floatArrayOf(0f, 0.4f, 0.65f, 1f), android.graphics.Shader.TileMode.CLAMP); k.drawRect(0f, 0f, 90f, 200f, p)
            tono = Ajustes.vivoTono; Vidrio.difuso = chico.asImageBitmap(); hecho = s; return@withLock
        }
        val bmp: Bitmap? = try {
            val f = guardado(ctx)
            if (f.exists()) BitmapFactory.decodeFile(f.path)
            else (WallpaperManager.getInstance(ctx).drawable as? BitmapDrawable)?.bitmap
        } catch (_: Throwable) { null }       // sin permiso para leer el fondo: vidrio solo con color
        if (bmp == null) { Vidrio.difuso = null; hecho = ""; return@withLock }
        // recorte centrado a la forma de la pantalla, en chiquito (1/12) y difuminado
        val ancho = (anchoPantalla / 12).coerceAtLeast(40); val alto = (altoPantalla / 12).coerceAtLeast(80)
        val escala = maxOf(ancho.toFloat() / bmp.width, alto.toFloat() / bmp.height)
        val w = (ancho / escala).toInt(); val h = (alto / escala).toInt()
        val x = ((bmp.width - w) / 2).coerceAtLeast(0); val y = ((bmp.height - h) / 2).coerceAtLeast(0)
        val chico = Bitmap.createBitmap(ancho, alto, Bitmap.Config.ARGB_8888)
        Canvas(chico).drawBitmap(bmp, Rect(x, y, x + w, y + h), Rect(0, 0, ancho, alto), android.graphics.Paint(android.graphics.Paint.FILTER_BITMAP_FLAG))
        val radio = (Ajustes.desenfoque / 12f).toInt().coerceIn(1, 8)
        repeat(3) { difuminar(chico, radio) }
        tono = tonoDominante(chico)
        Vidrio.difuso = chico.asImageBitmap()
        hecho = s
        try {
            File(ctx.filesDir, "vidrio.txt").delete()
            File(ctx.filesDir, "vidrio.png").outputStream().use { chico.compress(Bitmap.CompressFormat.PNG, 100, it) }
            File(ctx.filesDir, "vidrio.txt").writeText("$s\n$tono")
        } catch (_: Exception) {}
    } }

    private fun difuminar(b: Bitmap, r: Int) {
        val w = b.width; val h = b.height
        val px = IntArray(w * h); b.getPixels(px, 0, w, 0, 0, w, h)
        val tmp = IntArray(w * h)
        fun pasada(src: IntArray, dst: IntArray, horiz: Boolean) {
            val n = if (horiz) w else h; val m = if (horiz) h else w
            for (j in 0 until m) for (i in 0 until n) {
                var a = 0; var rr = 0; var g = 0; var bb = 0; var c = 0
                for (k in -r..r) {
                    val ii = (i + k).coerceIn(0, n - 1)
                    val p = if (horiz) src[j * w + ii] else src[ii * w + j]
                    a += p ushr 24; rr += (p shr 16) and 255; g += (p shr 8) and 255; bb += p and 255; c++
                }
                val idx = if (horiz) j * w + i else i * w + j
                dst[idx] = ((a / c) shl 24) or ((rr / c) shl 16) or ((g / c) shl 8) or (bb / c)
            }
        }
        pasada(px, tmp, true); pasada(tmp, px, false)
        b.setPixels(px, 0, w, 0, 0, w, h)
    }

    private fun tonoDominante(b: Bitmap): Float {
        val cubetas = FloatArray(36)
        for (y in 0 until b.height step 3) for (x in 0 until b.width step 3) {
            val c = Color(b.getPixel(x, y)).aHsl()
            if (c[1] > 0.2f && c[2] in 0.15f..0.85f) cubetas[(c[0] / 10).toInt().coerceIn(0, 35)] += c[1]
        }
        val i = cubetas.indices.maxByOrNull { cubetas[it] } ?: 33
        return if (cubetas[i] == 0f) 330f else i * 10f + 5f
    }

    // ---------- Wallhaven ----------
    data class Resultado(val id: String, val miniatura: String, val completo: String, val resolucion: String)

    suspend fun buscar(q: String, orden: String = "toplist"): List<Resultado> = withContext(Dispatchers.IO) {
        val url = "https://wallhaven.cc/api/v1/search?q=${URLEncoder.encode(q, "UTF-8")}&categories=110&purity=100" +
            "&ratios=portrait&sorting=${if (q.isBlank()) orden else "relevance"}&topRange=1M&atleast=1080x1920"
        val txt = descargar(url).decodeToString()
        val datos = JSONObject(txt).getJSONArray("data")
        (0 until datos.length()).map { i ->
            val o = datos.getJSONObject(i)
            Resultado(o.getString("id"), o.getJSONObject("thumbs").getString("small"), o.getString("path"), o.optString("resolution"))
        }
    }

    fun descargar(url: String): ByteArray {
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 15000; c.readTimeout = 30000
        c.setRequestProperty("User-Agent", "CapaDeLalo/1.0")
        return c.inputStream.use { it.readBytes() }
    }

    suspend fun miniatura(url: String): Bitmap? = withContext(Dispatchers.IO) {
        try { descargar(url).let { BitmapFactory.decodeByteArray(it, 0, it.size) } } catch (_: Exception) { null }
    }

    /** donde: inicio, bloqueo o ambos */
    suspend fun poner(ctx: Context, r: Resultado, donde: String) = withContext(Dispatchers.IO) {
        val bytes = descargar(r.completo)
        val bmp = BitmapFactory.decodeByteArray(bytes, 0, bytes.size) ?: error("imagen dañada")
        val wm = WallpaperManager.getInstance(ctx)
        val flags = when (donde) {
            "inicio" -> WallpaperManager.FLAG_SYSTEM
            "bloqueo" -> WallpaperManager.FLAG_LOCK
            else -> WallpaperManager.FLAG_SYSTEM or WallpaperManager.FLAG_LOCK
        }
        val id = wm.setBitmap(bmp, null, true, flags)
        ctx.getSharedPreferences("fondo", Context.MODE_PRIVATE).edit().putInt("id", id).putLong("puesto", System.currentTimeMillis()).apply()
        if (donde != "bloqueo") guardado(ctx).writeBytes(bytes)
        cargar(ctx)
        withContext(Dispatchers.Main) { version++ }
    }

    /** Si el fondo se cambió fuera de la capa, se olvida la copia guardada. */
    fun olvidarCopia(ctx: Context) { guardado(ctx).delete() }
}
