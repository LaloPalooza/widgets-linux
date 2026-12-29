package mx.lalo.capa

import android.app.Application
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

/**
 * Crea todo el estado en el hilo principal antes que cualquier pantalla, servicio o alarma. Si un objeto con estado de Compose
 * nace en otro hilo mientras se dibuja, la app se cierra («Reading a state that was created after the snapshot was taken»).
 */
class Capa : Application() {
    override fun onCreate() {
        super.onCreate()
        // El proceso de actualizaciones no carga nada de la interfaz: así puede arreglar una versión que no abra
        if (proceso().endsWith(":novedades")) return
        try { Novedades.programar(this) } catch (e: Exception) {}
        Ajustes.iniciar(this)
        listOf(Vidrio, Fondo, Apps, Sistema, Musica, Globitos, Axo, AxoDatos, Escritorio, Noticias, Fotos, Ola, Spotify).forEach { it.hashCode() }
        AxoDatos.iniciar(this); Escritorio.iniciar(this); Sistema.iniciar(this)
        // Iconos y vidrio se adelantan mientras Android abre la pantalla
        Fondo.medir(this)
        CoroutineScope(Dispatchers.Default).launch { try { Apps.cargar(this@Capa) } catch (_: Exception) {} }
        CoroutineScope(Dispatchers.Default).launch { try { Fondo.cargar(this@Capa) } catch (_: Exception) {} }
    }
    private fun proceso(): String = if (android.os.Build.VERSION.SDK_INT >= 28) getProcessName()
        else try { java.io.File("/proc/self/cmdline").readText().trim('\u0000') } catch (e: Exception) { "" }
}
