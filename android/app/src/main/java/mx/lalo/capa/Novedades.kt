package mx.lalo.capa

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.job.JobInfo
import android.app.job.JobParameters
import android.app.job.JobScheduler
import android.app.job.JobService
import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.os.Build
import android.os.PersistableBundle
import android.os.PowerManager
import android.util.Base64
import androidx.core.app.NotificationCompat
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.math.BigInteger
import java.net.HttpURLConnection
import java.net.URL
import java.security.KeyFactory
import java.security.MessageDigest
import java.security.Signature
import java.security.spec.RSAPublicKeySpec

/**
 * Actualizaciones de la Capa (en Linux y Windows es novedades.py: misma lista, misma firma, mismas reglas).
 * Corre en un proceso aparte (:novedades) que no carga nada de la interfaz: si una versión saliera mal y el inicio se cerrara,
 * este sigue vivo y puede instalar la que lo arregla.
 */
object Novedades {
    const val REPO = "https://raw.githubusercontent.com/LaloPalooza/widgets-linux/"
    private const val CANAL = "novedades"
    private const val PERIODICO = 71
    private const val AHORA = 72
    private const val REINTENTO = 73

    /** Parte pública de la llave de Lalo; la privada no está en el repositorio. */
    val LLAVE = BigInteger(
        "9619E96EB69AB79649DE97D05BC84184541AD4224CF0CA22DCBA9C7400B0E4EF55C3C3CF6773E8C136F9BE1313CE9E402F8C8FE98479AC1AEC291F349198501E" +
        "BA67DDE0376378553702AF22D9F2EC656BA1DB271D2DC24E3DE68B7CCE606AC27E96E00DE45CAFB2113E1497A16070A4475796C8393B26E0CCEE42B2F0889FE1" +
        "5CF7339205D7ADED7B800B1EA106B5A58D1AAA1653A854F191991A76E0EE0FB92A6C6C66B147A440299FBF2F329F4BC37B9DA356D67101793E14E0945DAC34C2" +
        "F00DA3AA2E9A5C8062F139957D5815098FE3E99E3E486A5D3E6BB8498B36466A41E6A32D1AF81E099F8FF462481CCD0EBEF2B2F212213EBDB1784D7A9530B260" +
        "1DE8A936AB39B7ED485770EBF2A7EDE0529F71BA6158D4B2136F23BA417E4E74144C08243D6D3EA358E26105E20DC06F38B2AB2F90EE77116D17C1EC2DD651B2" +
        "C535C64954A2B15A7AF89A0034C30C74223B603163805C966E79AA4D3362DFC8D2FCB6A37064AD2688B41693B1962DC29FA7924D9F21772D0A7959B1BC66FCD1" +
        "4485A9E1961B9DA206F3230015601D87F782126C8576523D8C2D7294CE68BF06E759D1CD5D12BFDF4AEEBE8D9C5E7C5811584412A55EA5A332FAD0DF06AB8192" +
        "7706918F5940F3763CC311B180012610AEB436F2403AA4FD02B05CCB631AE39C6CBD69E252162F5A995A16012B7813BDB3E6599DEA77D1F4442E79AFF4718C4D", 16)

    class Falla(texto: String) : Exception(texto)
    data class Publicada(val numero: Int, val version: String, val url: String, val sha: String, val tam: Int, val fecha: String, val notas: List<String>)

    fun firmaBuena(datos: ByteArray, firma: ByteArray, llave: BigInteger = LLAVE): Boolean = try {
        Signature.getInstance("SHA256withRSA").run {
            initVerify(KeyFactory.getInstance("RSA").generatePublic(RSAPublicKeySpec(llave, BigInteger.valueOf(65537))))
            update(datos); verify(firma)
        }
    } catch (e: Exception) { false }

    fun leer(sobre: String, decodificar: (String) -> ByteArray, llave: BigInteger = LLAVE): Publicada {
        val o = JSONObject(sobre)
        val datos = o.getString("datos")
        if (!firmaBuena(datos.toByteArray(), decodificar(o.getString("firma")), llave)) throw Falla("La firma de la actualización no es la de Lalo: no se instala")
        val d = JSONObject(datos); val a = d.getJSONObject("android"); val n = d.optJSONArray("notas") ?: JSONArray()
        return Publicada(a.getInt("numero"), a.getString("version"), a.getString("url"), a.getString("sha256"), a.getInt("tam"),
            d.optString("fecha"), (0 until minOf(n.length(), 12)).map { n.getString(it).take(300) })
    }

    // ---------- estado: archivos, porque lo escriben dos procesos ----------
    private fun archivo(ctx: Context) = File(ctx.filesDir, "novedades-estado.json")
    private fun archivoModo(ctx: Context) = File(ctx.filesDir, "novedades-modo")
    fun estado(ctx: Context): JSONObject = try { JSONObject(archivo(ctx).readText()) } catch (e: Exception) { JSONObject() }
    private fun guarda(f: File, t: String) { val x = File(f.path + ".tmp" + android.os.Process.myPid()); x.writeText(t); x.renameTo(f) }
    fun pon(ctx: Context, vararg v: Pair<String, Any>) = synchronized(this) { guarda(archivo(ctx), estado(ctx).apply { v.forEach { put(it.first, it.second) } }.toString()) }
    fun modo(ctx: Context) = try { archivoModo(ctx).readText().trim() } catch (e: Exception) { "apagado" }        // de fábrica: a mano
    fun ponerModo(ctx: Context, m: String) { guarda(archivoModo(ctx), m); programar(ctx) }
    fun instalada(ctx: Context) = ctx.packageManager.getPackageInfo(ctx.packageName, 0).let {
        @Suppress("DEPRECATION") (if (Build.VERSION.SDK_INT >= 28) it.longVersionCode.toInt() else it.versionCode) to (it.versionName ?: "") }
    fun hay(ctx: Context, e: JSONObject = estado(ctx)) = e.optInt("numero") > instalada(ctx).first

    // ---------- cuándo ----------
    private fun trabajo(ctx: Context, id: Int) = JobInfo.Builder(id, ComponentName(ctx, NovedadesServicio::class.java))
    fun programar(ctx: Context) {
        val js = ctx.getSystemService(JobScheduler::class.java)
        if (modo(ctx) == "apagado") { js.cancel(PERIODICO); js.cancel(REINTENTO); return }
        if (js.getPendingJob(PERIODICO) == null) js.schedule(trabajo(ctx, PERIODICO).setPeriodic(6 * 3600_000L)
            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_UNMETERED).setPersisted(true).build())
    }
    /** «buscar» o «aplicar», pedido por Lalo desde Ajustes. */
    fun pedir(ctx: Context, que: String) {
        pon(ctx, "situacion" to if (que == "aplicar") "Descargando…" else "Buscando…")
        ctx.getSystemService(JobScheduler::class.java).schedule(trabajo(ctx, AHORA).setOverrideDeadline(0)
            .setExtras(PersistableBundle().apply { putString("que", que) }).build())
    }
    private fun masTarde(ctx: Context) = ctx.getSystemService(JobScheduler::class.java).schedule(trabajo(ctx, REINTENTO)
        .setMinimumLatency(20 * 60_000L).setRequiredNetworkType(JobInfo.NETWORK_TYPE_UNMETERED).build())

    // ---------- qué ----------
    private fun baja(url: String, tope: Int): ByteArray {
        if (!url.startsWith(REPO) && BuildConfig.NOVEDADES.startsWith(REPO)) throw Falla("La dirección de descarga no es la del repositorio de Lalo")
        val c = URL(url).openConnection() as HttpURLConnection
        c.connectTimeout = 20_000; c.readTimeout = 30_000; c.useCaches = false
        try {
            if (c.responseCode != 200) throw Falla("El repositorio respondió ${c.responseCode}")
            val o = java.io.ByteArrayOutputStream(); val b = ByteArray(65536)
            c.inputStream.use { while (true) { val n = it.read(b); if (n < 0) break; o.write(b, 0, n); if (o.size() > tope) throw Falla("La descarga es más grande de lo esperado") } }
            return o.toByteArray()
        } catch (e: java.io.IOException) { throw Falla("Sin conexión con el repositorio") } finally { c.disconnect() }
    }

    /** Corre en un hilo del proceso :novedades. que: ciclo, buscar o aplicar. */
    fun trabajar(ctx: Context, que: String) {
        try {
            val p = leer(String(baja(BuildConfig.NOVEDADES, 200_000)), { Base64.decode(it, Base64.DEFAULT) })
            val (n, v) = instalada(ctx)
            val e = estado(ctx)
            val nueva = p.numero > n
            pon(ctx, "revisado" to System.currentTimeMillis(), "numero" to p.numero, "version" to p.version, "fecha" to p.fecha, "notas" to JSONArray(p.notas),
                "situacion" to if (nueva && que == "ciclo" && e.optInt("numero") == p.numero) e.optString("situacion") else "")
            if (!nueva || que == "buscar") return
            if (que == "ciclo") {
                if (e.optInt("omitir") == p.numero) return
                if (modo(ctx) != "auto" || !ctx.packageManager.canRequestPackageInstalls()) {
                    if (e.optInt("avisada") != p.numero) { pon(ctx, "avisada" to p.numero); avisar(ctx, "Hay una actualización de la Capa", "Instálala en Ajustes → Actualizaciones.", null) }
                    return
                }
                if (ctx.getSystemService(PowerManager::class.java).isInteractive) {      // con la pantalla en uso no: el inicio se cerraría un momento
                    pon(ctx, "situacion" to "Se instalará cuando la pantalla esté apagada."); masTarde(ctx); return
                }
            }
            instalar(ctx, p, que == "aplicar", v)
        } catch (f: Falla) { pon(ctx, "situacion" to f.message!!)
        } catch (x: Exception) { pon(ctx, "situacion" to "No se pudo actualizar: ${x.message}") }
    }

    private fun instalar(ctx: Context, p: Publicada, aMano: Boolean, antes: String) {
        val apk = baja(p.url, p.tam)
        if (MessageDigest.getInstance("SHA-256").digest(apk).joinToString("") { "%02x".format(it) } != p.sha) throw Falla("El APK bajado no coincide con el publicado: no se instala")
        val f = File(ctx.cacheDir, "capa-nueva.apk").apply { writeBytes(apk) }
        val info = ctx.packageManager.getPackageArchiveInfo(f.path, 0)
        f.delete()
        if (info?.packageName != ctx.packageName) throw Falla("El APK no es el de la Capa: no se instala")
        pon(ctx, "situacion" to "Instalando…", "antes" to antes, "sesion" to -1)
        val inst = ctx.packageManager.packageInstaller
        inst.mySessions.forEach { try { inst.abandonSession(it.sessionId) } catch (e: Exception) {} }      // intentos viejos que nadie confirmó
        val id = inst.createSession(PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL).apply {
            setAppPackageName(ctx.packageName); setSize(apk.size.toLong())
            if (Build.VERSION.SDK_INT >= 31) setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED)
        })
        pon(ctx, "sesion" to id)
        inst.openSession(id).use { s ->
            s.openWrite("capa", 0, apk.size.toLong()).use { it.write(apk); s.fsync(it) }
            val pi = PendingIntent.getBroadcast(ctx, id, Intent(ctx, NovedadInstalada::class.java).putExtra("aMano", aMano).putExtra("numero", p.numero),
                PendingIntent.FLAG_UPDATE_CURRENT or (if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0))
            s.commit(pi.intentSender)
        }
    }

    fun avisar(ctx: Context, titulo: String, texto: String, alTocar: Intent?, id: Int = 74) {
        val nm = ctx.getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(CANAL, "Actualizaciones", NotificationManager.IMPORTANCE_DEFAULT))
        val i = alTocar ?: Intent(ctx, Principal::class.java)
        try {
            nm.notify(id, NotificationCompat.Builder(ctx, CANAL).setSmallIcon(R.drawable.ic_axo).setContentTitle(titulo).setContentText(texto)
                .setStyle(NotificationCompat.BigTextStyle().bigText(texto)).setAutoCancel(true)
                .setContentIntent(PendingIntent.getActivity(ctx, id, i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)).build())
        } catch (e: SecurityException) {}
    }

    /** Ya corre la versión nueva (lo llama AlArrancar con MY_PACKAGE_REPLACED). */
    fun lista(ctx: Context) {
        Seguridad.ofrecer(ctx)
        programar(ctx)
        val e = estado(ctx)
        if (e.optString("situacion") != "Instalando…" && !e.has("antes")) return
        archivo(ctx).let { guarda(it, e.apply { remove("antes"); put("situacion", "") }.toString()) }
        val notas = e.optJSONArray("notas") ?: JSONArray()
        avisar(ctx, "Capa actualizada a la ${instalada(ctx).second}", (0 until minOf(4, notas.length())).joinToString("\n") { notas.getString(it) }.ifEmpty { "Ya tienes la última versión." }, null)
    }
}

class NovedadesServicio : JobService() {
    override fun onStartJob(p: JobParameters): Boolean {
        Thread {
            synchronized(NovedadesServicio::class.java) { Novedades.trabajar(applicationContext, p.extras.getString("que") ?: "ciclo") }
            jobFinished(p, false)
        }.start()
        return true
    }
    override fun onStopJob(p: JobParameters) = false
}

/** Lo que contesta Android sobre la instalación. */
class NovedadInstalada : BroadcastReceiver() {
    override fun onReceive(ctx: Context, intent: Intent) {
        // Lo que diga un intento viejo (ya abandonado) no cuenta
        if (intent.getIntExtra(PackageInstaller.EXTRA_SESSION_ID, -2) != Novedades.estado(ctx).optInt("sesion", -1)) return
        when (val s = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, -99)) {
            PackageInstaller.STATUS_SUCCESS -> {}
            PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                @Suppress("DEPRECATION") val i = intent.getParcelableExtra<Intent>(Intent.EXTRA_INTENT) ?: return
                Novedades.pon(ctx, "situacion" to "Android pide que la confirmes.")
                Novedades.avisar(ctx, "Actualización de la Capa lista", "Toca para terminar de instalarla.", Intent(i))
                if (intent.getBooleanExtra("aMano", false)) try { ctx.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) } catch (e: Exception) {}
            }
            else -> {
                val m = intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE) ?: "código $s"
                Novedades.pon(ctx, "omitir" to intent.getIntExtra("numero", 0), "situacion" to
                    if (s == PackageInstaller.STATUS_FAILURE_ABORTED) "Cancelaste la instalación; sigues en la versión que tenías." else "Android no la instaló ($m). Sigues en la versión que tenías.")
            }
        }
    }
}
