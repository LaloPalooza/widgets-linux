package mx.lalo.capa

import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.LauncherActivityInfo
import android.content.pm.LauncherApps
import android.content.res.Configuration
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Process
import android.provider.Settings
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.core.graphics.drawable.toBitmap
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.io.ByteArrayOutputStream
import java.io.DataInputStream
import java.io.DataOutputStream
import java.io.File
import java.text.Normalizer

/** Apps instaladas para el menú estilo Windows 11 (módulo «menu» de Linux). */
object Apps {
    data class App(val nombre: String, val paquete: String, val clase: String, val icono: ImageBitmap,
                   val categoria: Int = -1) {
        val clave get() = "$paquete/$clase"
    }
    var lista by mutableStateOf<List<App>>(emptyList())

    private val turno = Mutex()
    /** De qué versión de la app (carpeta de instalación, idioma, tema y tamaño) salió cada icono: si no cambia, no se vuelve a dibujar. */
    private var sellos: Map<String, String> = emptyMap()
    private var completoEn = 0L

    /**
     * Lista de apps. Al arrancar se muestra al instante la guardada (apps.bin) y luego se revisa contra Android; solo se dibujan los iconos
     * nuevos o cambiados. Una vez al día se dibujan todos, porque un tema del celular puede cambiarlos sin avisar.
     */
    suspend fun cargar(ctx: Context) = withContext(Dispatchers.Default) { turno.withLock {
        if (lista.isEmpty()) leerGuardadas(ctx)
        val la = ctx.getSystemService(LauncherApps::class.java)
        val tam = (58 * ctx.resources.displayMetrics.density).toInt()
        val c = ctx.resources.configuration
        val fijo = "${c.locales.toLanguageTags()} ${c.uiMode and Configuration.UI_MODE_NIGHT_MASK} $tam"
        val todas = completoEn != 0L && System.currentTimeMillis() - completoEn > 24 * 3600_000L
        val nuevos = HashMap<String, String>()
        val actuales = la.getActivityList(null, Process.myUserHandle()).filter { it.componentName.packageName != ctx.packageName }
        fun dibujar(it: LauncherActivityInfo) = App(it.label.toString(), it.componentName.packageName, it.componentName.className,
            it.getBadgedIcon(0).toBitmap(tam, tam).asImageBitmap(), it.applicationInfo.category)
        if (lista.isEmpty()) {          // sin nada guardado: primero lo que se ve en el inicio
            val e = Escritorio.estado
            val suyas = (e.dock + e.paginas.flatten()).flatMap { (if (it.esApp) listOf(it.clave) else it.apps.take(9)) }.toSet()
            if (suyas.isNotEmpty()) {
                porClave = actuales.filter { "${it.componentName.packageName}/${it.componentName.className}" in suyas }.map(::dibujar).associateBy { it.clave }
                medir("iconos del inicio (sin guardar)")
            }
        }
        val hechas = coroutineScope { actuales.chunked((actuales.size / 4).coerceAtLeast(1)).map { parte -> async { parte.map {
            val clave = "${it.componentName.packageName}/${it.componentName.className}"
            val sello = "${it.applicationInfo.sourceDir} $fijo"
            val ya = if (!todas && sellos[clave] == sello) porClave[clave] else null
            sello to (ya ?: dibujar(it))
        } } }.awaitAll().flatten() }
        hechas.forEach { (sello, a) -> nuevos[a.clave] = sello }
        val cambio = todas || completoEn == 0L || nuevos != sellos
        if (cambio) {
            poner(hechas.map { it.second }.sortedBy { plano(it.nombre) })
            sellos = nuevos
            completoEn = if (completoEn == 0L || todas) System.currentTimeMillis() else completoEn
            medir("iconos completos")
            guardar(ctx)
        }
    } }

    /** Al registro: cuánto tardó desde que Android abrió el proceso. */
    private fun medir(que: String) = android.util.Log.i("Capa", "$que: ${android.os.SystemClock.elapsedRealtime() - Process.getStartElapsedRealtime()} ms")

    private fun poner(l: List<App>) { porClave = l.associateBy { it.clave }; lista = l }

    private fun guardar(ctx: Context) = try {
        val f = File(ctx.filesDir, "apps.bin"); val t = File(ctx.filesDir, "apps.tmp")
        DataOutputStream(t.outputStream().buffered(1 shl 16)).use { o ->
            o.writeInt(1); o.writeLong(completoEn); o.writeInt(lista.size)
            lista.forEach { a ->
                val png = ByteArrayOutputStream().also { a.icono.asAndroidBitmap().compress(Bitmap.CompressFormat.PNG, 100, it) }.toByteArray()
                o.writeUTF(a.nombre); o.writeUTF(a.paquete); o.writeUTF(a.clase); o.writeInt(a.categoria); o.writeUTF(sellos[a.clave] ?: ""); o.writeInt(png.size); o.write(png)
            }
        }
        t.renameTo(f)
    } catch (_: Exception) { false }

    private suspend fun leerGuardadas(ctx: Context) {
        val f = File(ctx.filesDir, "apps.bin")
        if (!f.exists()) return
        try {
            class Cruda(val nombre: String, val paquete: String, val clase: String, val categoria: Int, val sello: String, val png: ByteArray)
            var cuando = 0L
            val crudas = DataInputStream(f.inputStream().buffered(1 shl 16)).use { o ->
                if (o.readInt() != 1) return
                cuando = o.readLong()
                List(o.readInt()) { Cruda(o.readUTF(), o.readUTF(), o.readUTF(), o.readInt(), o.readUTF(), ByteArray(o.readInt()).also { b -> o.readFully(b) }) }
            }
            if (crudas.isEmpty()) return
            val l = coroutineScope { crudas.chunked((crudas.size / 4).coerceAtLeast(1)).map { p -> async { p.map {
                App(it.nombre, it.paquete, it.clase, BitmapFactory.decodeByteArray(it.png, 0, it.png.size).asImageBitmap(), it.categoria) } } }.awaitAll().flatten() }
            sellos = crudas.associate { "${it.paquete}/${it.clase}" to it.sello }; completoEn = cuando
            poner(l)
            medir("iconos guardados")
        } catch (e: CancellationException) { throw e } catch (_: Exception) { f.delete() }
    }
    private var porClave by mutableStateOf<Map<String, App>>(emptyMap())
    fun de(clave: String) = porClave[clave]

    /** Icono en grande para cuando se estira en el inicio. */
    fun iconoGrande(ctx: Context, a: App, px: Int): ImageBitmap = try {
        ctx.packageManager.getActivityIcon(ComponentName(a.paquete, a.clase)).toBitmap(px, px).asImageBitmap() } catch (_: Exception) { a.icono }

    fun plano(s: String) = Normalizer.normalize(s.lowercase(), Normalizer.Form.NFD).replace(Regex("\\p{Mn}+"), "")

    fun abrir(ctx: Context, a: App) {
        try { ctx.getSystemService(LauncherApps::class.java).startMainActivity(ComponentName(a.paquete, a.clase), Process.myUserHandle(), null, null); Recientes.anotar(a.clave) }
        catch (_: Exception) { Escritorio.avisar("No pude abrir ${a.nombre}") }
    }
    fun info(ctx: Context, a: App) = ctx.startActivity(Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:${a.paquete}"))
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    fun desinstalar(ctx: Context, a: App) = ctx.startActivity(Intent(Intent.ACTION_DELETE, Uri.parse("package:${a.paquete}"))
        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))

    val ancladas: List<String> get() = Ajustes.ancladas.split("|").filter { it.isNotEmpty() }
    fun anclada(a: App) = a.clave in ancladas
    fun alternarAncla(a: App) {
        Ajustes.ancladas = (if (anclada(a)) ancladas - a.clave else ancladas + a.clave).joinToString("|")
    }
    /** Si no hay ancladas, las primeras apps conocidas (teléfono, mensajes, cámara, navegador…). */
    fun ancladasOPorDefecto(): List<App> {
        val a = ancladas.mapNotNull { c -> lista.find { it.clave == c } }
        if (a.isNotEmpty()) return a
        val claves = listOf("dialer", "phone", "messag", "mms", "camera", "chrome", "browser", "spotify", "whatsapp", "photos", "gallery", "settings")
        return claves.mapNotNull { k -> lista.find { it.paquete.contains(k) } }.distinct().take(12).ifEmpty { lista.take(12) }
    }
}
