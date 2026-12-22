package mx.lalo.capa

import android.content.ComponentName
import android.content.Context
import android.graphics.Bitmap
import android.media.MediaMetadata
import android.media.session.MediaController
import android.media.session.MediaSessionManager
import android.media.session.PlaybackState
import android.provider.Settings
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.net.URLEncoder

/** Módulo «multimedia»: controla lo que suene en cualquier app (Spotify, YouTube Music…) y muestra la letra sincronizada (lrclib). */
object Musica {
    var titulo by mutableStateOf("")
    var artista by mutableStateOf("")
    var album by mutableStateOf("")
    var arte by mutableStateOf<Bitmap?>(null)
    var sonando by mutableStateOf(false)
    var app by mutableStateOf("")
    var duracion by mutableStateOf(0L)
    var posicion by mutableStateOf(0L)
    private var posicionEn = 0L
    private var velocidad = 1f
    var letra by mutableStateOf<List<Pair<Long, String>>>(emptyList())
    var letraDe = ""
    private var control: MediaController? = null
    private var gestor: MediaSessionManager? = null

    fun permitido(ctx: Context) = Settings.Secure.getString(ctx.contentResolver, "enabled_notification_listeners")
        ?.contains(ctx.packageName) == true

    fun posicionAhora(): Long = if (sonando) posicion + ((android.os.SystemClock.elapsedRealtime() - posicionEn) * velocidad).toLong() else posicion

    private val cb = object : MediaController.Callback() {
        override fun onMetadataChanged(m: MediaMetadata?) = leer()
        override fun onPlaybackStateChanged(s: PlaybackState?) = leer()
        override fun onSessionDestroyed() { elegir() }
    }

    fun iniciar(ctx: Context) {
        if (!permitido(ctx) || gestor != null) return
        gestor = ctx.getSystemService(MediaSessionManager::class.java)
        try {
            gestor!!.addOnActiveSessionsChangedListener({ elegir() }, ComponentName(ctx, Escucha::class.java))
        } catch (_: SecurityException) { gestor = null; return }
        elegir()
    }

    private fun elegir() {
        val lista = try { gestor?.getActiveSessions(null) } catch (_: Exception) { null } ?: emptyList()
        val c = lista.firstOrNull { it.playbackState?.state == PlaybackState.STATE_PLAYING } ?: lista.firstOrNull()
        if (c?.sessionToken != control?.sessionToken) {
            control?.unregisterCallback(cb); control = c; c?.registerCallback(cb)
        }
        leer()
    }

    private fun leer() {
        val c = control
        if (c == null) { titulo = ""; artista = ""; arte = null; sonando = false; return }
        val m = c.metadata
        titulo = m?.getString(MediaMetadata.METADATA_KEY_TITLE) ?: ""
        artista = m?.getString(MediaMetadata.METADATA_KEY_ARTIST) ?: m?.getString(MediaMetadata.METADATA_KEY_ALBUM_ARTIST) ?: ""
        album = m?.getString(MediaMetadata.METADATA_KEY_ALBUM) ?: ""
        arte = m?.getBitmap(MediaMetadata.METADATA_KEY_ALBUM_ART) ?: m?.getBitmap(MediaMetadata.METADATA_KEY_ART)
        duracion = m?.getLong(MediaMetadata.METADATA_KEY_DURATION) ?: 0L
        val st = c.playbackState
        sonando = st?.state == PlaybackState.STATE_PLAYING
        posicion = st?.position ?: 0L; posicionEn = st?.lastPositionUpdateTime ?: android.os.SystemClock.elapsedRealtime()
        velocidad = st?.playbackSpeed ?: 1f
        app = c.packageName
    }

    fun tocar() = control?.transportControls?.let { if (sonando) it.pause() else it.play() }
    fun siguiente() = control?.transportControls?.skipToNext()
    fun anterior() = control?.transportControls?.skipToPrevious()
    fun ir(ms: Long) = control?.transportControls?.seekTo(ms)

    /** Letra sincronizada de lrclib.net (igual que multimedia/lyrics.py). */
    suspend fun buscarLetra() = withContext(Dispatchers.IO) {
        val clave = "$artista|$titulo"
        if (clave == letraDe || titulo.isEmpty()) return@withContext
        letraDe = clave; letra = emptyList()
        try {
            val url = "https://lrclib.net/api/get?artist_name=${URLEncoder.encode(artista, "UTF-8")}&track_name=${URLEncoder.encode(titulo, "UTF-8")}" +
                (if (duracion > 0) "&duration=${duracion / 1000}" else "")
            val o = JSONObject(Fondo.descargar(url).decodeToString())
            val lrc = o.optString("syncedLyrics")
            letra = Regex("\\[(\\d+):(\\d+(?:\\.\\d+)?)\\](.*)").findAll(lrc).map {
                ((it.groupValues[1].toLong() * 60_000) + (it.groupValues[2].toDouble() * 1000).toLong()) to it.groupValues[3].trim()
            }.toList().ifEmpty { o.optString("plainLyrics").lines().filter { it.isNotBlank() }.map { -1L to it } }
        } catch (_: Exception) { }
    }
}

/** Notificaciones pendientes por app, para el globito rojo de los iconos. */
object Globitos { var cuenta by mutableStateOf<Map<String, Int>>(emptyMap()) }

/** Servicio de notificaciones: da acceso a los controles de música y avisa a Axo de cada notificación nueva. */
class Escucha : NotificationListenerService() {
    override fun onListenerConnected() { Ajustes.iniciar(this); Musica.iniciar(this); contar() }
    override fun onListenerDisconnected() { Globitos.cuenta = emptyMap() }
    override fun onNotificationRemoved(sbn: StatusBarNotification?) = contar()
    /** Globitos: cuántas notificaciones (sin las fijas ni los resúmenes de grupo) tiene cada app. */
    private fun contar() {
        val n = try { activeNotifications } catch (_: Exception) { null } ?: return
        Globitos.cuenta = n.filter { !it.isOngoing && it.notification.flags and android.app.Notification.FLAG_GROUP_SUMMARY == 0 }
            .groupingBy { it.packageName }.eachCount()
    }
    override fun onNotificationPosted(sbn: StatusBarNotification?) {
        contar()
        if (sbn == null || sbn.packageName == packageName || sbn.isOngoing) return
        Ajustes.iniciar(this)
        if (Ajustes.avisos) Axo.sentir("sorpresa", 2200)
    }
}
