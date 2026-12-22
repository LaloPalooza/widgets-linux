package mx.lalo.capa

import android.app.ActivityManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.BatteryManager
import android.os.Environment
import android.os.StatFs
import android.os.SystemClock
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** Lo que sí deja ver Android del módulo «sistema»: batería, temperatura de la batería, RAM, almacenamiento y tiempo encendido.
 *  (Procesos de otras apps, CPU por núcleo y discos externos no están disponibles para una app normal.) */
object Sistema {
    var bateria by mutableStateOf(100)
    var cargando by mutableStateOf(false)
    var temperatura by mutableStateOf(0f)
    var ramUsada by mutableStateOf(0L)
    var ramTotal by mutableStateOf(1L)
    var discoUsado by mutableStateOf(0L)
    var discoTotal by mutableStateOf(1L)
    var encendido by mutableStateOf(0L)

    val bateriaBaja get() = bateria <= 15 && !cargando
    val caliente get() = temperatura >= 42f

    private var receptor: BroadcastReceiver? = null

    fun iniciar(ctx: Context) {
        if (receptor != null) return
        receptor = object : BroadcastReceiver() {
            override fun onReceive(c: Context, i: Intent) {
                val nivel = i.getIntExtra(BatteryManager.EXTRA_LEVEL, -1); val escala = i.getIntExtra(BatteryManager.EXTRA_SCALE, 100)
                if (nivel >= 0) bateria = nivel * 100 / escala.coerceAtLeast(1)
                val st = i.getIntExtra(BatteryManager.EXTRA_STATUS, -1)
                cargando = st == BatteryManager.BATTERY_STATUS_CHARGING || st == BatteryManager.BATTERY_STATUS_FULL
                temperatura = i.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, 0) / 10f
            }
        }
        ctx.applicationContext.registerReceiver(receptor, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        refrescar(ctx)
    }

    fun refrescar(ctx: Context) {
        val am = ctx.getSystemService(ActivityManager::class.java)
        val mi = ActivityManager.MemoryInfo(); am.getMemoryInfo(mi)
        ramTotal = mi.totalMem; ramUsada = mi.totalMem - mi.availMem
        val fs = StatFs(Environment.getDataDirectory().path)
        discoTotal = fs.totalBytes; discoUsado = fs.totalBytes - fs.availableBytes
        encendido = SystemClock.elapsedRealtime() / 1000
    }

    fun gb(b: Long) = "%.1f GB".format(b / 1_073_741_824.0)
}
