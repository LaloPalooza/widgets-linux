package mx.lalo.capa

import android.Manifest
import android.app.ActivityManager
import android.app.AppOpsManager
import android.app.usage.UsageStatsManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.hardware.display.DisplayManager
import android.media.AudioDeviceInfo
import android.media.AudioManager
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.net.TrafficStats
import android.opengl.EGL14
import android.opengl.EGLConfig
import android.opengl.GLES20
import android.os.BatteryManager
import android.os.Build
import android.os.Environment
import android.os.PowerManager
import android.os.Process
import android.os.StatFs
import android.os.SystemClock
import android.view.Display
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import java.time.LocalDate
import java.time.ZoneId

/** Todo lo que Android deja leer del equipo sin root. Lo que no deja se dice tal cual en la página (nunca se inventa un dato). */
object Sistema {
    // ---------- batería ----------
    var bateria by mutableStateOf(100)
    var cargando by mutableStateOf(false)
    var temperatura by mutableStateOf(0f)
    var voltaje by mutableStateOf(0f)
    var corriente by mutableStateOf(0)            // mA; positivo = entra
    var salud by mutableStateOf("")
    var fuente by mutableStateOf("")
    var ciclos by mutableStateOf(-1)
    var tecnologia by mutableStateOf("")
    var faltaCarga by mutableStateOf(-1L)         // segundos
    // ---------- memoria y disco ----------
    var ramUsada by mutableStateOf(0L)
    var ramTotal by mutableStateOf(1L)
    var cache by mutableStateOf(0L)
    var swapUsada by mutableStateOf(0L)
    var swapTotal by mutableStateOf(0L)
    var discoUsado by mutableStateOf(0L)
    var discoTotal by mutableStateOf(1L)
    var encendido by mutableStateOf(0L)
    // ---------- CPU y GPU ----------
    data class Nucleo(val actual: Long, val min: Long, val max: Long) { val f get() = if (max <= min) 0f else ((actual - min).toFloat() / (max - min)).coerceIn(0f, 1f) }
    var nucleos by mutableStateOf<List<Nucleo>>(emptyList())
    var gpu by mutableStateOf("")
    var gpuVersion by mutableStateOf("")
    var usoGpu by mutableStateOf<Float?>(null)
    var termico by mutableStateOf("")
    // ---------- red ----------
    var bajada by mutableStateOf(0L)
    var subida by mutableStateOf(0L)
    var red by mutableStateOf("Sin conexión")
    var redTotal by mutableStateOf(0L to 0L)
    // ---------- salida ----------
    var salida by mutableStateOf("Bocina")
    var salidas by mutableStateOf<List<String>>(emptyList())
    var volumen by mutableStateOf(0f)
    var pantalla by mutableStateOf("")
    // ---------- procesos ----------
    data class Proceso(val nombre: String, val paquete: String, val detalle: String, val f: Float)
    var procesos by mutableStateOf<List<Proceso>>(emptyList())
    var usoDado by mutableStateOf(false)
    // ---------- historia (para las gráficas) ----------
    var hCpu by mutableStateOf<List<Float>>(emptyList())
    var hRam by mutableStateOf<List<Float>>(emptyList())
    var hBajada by mutableStateOf<List<Float>>(emptyList())
    var hTemp by mutableStateOf<List<Float>>(emptyList())

    val bateriaBaja get() = bateria <= 15 && !cargando
    val caliente get() = temperatura >= 42f
    val ram get() = ramUsada.toFloat() / ramTotal
    val disco get() = discoUsado.toFloat() / discoTotal
    val ritmoCpu get() = if (nucleos.isEmpty()) 0f else nucleos.map { it.f }.average().toFloat()
    val textoCpu get() = if (nucleos.isEmpty()) "—" else "${(ritmoCpu * 100).toInt()}"
    val pieCpu get() = if (nucleos.isEmpty()) "sin datos" else "de su frecuencia"
    val watts get() = voltaje * corriente / 1000f

    val modelo: String get() = Build.MODEL
    val nombre get() = if (modelo.startsWith(Build.MANUFACTURER, true)) modelo else "${Build.MANUFACTURER.replaceFirstChar { it.uppercase() }} $modelo"
    val chip: String get() = (if (Build.VERSION.SDK_INT >= 31) "${Build.SOC_MANUFACTURER} ${Build.SOC_MODEL}".takeIf { !it.contains("unknown") } else null)
        ?: leer("/proc/cpuinfo")?.lines()?.find { it.startsWith("Hardware") }?.substringAfter(':')?.trim() ?: Build.HARDWARE

    private var receptor: BroadcastReceiver? = null
    private var antesRed = Triple(0L, 0L, 0L)
    private var vuelta = 0

    fun iniciar(ctx: Context) {
        if (receptor != null) return
        receptor = object : BroadcastReceiver() {
            override fun onReceive(c: Context, i: Intent) {
                val nivel = i.getIntExtra(BatteryManager.EXTRA_LEVEL, -1); val escala = i.getIntExtra(BatteryManager.EXTRA_SCALE, 100)
                if (nivel >= 0) bateria = nivel * 100 / escala.coerceAtLeast(1)
                val st = i.getIntExtra(BatteryManager.EXTRA_STATUS, -1)
                cargando = st == BatteryManager.BATTERY_STATUS_CHARGING || st == BatteryManager.BATTERY_STATUS_FULL
                temperatura = i.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) / 10f
                voltaje = i.getIntExtra(BatteryManager.EXTRA_VOLTAGE, 0).let { if (it > 100) it / 1000f else it.toFloat() }
                tecnologia = i.getStringExtra(BatteryManager.EXTRA_TECHNOLOGY) ?: ""
                salud = when (i.getIntExtra(BatteryManager.EXTRA_HEALTH, 1)) {
                    BatteryManager.BATTERY_HEALTH_GOOD -> "Buena"; BatteryManager.BATTERY_HEALTH_OVERHEAT -> "Muy caliente"
                    BatteryManager.BATTERY_HEALTH_DEAD -> "Agotada"; BatteryManager.BATTERY_HEALTH_COLD -> "Fría"
                    BatteryManager.BATTERY_HEALTH_OVER_VOLTAGE -> "Voltaje alto"; else -> "Sin dato"
                }
                fuente = when (i.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0)) {
                    BatteryManager.BATTERY_PLUGGED_AC -> "Cargador"; BatteryManager.BATTERY_PLUGGED_USB -> "USB"
                    BatteryManager.BATTERY_PLUGGED_WIRELESS -> "Inalámbrica"; else -> "Batería"
                }
                if (Build.VERSION.SDK_INT >= 34) ciclos = i.getIntExtra(BatteryManager.EXTRA_CYCLE_COUNT, -1)
            }
        }
        ctx.applicationContext.registerReceiver(receptor, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        refrescar(ctx)
    }

    private fun leer(ruta: String): String? = try { File(ruta).readText().trim() } catch (_: Exception) { null }
    private fun <T> anota(h: List<T>, v: T) = (h + v).takeLast(40)

    /** Rápido: memoria, disco y tiempo encendido. */
    fun refrescar(ctx: Context) {
        val mi = ActivityManager.MemoryInfo(); ctx.getSystemService(ActivityManager::class.java).getMemoryInfo(mi)
        ramTotal = mi.totalMem.coerceAtLeast(1); ramUsada = mi.totalMem - mi.availMem
        val fs = StatFs(Environment.getDataDirectory().path)
        discoTotal = fs.totalBytes.coerceAtLeast(1); discoUsado = fs.totalBytes - fs.availableBytes
        encendido = SystemClock.elapsedRealtime() / 1000
    }

    /** Todo: solo corre mientras se ve la página de Sistema, un widget suyo o la isla abierta. */
    suspend fun muestrear(ctx: Context, conProcesos: Boolean) = withContext(Dispatchers.IO) {
        refrescar(ctx)
        // memoria fina
        leer("/proc/meminfo")?.lines()?.associate { l -> l.substringBefore(':') to (Regex("\\d+").find(l.substringAfter(':'))?.value?.toLong() ?: 0L) * 1024 }?.let { m ->
            cache = (m["Cached"] ?: 0) + (m["Buffers"] ?: 0)
            swapTotal = m["SwapTotal"] ?: 0; swapUsada = swapTotal - (m["SwapFree"] ?: 0)
        }
        // CPU: frecuencia de cada núcleo
        nucleos = (0 until Runtime.getRuntime().availableProcessors()).mapNotNull { i ->
            val d = "/sys/devices/system/cpu/cpu$i/cpufreq/"
            val a = leer(d + "scaling_cur_freq")?.toLongOrNull() ?: return@mapNotNull null
            Nucleo(a, leer(d + "cpuinfo_min_freq")?.toLongOrNull() ?: 0, leer(d + "cpuinfo_max_freq")?.toLongOrNull() ?: a)
        }
        // GPU
        if (gpu.isEmpty()) leerGpu()
        usoGpu = listOf("/sys/class/kgsl/kgsl-3d0/gpu_busy_percentage", "/sys/kernel/gpu/gpu_busy", "/sys/class/misc/mali0/device/utilization",
            "/sys/class/misc/mali0/device/utilisation").firstNotNullOfOrNull { r -> leer(r)?.let { Regex("\\d+").find(it)?.value?.toFloatOrNull() } }
        if (Build.VERSION.SDK_INT >= 29) termico = when (ctx.getSystemService(PowerManager::class.java).currentThermalStatus) {
            0 -> "Normal"; 1 -> "Tibio"; 2 -> "Caliente"; 3 -> "Muy caliente"; else -> "Crítico" }
        // batería: corriente (unos la dan en µA y otros en mA)
        val bm = ctx.getSystemService(BatteryManager::class.java)
        val ua = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CURRENT_NOW)
        val ma = if (ua == Int.MIN_VALUE) 0 else if (kotlin.math.abs(ua) > 20000) ua / 1000 else ua
        corriente = if (cargando) kotlin.math.abs(ma) else -kotlin.math.abs(ma)
        if (Build.VERSION.SDK_INT >= 28) faltaCarga = bm.computeChargeTimeRemaining().let { if (it > 0) it / 1000 else -1 }
        leerRed(ctx); leerSalida(ctx)
        if (conProcesos && vuelta % 2 == 0) leerProcesos(ctx)
        vuelta++
        hCpu = anota(hCpu, ritmoCpu); hRam = anota(hRam, ram); hBajada = anota(hBajada, bajada.toFloat()); hTemp = anota(hTemp, temperatura)
    }

    private fun leerRed(ctx: Context) {
        val t = SystemClock.elapsedRealtime(); val rx = TrafficStats.getTotalRxBytes(); val tx = TrafficStats.getTotalTxBytes()
        val (t0, r0, x0) = antesRed
        if (t0 > 0 && t > t0) { bajada = ((rx - r0) * 1000 / (t - t0)).coerceAtLeast(0); subida = ((tx - x0) * 1000 / (t - t0)).coerceAtLeast(0) }
        antesRed = Triple(t, rx, tx); redTotal = rx to tx
        val cm = ctx.getSystemService(ConnectivityManager::class.java)
        val nc = try { cm.getNetworkCapabilities(cm.activeNetwork) } catch (_: Exception) { null }
        red = when {
            nc == null -> "Sin conexión"
            nc.hasTransport(NetworkCapabilities.TRANSPORT_VPN) -> "VPN"
            nc.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) -> "Wi-Fi"
            nc.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) -> "Datos móviles"
            nc.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET) -> "Cable"
            else -> "Conectado"
        }
    }

    private fun nombreSalida(d: AudioDeviceInfo): String? = when (d.type) {
        AudioDeviceInfo.TYPE_BUILTIN_SPEAKER -> "Bocina"
        AudioDeviceInfo.TYPE_WIRED_HEADSET, AudioDeviceInfo.TYPE_WIRED_HEADPHONES -> "Audífonos de cable"
        AudioDeviceInfo.TYPE_BLUETOOTH_A2DP, 26 -> "${d.productName} (Bluetooth)"
        AudioDeviceInfo.TYPE_USB_HEADSET, AudioDeviceInfo.TYPE_USB_DEVICE, AudioDeviceInfo.TYPE_USB_ACCESSORY -> "${d.productName} (USB)"
        AudioDeviceInfo.TYPE_HDMI -> "HDMI"
        AudioDeviceInfo.TYPE_HEARING_AID -> "Audífono auditivo"
        else -> null
    }

    fun leerSalida(ctx: Context) {
        val am = ctx.getSystemService(AudioManager::class.java)
        val ds = am.getDevices(AudioManager.GET_DEVICES_OUTPUTS)
        salidas = ds.mapNotNull(::nombreSalida).distinct()
        // Android manda la música a lo último conectado; desde Android 13 lo dice él mismo
        val activa = if (Build.VERSION.SDK_INT >= 33) am.getAudioDevicesForAttributes(android.media.AudioAttributes.Builder()
            .setUsage(android.media.AudioAttributes.USAGE_MEDIA).build()).firstOrNull()?.let(::nombreSalida) else null
        salida = activa ?: salidas.firstOrNull { it != "Bocina" } ?: "Bocina"
        volumen = am.getStreamVolume(AudioManager.STREAM_MUSIC).toFloat() / am.getStreamMaxVolume(AudioManager.STREAM_MUSIC).coerceAtLeast(1)
        ctx.getSystemService(DisplayManager::class.java).getDisplay(Display.DEFAULT_DISPLAY)?.let { d ->
            val m = d.mode; pantalla = "${m.physicalWidth}×${m.physicalHeight} a ${m.refreshRate.toInt()} Hz" }
    }
    fun ponerVolumen(ctx: Context, v: Float) {
        val am = ctx.getSystemService(AudioManager::class.java)
        try { am.setStreamVolume(AudioManager.STREAM_MUSIC, (v * am.getStreamMaxVolume(AudioManager.STREAM_MUSIC)).toInt(), 0); volumen = v } catch (_: SecurityException) { }
    }

    /** Nombre y versión de la GPU, con un contexto OpenGL de 1×1 que se cierra enseguida. */
    private fun leerGpu() {
        try {
            val d = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY); val v = IntArray(2); EGL14.eglInitialize(d, v, 0, v, 1)
            val cfg = arrayOfNulls<EGLConfig>(1); val n = IntArray(1)
            EGL14.eglChooseConfig(d, intArrayOf(EGL14.EGL_RENDERABLE_TYPE, EGL14.EGL_OPENGL_ES2_BIT, EGL14.EGL_SURFACE_TYPE, EGL14.EGL_PBUFFER_BIT, EGL14.EGL_NONE), 0, cfg, 0, 1, n, 0)
            val c = EGL14.eglCreateContext(d, cfg[0], EGL14.EGL_NO_CONTEXT, intArrayOf(EGL14.EGL_CONTEXT_CLIENT_VERSION, 2, EGL14.EGL_NONE), 0)
            val s = EGL14.eglCreatePbufferSurface(d, cfg[0], intArrayOf(EGL14.EGL_WIDTH, 1, EGL14.EGL_HEIGHT, 1, EGL14.EGL_NONE), 0)
            EGL14.eglMakeCurrent(d, s, s, c)
            gpu = GLES20.glGetString(GLES20.GL_RENDERER) ?: "Sin dato"
            gpuVersion = GLES20.glGetString(GLES20.GL_VERSION)?.substringBefore(" V@")?.removePrefix("OpenGL ES ")?.substringBefore(" (")?.substringBefore(" build")?.take(24) ?: ""
            EGL14.eglMakeCurrent(d, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT)
            EGL14.eglDestroySurface(d, s); EGL14.eglDestroyContext(d, c)       // el display lo comparte la app: no se termina
        } catch (_: Exception) { gpu = "Sin dato" }
    }

    // ---------- procesos ----------
    fun usoPermitido(ctx: Context): Boolean {
        val ao = ctx.getSystemService(AppOpsManager::class.java)
        @Suppress("DEPRECATION") val m = ao.checkOpNoThrow(AppOpsManager.OPSTR_GET_USAGE_STATS, Process.myUid(), ctx.packageName)
        return m == AppOpsManager.MODE_ALLOWED || (m == AppOpsManager.MODE_DEFAULT && ctx.checkSelfPermission(Manifest.permission.PACKAGE_USAGE_STATS) == PackageManager.PERMISSION_GRANTED)
    }

    private fun leerProcesos(ctx: Context) {
        usoDado = usoPermitido(ctx)
        procesos = if (usoDado) usoDeHoy(ctx) else emptyList()
    }

    private fun usoDeHoy(ctx: Context): List<Proceso> {
        val us = ctx.getSystemService(UsageStatsManager::class.java)
        val desde = LocalDate.now().atStartOfDay(ZoneId.systemDefault()).toInstant().toEpochMilli()
        val l = us.queryAndAggregateUsageStats(desde, System.currentTimeMillis()).values
            .filter { it.totalTimeInForeground > 60_000 && it.packageName != ctx.packageName }.sortedByDescending { it.totalTimeInForeground }.take(12)
        val max = l.firstOrNull()?.totalTimeInForeground?.toFloat() ?: 1f
        return l.map { val m = it.totalTimeInForeground / 60_000
            Proceso(nombreApp(ctx, it.packageName) ?: it.packageName, it.packageName, if (m >= 60) "${m / 60} h ${m % 60} min" else "$m min", it.totalTimeInForeground / max) }
    }

    private fun nombreApp(ctx: Context, p: String) = Apps.lista.find { it.paquete == p }?.nombre
        ?: try { ctx.packageManager.getApplicationLabel(ctx.packageManager.getApplicationInfo(p, 0)).toString() } catch (_: Exception) { null }

    fun gb(b: Long) = "%.1f GB".format(b / 1_073_741_824.0)
    fun velocidad(b: Long) = when { b >= 1_048_576 -> "%.1f MB/s".format(b / 1_048_576.0); b >= 1024 -> "${b / 1024} KB/s"; else -> "$b B/s" }
    fun tamano(b: Long) = if (b >= 1_073_741_824) gb(b) else "${b / 1_048_576} MB"
    fun duracion(s: Long) = (if (s >= 86400) "${s / 86400} d " else "") + (if (s >= 3600) "${s / 3600 % 24} h " else "") + "${s / 60 % 60} min"
}
