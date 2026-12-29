package mx.lalo.capa

import android.content.Context
import android.content.SharedPreferences
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import kotlin.properties.ReadWriteProperty
import kotlin.reflect.KProperty

/** Ajustes de la capa (equivale a los JSON de ~/.config/lalo-widgets en Linux). Cada cambio se guarda y se ve en vivo. */
object Ajustes {
    private lateinit var p: SharedPreferences
    fun iniciar(ctx: Context) { if (!::p.isInitialized) {
        p = ctx.getSharedPreferences("ajustes", Context.MODE_PRIVATE)
        crear.forEach { it() }          // todos los estados nacen aquí, en el hilo principal
    } }
    private val crear = mutableListOf<() -> Unit>()

    private class Txt(val clave: String, val def: String) : ReadWriteProperty<Any?, String> {
        var estado: androidx.compose.runtime.MutableState<String>? = null
        init { crear += { s() } }
        private fun s(): androidx.compose.runtime.MutableState<String> =
            estado ?: mutableStateOf(p.getString(clave, def) ?: def).also { estado = it }
        override fun getValue(thisRef: Any?, property: KProperty<*>) = s().value
        override fun setValue(thisRef: Any?, property: KProperty<*>, value: String) { s().value = value; p.edit().putString(clave, value).apply() }
    }
    private class Num(val clave: String, val def: Float) : ReadWriteProperty<Any?, Float> {
        var estado: androidx.compose.runtime.MutableState<Float>? = null
        init { crear += { s() } }
        private fun s() = estado ?: mutableStateOf(p.getFloat(clave, def)).also { estado = it }
        override fun getValue(thisRef: Any?, property: KProperty<*>) = s().value
        override fun setValue(thisRef: Any?, property: KProperty<*>, value: Float) { s().value = value; p.edit().putFloat(clave, value).apply() }
    }
    private class Sw(val clave: String, val def: Boolean) : ReadWriteProperty<Any?, Boolean> {
        var estado: androidx.compose.runtime.MutableState<Boolean>? = null
        init { crear += { s() } }
        private fun s() = estado ?: mutableStateOf(p.getBoolean(clave, def)).also { estado = it }
        override fun getValue(thisRef: Any?, property: KProperty<*>) = s().value
        override fun setValue(thisRef: Any?, property: KProperty<*>, value: Boolean) { s().value = value; p.edit().putBoolean(clave, value).apply() }
    }

    // ---------- apariencia (módulo «apariencia» de Linux) ----------
    /** normal (vidrio difuminado y animaciones completas) u optimizado (sin desenfoque, menos animación) */
    var modo by Txt("modo", "normal")
    /** fondo (colores del fondo, como end-4), rosa o propio */
    var origenColor by Txt("origenColor", "fondo")
    var tonoPropio by Num("tonoPropio", 330f)
    /** auto, claro u oscuro */
    var esquema by Txt("esquema", "auto")
    /** misma transparencia en todo (0 = transparente, 1 = opaco) */
    var opacidad by Num("opacidad", 0.62f)
    var desenfoque by Num("desenfoque", 28f)
    var ocultarBarraAndroid by Sw("ocultarBarraAndroid", false)
    /** Las apps recién instaladas se ponen solas en el inicio; conocidas = paquetes ya vistos (para saber cuáles son nuevas). */
    var nuevasEnInicio by Sw("inicio.nuevas", true)
    var conocidas by Txt("inicio.conocidas", "")
    var formato24 by Sw("formato24", true)

    // ---------- menú de apps ----------
    var ancladas by Txt("ancladas", "")

    // ---------- Axo (mismos nombres que mascota.json) ----------
    /** Quién cuelga de la isla: arana o ajolote (PERSONAJES). El nombre y los ojos propios de cada quien, si no los cambiaste. */
    var mascota by Txt("mascota", "arana")
    private var nombreAxo by Txt("axo.nombre", "Axo")
    private var nombreArana by Txt("arana.nombre", "Teji")
    fun nombreDe(quien: String) = if (quien == "arana") nombreArana else nombreAxo
    var nombre: String get() = nombreDe(mascota); set(v) { if (mascota == "arana") nombreArana = v else nombreAxo = v }
    private var ojosArana by Txt("arana.ojos", "kawaii")
    fun ojosDe(quien: String) = if (quien == "arana") ojosArana else ojos
    var ojosVivos: String get() = ojosDe(mascota); set(v) { if (mascota == "arana") ojosArana = v else ojos = v }
    var inclinar by Sw("mascota.inclinar", true)
    var variedad by Txt("axo.variedad", "tema")
    var cuerpo by Txt("axo.cuerpo", "#f7b6cf")
    var branquias by Txt("axo.branquias", "#e8608f")
    var ojos by Txt("axo.ojos", "brillantes")
    var contorno by Sw("axo.contorno", true)
    var tamano by Num("axo.tamano", 1.0f)
    var hilo by Num("axo.hilo", 30f)
    var tipoHilo by Txt("axo.tipoHilo", "cadena")
    var columpio by Sw("axo.columpio", true)
    var seguirDedo by Sw("axo.seguirDedo", true)
    var musica by Sw("axo.musica", true)
    var sistema by Sw("axo.sistema", true)
    var avisos by Sw("axo.avisos", true)
    var festividades by Sw("axo.festividades", true)
    var dormir by Sw("axo.dormir", true)
    /** Cada cuánto se asoma a chismosear: nunca, poco, normal, mucho. */
    var chisme by Txt("mascota.chisme", "normal")
    /** Código que muestra la laptop para tener la misma mascota en los dos (Enlace); vacío = sin enlazar. */
    var codigoEnlace by Txt("mascota.codigo", "")
    var ipEnlace by Txt("mascota.ip", "")
    var chismeFuera by Sw("mascota.chismeFuera", true)
    var chismeRespeta by Sw("mascota.chismeRespeta", false)
    var mostrarAxo by Sw("axo.mostrar", true)

    // ---------- dock de la derecha y multitarea ----------
    var lateralVer by Sw("lateral.ver", true)
    var lateral by Txt("lateral.herramientas", "ram|bateria|foco|volumen|musica")
    var historial by Txt("recientes.historial", "")
    var parejas by Txt("recientes.parejas", "")
    /** Tarjetas que quitaste (paquete=cuándo): vuelven a salir si abres la app. */
    var quitadas by Txt("recientes.quitadas", "")
    var candados by Txt("recientes.candados", "")
    var orilla by Sw("orilla.ver", true)
    var orillaAltura by Num("orilla.altura", 0.32f)

    // ---------- fotos, ola y Spotify ----------
    var fotosCada by Txt("fotos.cada", "60")
    var olaReal by Sw("ola.real", false)
    var spotifyId by Txt("spotify.id", "")

    // ---------- fondos ----------
    var vivo by Txt("fondos.vivo", "aurora")
    var vivoTono by Num("fondos.vivoTono", 330f)
    var fondoBusqueda by Txt("fondos.busqueda", "")

    val optimizado get() = modo == "optimizado"
}
