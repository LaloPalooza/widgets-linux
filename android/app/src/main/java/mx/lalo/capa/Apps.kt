package mx.lalo.capa

import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.LauncherApps
import android.net.Uri
import android.os.Process
import android.provider.Settings
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.core.graphics.drawable.toBitmap
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.text.Normalizer

/** Apps instaladas para el menú estilo Windows 11 (módulo «menu» de Linux). */
object Apps {
    data class App(val nombre: String, val paquete: String, val clase: String, val icono: ImageBitmap,
                   val categoria: Int = -1) {
        val clave get() = "$paquete/$clase"
    }
    var lista by mutableStateOf<List<App>>(emptyList())

    suspend fun cargar(ctx: Context) = withContext(Dispatchers.Default) {
        val la = ctx.getSystemService(LauncherApps::class.java)
        val tam = (58 * ctx.resources.displayMetrics.density).toInt()
        lista = la.getActivityList(null, Process.myUserHandle())
            .filter { it.componentName.packageName != ctx.packageName }
            .map { App(it.label.toString(), it.componentName.packageName, it.componentName.className,
                it.getBadgedIcon(0).toBitmap(tam, tam).asImageBitmap(), it.applicationInfo.category) }
            .sortedBy { plano(it.nombre) }
        porClave = lista.associateBy { it.clave }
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
