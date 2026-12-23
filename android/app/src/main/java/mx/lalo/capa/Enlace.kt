package mx.lalo.capa

import android.content.Context
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.os.Handler
import android.os.HandlerThread
import android.os.Looper
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONObject
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.NetworkInterface
import java.net.Socket
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

/**
 * La misma mascota en el celular y la laptop: en la misma wifi busca a la laptop con el código (mascota.py vida servir), le manda su
 * estado y recibe el de allá ya junto. Solo viaja la vida de la mascota, firmada con el código; sin código no se conecta a nada.
 */
object Enlace {
    const val PUERTO = 1763
    var estado by mutableStateOf(""); private set
    private lateinit var app: Context
    private val hilo by lazy { Handler(HandlerThread("enlace").apply { start() }.looper) }
    private var ip: String? = null
    private val tarea = Runnable { val r = try { juntar() } catch (_: Exception) { ip = null; "No encontré a la laptop en esta wifi" }
        Handler(Looper.getMainLooper()).post { estado = r } }

    fun iniciar(ctx: Context) { app = ctx.applicationContext }
    /** Un momento después de cada cambio (junta varios) o al volver al inicio. */
    fun pronto(ms: Long = 2500) { if (::app.isInitialized && Ajustes.codigoEnlace.length == 10) { hilo.removeCallbacks(tarea); hilo.postDelayed(tarea, ms) } }

    fun firma(codigo: String, vararg partes: String): String = Mac.getInstance("HmacSHA256").run {
        init(SecretKeySpec(codigo.toByteArray(), "HmacSHA256")); doFinal(partes.joinToString("|").toByteArray()).joinToString("") { "%02x".format(it) } }

    private fun azar() = java.util.UUID.randomUUID().toString().take(12)

    private fun buscar(cod: String): String {
        val n = azar(); val m = JSONObject().put("n", n).put("h", firma(cod, "q", n)).toString().toByteArray()
        DatagramSocket().use { u ->
            u.broadcast = true; u.soTimeout = 1200
            val redes = NetworkInterface.getNetworkInterfaces().toList().filter { it.isUp && !it.isLoopback }.flatMap { it.interfaceAddresses }.mapNotNull { it.broadcast }
            for (d in redes + InetAddress.getByName("255.255.255.255") + listOfNotNull(Ajustes.ipEnlace.takeIf { it.isNotBlank() }?.let { InetAddress.getByName(it.trim()) }))
                try { u.send(DatagramPacket(m, m.size, d, PUERTO)) } catch (_: Exception) {}
            val p = DatagramPacket(ByteArray(512), 512)
            while (true) { u.receive(p); val h = try { JSONObject(String(p.data, 0, p.length)).optString("h") } catch (_: Exception) { "" }; if (h == firma(cod, "a", n)) return p.address.hostAddress!! }
        }
    }

    private fun juntar(): String {
        val cod = Ajustes.codigoEnlace
        val cm = app.getSystemService(ConnectivityManager::class.java)
        if (cm.getNetworkCapabilities(cm.activeNetwork)?.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) == true) return "Se junta cuando estés en la wifi de la laptop"
        val a = ip ?: buscar(cod); val n = azar(); val d = Cuidados.compartible()
        Socket().use { s ->
            s.connect(InetSocketAddress(a, PUERTO), 2000); s.soTimeout = 4000
            s.getOutputStream().apply { write((JSONObject().put("n", n).put("d", d).put("h", firma(cod, "p", n, d)).toString() + "\n").toByteArray()); flush() }
            val r = JSONObject(s.getInputStream().bufferedReader().readLine()); val otro = r.getString("d")
            if (r.getString("h") != firma(cod, "r", n, otro)) throw SecurityException()
            Cuidados.juntar(JSONObject(otro))
        }
        ip = a
        return "Juntas a las " + java.time.LocalTime.now().format(java.time.format.DateTimeFormatter.ofPattern("H:mm"))
    }
}
