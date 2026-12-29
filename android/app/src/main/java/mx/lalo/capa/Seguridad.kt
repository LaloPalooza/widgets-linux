package mx.lalo.capa

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.json.JSONObject

/** Herramientas de seguridad de Kali en el celular: las que Termux trae como paquete propio y sirven sin root (seguridad/catalogo.json, el mismo de Linux).
 *  Android no deja que una app instale programas en otra: se copia el comando y se pega en Termux. */
object Seguridad {
    const val TERMUX = "com.termux"
    const val PAGINA_TERMUX = "https://f-droid.org/packages/com.termux/"
    class Grupo(val nombre: String, val pkg: List<String>, val pip: List<String>)

    fun grupos(json: String): List<Grupo> {
        val cs = JSONObject(json).getJSONArray("categorias")
        return (0 until cs.length()).map { i -> val c = cs.getJSONObject(i); val h = c.getJSONArray("h"); val l = (0 until h.length()).map { h.getJSONObject(it) }
            Grupo(c.getString("nombre"), l.mapNotNull { it.optString("termux").ifEmpty { null } }, l.mapNotNull { it.optString("pip").ifEmpty { null } }) }.filter { it.pkg.isNotEmpty() || it.pip.isNotEmpty() }
    }
    fun comando(g: List<Grupo>): String {
        val pip = g.flatMap { it.pip }; val pkg = g.flatMap { it.pkg } + if (pip.isEmpty()) emptyList() else listOf("python-pip")
        return "pkg upgrade -y && pkg install -y ${pkg.distinct().joinToString(" ")}" + if (pip.isEmpty()) "" else " && pip install ${pip.joinToString(" ")}"
    }
    fun hayTermux(ctx: Context) = ctx.packageManager.getLaunchIntentForPackage(TERMUX) != null
    fun copiar(ctx: Context, texto: String) {
        ctx.getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("Seguridad", texto))
        ctx.packageManager.getLaunchIntentForPackage(TERMUX)?.let { ctx.startActivity(it) } ?: Escritorio.avisar("Copiado. Primero instala Termux")
    }

    /** Una sola vez, después de actualizar la Capa (lo llama AlArrancar con MY_PACKAGE_REPLACED). */
    fun ofrecer(ctx: Context) {
        val p = ctx.getSharedPreferences("ajustes", Context.MODE_PRIVATE)
        if (p.getBoolean("seguridad.ofrecido", false)) return
        p.edit().putBoolean("seguridad.ofrecido", true).apply()
        Novedades.avisar(ctx, "Herramientas de seguridad", "Ya puedes instalar las de Kali que funcionan en el celular: Ajustes de la capa → Seguridad.",
            android.content.Intent(ctx, Principal::class.java).putExtra("abrir", "ajustes"), 75)
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun AjustesSeguridad() {
    val ctx = LocalContext.current
    val gris = MaterialTheme.colorScheme.onSurfaceVariant
    val grupos = remember { try { Seguridad.grupos(ctx.assets.open("catalogo.json").use { it.readBytes().decodeToString() }) } catch (_: Exception) { emptyList() } }
    var elegidos by remember { mutableStateOf(grupos.map { it.nombre }.toSet()) }
    val termux = Seguridad.hayTermux(ctx); val van = grupos.filter { it.nombre in elegidos }
    @Composable fun paso(t: String) = Text(t, fontSize = 13.sp, fontWeight = FontWeight.Medium)
    Text("Las herramientas de Kali que funcionan en Android sin root. Se instalan dentro de la app Termux.", fontSize = 13.sp)
    paso(if (termux) "1. Termux ya está instalado" else "1. Instala Termux: botón «Download APK» de su página (la versión de Play Store no sirve)")
    if (!termux) Boton("Abrir la página de Termux") { abrirEnlace(ctx, Seguridad.PAGINA_TERMUX) }
    paso("2. Elige las categorías")
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        grupos.forEach { g -> Boton("${g.nombre} (${g.pkg.size + g.pip.size})", activo = g.nombre in elegidos) { elegidos = if (g.nombre in elegidos) elegidos - g.nombre else elegidos + g.nombre } }
    }
    if (van.isNotEmpty()) {
        Text(van.flatMap { it.pkg + it.pip }.joinToString(" · "), fontSize = 12.sp, color = gris)
        paso("3. Copia el comando y pégalo en Termux")
        Boton(if (termux) "Copiar y abrir Termux" else "Copiar comando", activo = termux) { Seguridad.copiar(ctx, Seguridad.comando(van)) }
    }
    Text("Termux no trae Metasploit, Hydra, John, Hashcat ni Aircrack-ng, y sin root no se puede capturar la red ni atacar wifi: ésas quedan en Linux. " +
        "Úsalas solo en equipos y redes tuyos o con permiso.", fontSize = 12.sp, color = gris)
}
