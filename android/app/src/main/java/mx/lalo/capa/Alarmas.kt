package mx.lalo.capa

import android.Manifest
import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime
import java.time.ZoneId

/** Avisos de Axo con alarmas de Android (en Linux los revisaba un temporizador de Quickshell y notify-send). */
object Alarmas {
    private const val CANAL = "axo"

    fun canal(ctx: Context) {
        if (Build.VERSION.SDK_INT >= 26) ctx.getSystemService(NotificationManager::class.java).createNotificationChannel(
            NotificationChannel(CANAL, "Avisos de la mascota", NotificationManager.IMPORTANCE_HIGH).apply {
                description = "Recordatorios, fin del foco y hábitos"
            })
    }

    fun avisar(ctx: Context, titulo: String, texto: String, id: Int) {
        canal(ctx)
        if (Build.VERSION.SDK_INT >= 33 && ctx.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) return
        val abrir = PendingIntent.getActivity(ctx, 0, Intent(ctx, Principal::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            PendingIntent.FLAG_IMMUTABLE)
        NotificationManagerCompat.from(ctx).notify(id, NotificationCompat.Builder(ctx, CANAL)
            .setSmallIcon(R.drawable.ic_axo).setContentTitle(titulo).setContentText(texto)
            .setStyle(NotificationCompat.BigTextStyle().bigText(texto))
            .setPriority(NotificationCompat.PRIORITY_HIGH).setCategory(NotificationCompat.CATEGORY_REMINDER)
            .setContentIntent(abrir).setAutoCancel(true).build())
    }

    /**
     * El foco como notificación fija con cuenta atrás. En Android 16 pide salir como «actividad en vivo»: así el celular
     * puede mostrarlo en su isla aunque estés en otra app (depende de la marca).
     */
    private fun focoEnVivo(ctx: Context, f: Foco?) {
        val nm = NotificationManagerCompat.from(ctx)
        if (f == null || (Build.VERSION.SDK_INT >= 33 && ctx.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)) { nm.cancel(VIVO); return }
        if (Build.VERSION.SDK_INT >= 26) ctx.getSystemService(NotificationManager::class.java).createNotificationChannel(
            NotificationChannel("foco", "Foco en curso", NotificationManager.IMPORTANCE_DEFAULT).apply { setSound(null, null); enableVibration(false) })
        val abrir = PendingIntent.getActivity(ctx, 0, Intent(ctx, Principal::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK), PendingIntent.FLAG_IMMUTABLE)
        val b = NotificationCompat.Builder(ctx, "foco").setSmallIcon(R.drawable.ic_axo).setOngoing(true).setOnlyAlertOnce(true).setContentIntent(abrir)
            .setContentTitle(if (f.etiqueta == "descanso") "Descanso" else "Foco" + (if (f.etiqueta.isNotEmpty()) ": ${f.etiqueta}" else ""))
            .setCategory(NotificationCompat.CATEGORY_PROGRESS)
        if (f.pausado == null) b.setWhen(f.fin * 1000).setShowWhen(true).setUsesChronometer(true).setChronometerCountDown(true).setContentText("${f.minutos} minutos")
        else b.setShowWhen(false).setContentText("En pausa")
        b.addExtras(android.os.Bundle().apply { putBoolean("android.requestPromotedOngoing", true) })
        nm.notify(VIVO, b.build())
    }
    private const val VIVO = 8

    private fun pi(ctx: Context, clave: String) = PendingIntent.getBroadcast(ctx, clave.hashCode(),
        Intent(ctx, Alarma::class.java).setAction(clave), PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)

    private fun poner(ctx: Context, am: AlarmManager, clave: String, cuandoSeg: Long) {
        val ms = cuandoSeg * 1000
        val exacta = Build.VERSION.SDK_INT < 31 || am.canScheduleExactAlarms()
        if (exacta) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, ms, pi(ctx, clave))
        else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, ms, pi(ctx, clave))
    }

    /** Programa todo lo pendiente y cancela lo que ya no existe. */
    fun programar(ctx: Context, d: Datos) {
        val am = ctx.getSystemService(AlarmManager::class.java)
        val prefs = ctx.getSharedPreferences("alarmas", Context.MODE_PRIVATE)
        val nuevas = mutableSetOf<String>()
        val ahora = System.currentTimeMillis() / 1000
        d.recordatorios.forEach { nuevas += "r:${it.id}"; poner(ctx, am, "r:${it.id}", maxOf(it.cuando, ahora + 1)) }
        d.foco?.takeIf { it.pausado == null }?.let { nuevas += "foco"; poner(ctx, am, "foco", maxOf(it.fin, ahora + 1)) }
        d.habitos.filter { it.hora.isNotEmpty() }.forEach { h ->
            val (hh, mm) = h.hora.split(":").map { it.toInt() }
            var t = LocalDateTime.of(LocalDate.now(), LocalTime.of(hh % 24, mm % 60))
            if (!t.isAfter(LocalDateTime.now()) || h.avisado == AxoDatos.hoy()) t = t.plusDays(1)
            nuevas += "h:${h.id}"; poner(ctx, am, "h:${h.id}", t.atZone(ZoneId.systemDefault()).toEpochSecond())
        }
        (prefs.getStringSet("claves", emptySet())!! - nuevas).forEach { am.cancel(pi(ctx, it)) }
        prefs.edit().putStringSet("claves", nuevas).apply()
        focoEnVivo(ctx, d.foco)
    }
}

class Alarma : BroadcastReceiver() {
    override fun onReceive(ctx: Context, intent: Intent) {
        Ajustes.iniciar(ctx); AxoDatos.iniciar(ctx)
        val clave = intent.action ?: return
        when {
            clave.startsWith("r:") -> AxoDatos.disparar(clave.drop(2))?.let {
                Alarmas.avisar(ctx, "Te recuerdo", it, clave.hashCode())
                Axo.decirGlobo("Te recuerdo: $it", 15000); Axo.sentir("sorpresa", 3000)
            }
            clave == "foco" -> AxoDatos.focoFin()?.let { f ->
                val descanso = f.etiqueta == "descanso"
                Alarmas.avisar(ctx, if (descanso) "Se acabó el descanso" else "¡Foco terminado!",
                    if (descanso) "A darle otra vez." else "${f.minutos} minutos${if (f.etiqueta.isNotEmpty()) " de ${f.etiqueta}" else ""}. Toca descanso de 5.", 7)
                Axo.sentir("festeja", 4000)
            }
            clave.startsWith("h:") -> {
                val h = AxoDatos.datos.habitos.find { it.id == clave.drop(2) } ?: return
                val hecho = h.dias[AxoDatos.hoy()] ?: 0
                if (hecho < h.meta) Alarmas.avisar(ctx, h.nombre, "Llevas $hecho de ${h.meta} hoy." +
                    (if (h.racha > 0) " Racha: ${h.racha} días." else ""), clave.hashCode())
                AxoDatos.marcarAvisado(h.id)
            }
        }
    }
}

class AlArrancar : BroadcastReceiver() {
    override fun onReceive(ctx: Context, intent: Intent) {
        if (intent.action == Intent.ACTION_MY_PACKAGE_REPLACED) try { Novedades.lista(ctx) } catch (e: Exception) {}
        Ajustes.iniciar(ctx); AxoDatos.iniciar(ctx)
        Alarmas.programar(ctx, AxoDatos.datos)
    }
}
