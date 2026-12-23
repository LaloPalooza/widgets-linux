package mx.lalo.capa

import android.Manifest
import android.annotation.SuppressLint
import android.content.Context
import android.content.pm.PackageManager
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.AudioTrack
import android.media.MediaRecorder
import android.os.Handler
import android.os.Looper
import kotlin.concurrent.thread
import kotlin.math.abs
import kotlin.math.sqrt

/** Repite lo que dices con su voz (más aguda). El micrófono se abre solo con el botón y nada se guarda. Igual que `eco` en mascota_vida.py. */
object Eco {
    const val RITMO = 22050
    @Volatile private var activo = false
    private val mano = Handler(Looper.getMainLooper())
    fun permitido(ctx: Context) = ctx.checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
    fun parar() { activo = false }

    /** Corta la frase: espera a que hables y para tras 0.8 s de silencio (8 s como mucho). Trozos de 50 ms. */
    class Corte {
        private val fondo = ArrayList<Double>(); private val previo = ArrayDeque<ShortArray>(); val voz = ArrayList<ShortArray>()
        private var callado = 0; private var k = 0; var hablo = false; private set
        /** true = ya terminó. */
        fun mete(t: ShortArray): Boolean {
            val r = sqrt(t.sumOf { it.toDouble() * it } / t.size.coerceAtLeast(1)); k++
            if (fondo.size < 6) { fondo += r; return false }
            val fuerte = r > maxOf(300.0, 2.5 * fondo.sorted()[2])
            if (!hablo) {
                previo += t; if (previo.size > 4) previo.removeFirst()
                if (fuerte) { hablo = true; voz += previo } else if (k > 20 * 6) return true
                return false
            }
            voz += t; callado = if (fuerte) 0 else callado + 1
            return callado >= 16 || voz.size > 20 * 8
        }
    }

    /** estado: oyendo, hablando, silencio, sinmicro, fin (en el hilo principal). */
    @SuppressLint("MissingPermission")
    fun repetir(estado: (String) -> Unit) {
        if (activo) return
        activo = true
        fun di(e: String) { mano.post { estado(e) } }
        thread(name = "eco") {
            var mic: AudioRecord? = null
            try {
                val paso = RITMO / 20; val corte = Corte()
                mic = AudioRecord(MediaRecorder.AudioSource.MIC, RITMO, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT,
                    maxOf(AudioRecord.getMinBufferSize(RITMO, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT), paso * 4))
                if (mic.state != AudioRecord.STATE_INITIALIZED) { di("sinmicro"); return@thread }
                mic.startRecording(); di("oyendo")
                while (activo) { val t = ShortArray(paso); var n = 0; while (n < paso && activo) { val l = mic.read(t, n, paso - n); if (l <= 0) break; n += l }; if (n < paso || corte.mete(t)) break }
                mic.stop()
                if (!activo) { di("fin"); return@thread }
                if (!corte.hablo) { di("silencio"); return@thread }
                val voz = ShortArray(corte.voz.sumOf { it.size }); var i = 0; corte.voz.forEach { it.copyInto(voz, i); i += it.size }
                val gana = minOf(6f, 26000f / voz.maxOf { abs(it.toInt()) }.coerceAtLeast(1))
                for (j in voz.indices) voz[j] = (voz[j] * gana).toInt().toShort()
                di("hablando")
                val r = (RITMO * 1.55f).toInt()              // más rápido = más agudo
                val t = AudioTrack.Builder().setAudioAttributes(AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_MEDIA).setContentType(AudioAttributes.CONTENT_TYPE_SPEECH).build())
                    .setAudioFormat(AudioFormat.Builder().setSampleRate(r).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_MONO).build())
                    .setTransferMode(AudioTrack.MODE_STATIC).setBufferSizeInBytes(voz.size * 2).build()
                try { t.write(voz, 0, voz.size); t.play(); val fin = System.currentTimeMillis() + voz.size * 1000L / r + 150; while (activo && System.currentTimeMillis() < fin) Thread.sleep(40) } finally { t.release() }
                di("fin")
            } catch (_: Exception) { di("sinmicro") } finally { mic?.release(); activo = false }
        }
    }
}
