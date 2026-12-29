package mx.lalo.capa

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Row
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
import android.os.StatFs

/** Kali en el celular: NetHunter Rootless dentro de Termux, sin root. Android no deja que una app instale programas en otra:
 *  aquí van los pasos oficiales con sus comandos listos para pegar. */
object Kali {
    const val TERMUX = "com.termux"
    const val PAGINA_TERMUX = "https://f-droid.org/packages/com.termux/"
    const val BASE = "termux-setup-storage; pkg update -y && pkg install -y wget && wget -O install-nethunter-termux " +
        "https://gitlab.com/kalilinux/nethunter/build-scripts/kali-nethunter-rootless/raw/main/install-nethunter-termux && bash install-nethunter-termux"
    val PAQUETES = listOf("kali-linux-everything" to "Todas", "kali-linux-default" to "Las de fábrica")

    fun herramientas(paquete: String) = "nethunter -r bash -c 'apt update && apt full-upgrade -y && apt install -y $paquete'"
    fun hayTermux(ctx: Context) = ctx.packageManager.getLaunchIntentForPackage(TERMUX) != null
    fun libreGB() = StatFs("/data").availableBytes / 1_000_000_000

    fun copiar(ctx: Context, texto: String) {
        ctx.getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("Kali", texto))
        ctx.packageManager.getLaunchIntentForPackage(TERMUX)?.let { ctx.startActivity(it) } ?: Escritorio.avisar("Copiado. Primero instala Termux")
    }

    /** Una sola vez, después de actualizar la Capa (lo llama AlArrancar con MY_PACKAGE_REPLACED). */
    fun ofrecer(ctx: Context) {
        val p = ctx.getSharedPreferences("ajustes", Context.MODE_PRIVATE)
        if (p.getBoolean("kali.ofrecido", false)) return
        p.edit().putBoolean("kali.ofrecido", true).apply()
        Novedades.avisar(ctx, "Kali: herramientas de seguridad", "Ya se pueden instalar, en tres pasos: Ajustes de la capa → Kali.",
            android.content.Intent(ctx, Principal::class.java).putExtra("abrir", "ajustes"), 75)
    }
}

@Composable
fun AjustesKali() {
    val ctx = LocalContext.current
    val gris = MaterialTheme.colorScheme.onSurfaceVariant
    var paquete by remember { mutableStateOf(Kali.PAQUETES[0].first) }
    val termux = Kali.hayTermux(ctx)
    @Composable fun paso(t: String) = Text(t, fontSize = 13.sp, fontWeight = FontWeight.Medium)
    Text("Las herramientas de Kali sin root, dentro de la app Termux. Android no permite que se instalen solas: son tres pasos.", fontSize = 13.sp)
    paso(if (termux) "1. Termux ya está instalado" else "1. Instala Termux: botón «Download APK» de su página (la versión de Play Store no sirve)")
    if (!termux) Boton("Abrir la página de Termux") { abrirEnlace(ctx, Kali.PAGINA_TERMUX) }
    paso("2. Kali base: pega el comando en Termux y elige «full» si pregunta la imagen")
    Boton(if (termux) "Copiar y abrir Termux" else "Copiar comando", activo = termux) { Kali.copiar(ctx, Kali.BASE) }
    paso("3. Herramientas: al terminar el paso 2, pega este otro")
    Opciones(Kali.PAQUETES, paquete) { paquete = it }
    Boton("Copiar comando de herramientas") { Kali.copiar(ctx, Kali.herramientas(paquete)) }
    Text((if (paquete == Kali.PAQUETES[0].first) "Todas ocupan más de 40 GB y tardan horas; conéctalo a la corriente. " else "") + "Libres: ${Kali.libreGB()} GB.", fontSize = 12.sp, color = gris)
    Text("Después se abre escribiendo nethunter en Termux. Sin root no funcionan el modo monitor del wifi, la inyección ni los ataques USB. " +
        "Si se cierra con «signal 9», Android detuvo a Termux: quítale el ahorro de batería. Úsalas solo en equipos y redes tuyos o con permiso.", fontSize = 12.sp, color = gris)
}
