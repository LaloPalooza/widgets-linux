package mx.lalo.capa

import android.app.Application

/**
 * Crea todo el estado en el hilo principal antes que cualquier pantalla, servicio o alarma. Si un objeto con estado de Compose
 * nace en otro hilo mientras se dibuja, la app se cierra («Reading a state that was created after the snapshot was taken»).
 */
class Capa : Application() {
    override fun onCreate() {
        super.onCreate()
        Ajustes.iniciar(this)
        listOf(Vidrio, Fondo, Apps, Sistema, Musica, Globitos, Axo, AxoDatos, Escritorio).forEach { it.hashCode() }
        AxoDatos.iniciar(this); Escritorio.iniciar(this); Sistema.iniciar(this)
    }
}
