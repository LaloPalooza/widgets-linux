package mx.lalo.capa

import android.Manifest
import android.app.AlarmManager
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Tune
import androidx.compose.material.icons.rounded.Home
import androidx.compose.material.icons.rounded.BatteryChargingFull
import androidx.compose.material.icons.rounded.Block
import androidx.compose.material.icons.rounded.CheckCircle
import androidx.compose.material.icons.rounded.ColorLens
import androidx.compose.material.icons.rounded.Image
import androidx.compose.material.icons.rounded.Info
import androidx.compose.material.icons.rounded.MusicNote
import androidx.compose.material.icons.rounded.Pause
import androidx.compose.material.icons.rounded.Pets
import androidx.compose.material.icons.rounded.PlayArrow
import androidx.compose.material.icons.rounded.Schedule
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.Security
import androidx.compose.material.icons.rounded.SkipNext
import androidx.compose.material.icons.rounded.SkipPrevious
import androidx.compose.material.icons.rounded.SystemUpdate
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

private fun tiempo(ms: Long) = "%d:%02d".format(ms / 60000, ms / 1000 % 60)

/** Multimedia (multimedia/qml): carátula, controles, barra de tiempo y letra sincronizada. */
@Composable
fun PanelMusica() {
    val ctx = LocalContext.current
    var permitido by remember { mutableStateOf(Musica.permitido(ctx)) }
    var pos by remember { mutableStateOf(0L) }
    LaunchedEffect(Unit) { while (true) { pos = Musica.posicionAhora(); permitido = Musica.permitido(ctx); if (permitido) Musica.iniciar(ctx); delay(250) } }
    LaunchedEffect(Musica.titulo, Musica.artista) { Musica.buscarLetra() }
    var parte by rememberSaveable { mutableStateOf("suena") }
    Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Opciones(listOf("suena" to "Suena", "spotify" to "Spotify"), parte) { parte = it }
        if (parte == "spotify") { PestanaSpotify(); return@Column }
        if (!permitido) {
            Text("Para ver y controlar lo que suena (Spotify, YouTube Music…), Android pide «Acceso a notificaciones» para la Capa de Lalo.", fontSize = 13.sp)
            Boton("Dar acceso", activo = true) { ctx.startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)) }
            return@Column
        }
        if (Musica.titulo.isEmpty()) { Text("No suena nada. Pon música en cualquier app y aquí aparece.", fontSize = 14.sp); return@Column }
        Row(verticalAlignment = Alignment.CenterVertically) {
            val arte = Musica.arte
            Box(Modifier.size(84.dp).clip(RoundedCornerShape(16.dp)).background(MaterialTheme.colorScheme.primaryContainer), contentAlignment = Alignment.Center) {
                if (arte != null) Image(arte.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
                else Icon(Icons.Rounded.MusicNote, null, Modifier.size(40.dp), tint = MaterialTheme.colorScheme.onPrimaryContainer)
            }
            Spacer(Modifier.width(14.dp))
            Column(Modifier.weight(1f)) {
                Text(Musica.titulo, fontWeight = FontWeight.Bold, fontSize = 17.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
                Text(Musica.artista, fontSize = 14.sp, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 1)
            }
        }
        if (Musica.duracion > 0) {
            Slider(pos.toFloat().coerceIn(0f, Musica.duracion.toFloat()), { Musica.ir(it.toLong()) }, valueRange = 0f..Musica.duracion.toFloat())
            Row { Text(tiempo(pos), fontSize = 12.sp); Spacer(Modifier.weight(1f)); Text(tiempo(Musica.duracion), fontSize = 12.sp) }
        }
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Center, verticalAlignment = Alignment.CenterVertically) {
            BotonIcono(Icons.Rounded.SkipPrevious, "Anterior", tam = 48.dp) { Musica.anterior() }
            Spacer(Modifier.width(14.dp))
            BotonIcono(if (Musica.sonando) Icons.Rounded.Pause else Icons.Rounded.PlayArrow, "Reproducir", tam = 60.dp, relleno = true) { Musica.tocar() }
            Spacer(Modifier.width(14.dp))
            BotonIcono(Icons.Rounded.SkipNext, "Siguiente", tam = 48.dp) { Musica.siguiente() }
        }
        OlaActiva()
        if (Ola.viva) DibujoOla(MaterialTheme.colorScheme.primary, Modifier.fillMaxWidth().height(48.dp))
        val letra = Musica.letra
        if (letra.isNotEmpty()) {
            val actual = letra.indexOfLast { it.first in 0..pos }
            val lista = rememberLazyListState()
            LaunchedEffect(actual) { if (actual > 1) lista.animateScrollToItem(actual - 1) }
            LazyColumn(Modifier.fillMaxWidth().heightIn(max = 170.dp), lista) {
                itemsIndexed(letra) { i, (ms, linea) ->
                    Text(linea.ifEmpty { "♪" }, Modifier.fillMaxWidth().clickable(enabled = ms >= 0) { Musica.ir(ms) }.padding(vertical = 3.dp),
                        fontSize = if (i == actual) 17.sp else 15.sp, fontWeight = if (i == actual) FontWeight.Bold else FontWeight.Normal,
                        color = if (i == actual) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant, textAlign = TextAlign.Center)
                }
            }
        }
    }
}

/** Fondos de Wallhaven (fondos-app, versión sencilla): buscar y poner en inicio, bloqueo o ambos. */
@Composable
fun PanelFondos() {
    val ctx = LocalContext.current
    val alcance = rememberCoroutineScope()
    var q by rememberSaveable { mutableStateOf(Ajustes.fondoBusqueda) }
    var resultados by remember { mutableStateOf<List<Fondo.Resultado>>(emptyList()) }
    val minis = remember { mutableStateOf(mapOf<String, ImageBitmap>()) }
    var estado by remember { mutableStateOf("") }
    var elegido by remember { mutableStateOf<Fondo.Resultado?>(null) }
    fun buscar() = alcance.launch {
        Ajustes.fondoBusqueda = q; estado = "Buscando…"
        try {
            resultados = Fondo.buscar(q); estado = if (resultados.isEmpty()) "Sin resultados" else ""
            resultados.forEach { r -> launch { Fondo.miniatura(r.miniatura)?.let { minis.value = minis.value + (r.id to it.asImageBitmap()) } } }
        } catch (e: Exception) { estado = "No pude conectar con Wallhaven" }
    }
    LaunchedEffect(Unit) { if (resultados.isEmpty()) buscar() }
    var animados by rememberSaveable { mutableStateOf("no") }
    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Opciones(listOf("no" to "Wallhaven", "si" to "Animados"), animados) { animados = it }
        if (animados == "si") {
            var puesto by remember { mutableStateOf(Vivos.puesto(ctx)) }
            androidx.lifecycle.compose.LifecycleResumeEffect(Unit) { puesto = Vivos.puesto(ctx); onPauseOrDispose { } }
            Text(if (puesto) "Los cambios se ven al instante. El fondo sigue a tu dedo." else "Los mismos de Linux. Elige uno y tócalo: Android te enseña la vista previa para confirmarlo.", fontSize = 13.sp)
            Vivos.NOMBRES.chunked(2).forEach { f -> Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { f.forEach { (id, n) -> Boton(n, activo = Ajustes.vivo == id, modifier = Modifier.weight(1f)) { Ajustes.vivo = id } } } }
            Deslizador("Color", Ajustes.vivoTono, 0f..359f, "${Ajustes.vivoTono.toInt()}°") { Ajustes.vivoTono = it }
            LaunchedEffect(Ajustes.vivoTono, puesto) { delay(400); Fondo.cargar(ctx) }
            val (a, b, o) = Vivos.colores(Ajustes.vivoTono)
            Box(Modifier.fillMaxWidth().height(28.dp).clip(RoundedCornerShape(14.dp)).background(androidx.compose.ui.graphics.Brush.horizontalGradient(listOf(o, a, b))))
            if (!puesto) Boton("Poner fondo animado", Icons.Rounded.Image, true) { Vivos.poner(ctx) }
            else Text("Para quitarlo, pon cualquier otro fondo (en Wallhaven o en los ajustes de Android).", fontSize = 12.sp)
            Text("Se detiene cuando no se ve. Gasta algo más de batería que una foto; el modo optimizado lo reduce.", fontSize = 12.sp)
            return@Column
        }
        Campo(q, { q = it }, "Buscar en Wallhaven (vacío: lo más popular)", alEnviar = { buscar() }) {
            BotonIcono(Icons.Rounded.Search, "Buscar", tam = 38.dp, relleno = true) { buscar() }
        }
        if (estado.isNotEmpty()) Text(estado, fontSize = 13.sp)
        val e = elegido
        if (e != null) Tarjeta(Modifier.fillMaxWidth()) {
            Text("Poner este fondo (${e.resolucion}) en:", fontSize = 14.sp)
            Spacer(Modifier.height(6.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("inicio" to "Inicio", "bloqueo" to "Bloqueo", "ambos" to "Ambos").forEach { (id, n) ->
                    Boton(n, activo = id == "ambos") {
                        estado = "Descargando…"; elegido = null
                        alcance.launch { estado = try { Fondo.poner(ctx, e, id); "Listo: fondo puesto" } catch (_: Exception) { "No se pudo poner el fondo" } }
                    }
                }
            }
        }
        LazyVerticalGrid(GridCells.Fixed(3), Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(resultados, key = { it.id }) { r ->
                Box(Modifier.aspectRatio(0.56f).clip(RoundedCornerShape(14.dp)).background(MaterialTheme.colorScheme.surfaceContainerHighest).clickable { elegido = r }) {
                    minis.value[r.id]?.let { Image(it, null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop) }
                }
            }
        }
    }
}

/** Qué módulos de la colección de Linux existen en la capa de Android. */
val COMPATIBILIDAD = listOf(
    Triple("Apariencia y Ajustes", "sí", "Colores del fondo (Material You) o rosa, misma transparencia, vidrio difuminado, modos normal/optimizado"),
    Triple("Menú de apps (Windows 11)", "sí", "Buscador, ancladas, todas de la A a la Z; mantener presionado para anclar"),
    Triple("Mascota", "sí", "Arañita o ajolote, igual que en Linux; misma física (hilo elástico); la inclinación solo está en Android. Se asoma a chismosear, también sobre otras apps (con «Atajos» activo). Casa con cuidados, comida, juegos y adornos, la misma en la laptop por wifi (sin pendientes ni hábitos). Todo: foco, pendientes, recordatorios, rachas, orden de Descargas, estilo; dictado por voz"),
    Triple("Multimedia y letras", "sí", "Controla cualquier app de música; letra sincronizada de lrclib"),
    Triple("Sistema", "parcial", "Página a la izquierda de inicio: CPU, GPU, RAM, batería, salida, red, espacio y apps. Android no deja ver el uso de CPU ni los procesos internos"),
    Triple("Dock de la derecha", "sí", "Anillos y herramientas que eliges y ordenas. Solo se ve en el inicio, no encima de las apps"),
    Triple("Multitarea", "parcial", "Pestaña en la orilla para cambiar o dividir desde cualquier app, recientes en tarjetas y parejas en pantalla dividida. Sin root no se pueden cambiar los recientes del sistema ni cerrar otras apps"),
    Triple("Fondos (Wallhaven)", "sí", "Versión sencilla: buscar y poner en inicio/bloqueo"),
    Triple("Noticias", "sí", "Mismas fuentes; panel y widget. Mantén presionado un hueco del inicio → Noticias, o ponla en el dock de la derecha"),
    Triple("Música (app con video)", "pendiente", "Compatible a medias: en Android no hay yt-dlp; falta decidir cómo"),
    Triple("Spotify (fila y playlists)", "sí", "En Música → Spotify, con el mismo Client ID que en Linux. Sin Premium las canciones se abren en la app de Spotify"),
    Triple("Fotos (widget)", "parcial", "Eliges las fotos del celular; Google Drive no se pasó"),
    Triple("Ola (cava)", "parcial", "En la isla y en Música (Ajustes → Música). Hay celulares que no dan el sonido a otras apps"),
    Triple("Fondos animados", "sí", "Los cuatro de Linux; siguen al dedo. Los de video no se pasaron"),
    Triple("Ecualizador", "no", "Android no deja un ecualizador de todo el sistema sin root"),
    Triple("Terminal", "no", "Usa Termux"),
    Triple("Kali (seguridad)", "parcial", "Ajustes → Kali: pasos y comandos para Termux. Android no deja que se instale solo; sin root no hay modo monitor, inyección ni ataques USB"),
    Triple("Ventanas y botones de ventana", "no", "En Android las apps van a pantalla completa"),
    Triple("Tareas (administrador)", "parcial", "Apps usadas hoy en la página Sistema; al tocar una se abre su pantalla para detenerla"),
    Triple("Actualizaciones de la colección", "sí", "Igual que en Linux y Windows. No se puede volver a una versión anterior (Android no lo permite) y la marca puede pedir que confirmes"),
    Triple("Actualizador del sistema", "no", "Android no deja tocar el sistema sin root"),
    Triple("PozolPhone", "no", "Es para controlar el celular desde la laptop"),
    Triple("Luna (asistente)", "no", "Corre en la ZBook; lo que la mascota no entiende se anota como pendiente"),
)

/** Ajustes de la capa (ajustes/qml + comun/Secciones.qml): secciones plegables. */
@Composable
fun PanelAjustes(alInicio: () -> Unit, alFondos: () -> Unit) {
    val ctx = LocalContext.current
    val pedirNotis = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {}
    var refresco by remember { mutableStateOf(0) }
    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Seccion("Apariencia", Icons.Rounded.ColorLens, true) {
            Etiqueta("Colores")
            Opciones(listOf("fondo" to "Del fondo", "rosa" to "Rosa", "propio" to "Propio"), Ajustes.origenColor) { Ajustes.origenColor = it }
            if (Ajustes.origenColor == "propio") Deslizador("Tono", Ajustes.tonoPropio, 0f..359f, "${Ajustes.tonoPropio.toInt()}°") { Ajustes.tonoPropio = it }
            if (Ajustes.origenColor == "fondo" && Build.VERSION.SDK_INT < 31) Text("Android 11 o menor: se toma el tono principal del fondo.", fontSize = 12.sp)
            Etiqueta("Esquema")
            Opciones(listOf("auto" to "Auto", "claro" to "Claro", "oscuro" to "Oscuro"), Ajustes.esquema) { Ajustes.esquema = it }
            Deslizador("Transparencia", 1 - Ajustes.opacidad, 0f..0.9f, "${((1 - Ajustes.opacidad) * 100).toInt()} %") { Ajustes.opacidad = 1 - it }
            Etiqueta("Modo")
            Opciones(listOf("normal" to "Normal", "optimizado" to "Optimizado"), Ajustes.modo) { Ajustes.modo = it }
            Text(if (Ajustes.optimizado) "Sin desenfoque y con menos animación: para celulares modestos o para ahorrar batería."
                else "Vidrio difuminado sobre el fondo y animaciones completas.", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            if (!Ajustes.optimizado) Deslizador("Desenfoque", Ajustes.desenfoque, 8f..60f, "${Ajustes.desenfoque.toInt()}") { Ajustes.desenfoque = it }
            Interruptor("Ocultar la barra de Android", Ajustes.ocultarBarraAndroid, "Deja solo la isla; la hora pasa a la pantalla de inicio") { Ajustes.ocultarBarraAndroid = it }
            Interruptor("Reloj de 24 horas", Ajustes.formato24) { Ajustes.formato24 = it }
            Boton("Fondos de Wallhaven", Icons.Rounded.Image, onClick = alFondos)
        }
        Seccion("Pantalla de inicio", Icons.Rounded.Home) {
            Interruptor("Agregar las apps nuevas al inicio", Ajustes.nuevasEnInicio, "Al instalar una app, su icono se pone solo en el primer lugar libre") { Ajustes.nuevasEnInicio = it }
        }
        Seccion("Mascota", Icons.Rounded.Pets) { EstiloAxo() }
        Seccion("Dock de la derecha", Icons.Rounded.Tune) {
            Interruptor("Multitarea desde cualquier app", Ajustes.orilla, if (Atajos.vivo == null) "Falta activar «Atajos» en Permisos" else "Jala la pestaña de la orilla derecha; hacia arriba o abajo la mueves") { Ajustes.orilla = it; Atajos.vivo?.orilla?.acomodar() }
            Interruptor("Mostrar el dock", Ajustes.lateralVer, "Se cambia y ordena con su botón de ajustes") { Ajustes.lateralVer = it }
        }
        Seccion("Música", Icons.Rounded.MusicNote) {
            val pedirMic = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { Ajustes.olaReal = it; if (!it) Escritorio.avisar("Sin ese permiso la ola no puede ver el sonido") }
            Interruptor("Ola con lo que suena", Ajustes.olaReal && Ola.puede(ctx), "En la isla y en Música. Android pide el permiso del micrófono para dar el sonido del celular; el micrófono no se usa") {
                if (it && !Eco.permitido(ctx)) pedirMic.launch(Manifest.permission.RECORD_AUDIO) else Ajustes.olaReal = it }
            if (Ola.falla.isNotEmpty()) Text(Ola.falla, fontSize = 12.sp)
            LaunchedEffect(Unit) { Spotify.iniciar(ctx) }
            if (Spotify.sesion) Row(verticalAlignment = Alignment.CenterVertically) { Text("Spotify: ${Spotify.nombre}" + if (Spotify.premium) " (Premium)" else " (sin Premium)", Modifier.weight(1f), fontSize = 13.sp); Boton("Desconectar") { Spotify.salir(ctx) } }
            else Text("Spotify se conecta desde Música → Spotify.", fontSize = 12.sp)
        }
        Seccion("Kali", Icons.Rounded.Security) { AjustesKali() }
        Seccion("Actualizaciones", Icons.Rounded.SystemUpdate) { AjustesNovedades() }
        Seccion("Permisos", Icons.Rounded.CheckCircle) {
            @Suppress("UNUSED_VARIABLE") val r = refresco
            val notis = Build.VERSION.SDK_INT < 33 || ctx.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == android.content.pm.PackageManager.PERMISSION_GRANTED
            val alarmas = Build.VERSION.SDK_INT < 31 || ctx.getSystemService(AlarmManager::class.java).canScheduleExactAlarms()
            Permiso("Notificaciones (avisos de ${Ajustes.nombre})", notis) { if (Build.VERSION.SDK_INT >= 33) pedirNotis.launch(Manifest.permission.POST_NOTIFICATIONS) }
            Permiso("Alarmas exactas (avisar justo a tiempo)", alarmas) {
                if (Build.VERSION.SDK_INT >= 31) ctx.startActivity(Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.parse("package:${ctx.packageName}")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            }
            Permiso("Acceso a notificaciones (música y sorpresas)", Musica.permitido(ctx)) {
                ctx.startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            }
            Permiso("Todos los archivos (Orden de Descargas y vidrio con tu fondo)", Orden.permitido(ctx)) { Orden.pedirPermiso(ctx) }
            Permiso("Datos de uso (tiempo por app en Sistema)", Sistema.usoPermitido(ctx)) { irA(ctx, Settings.ACTION_USAGE_ACCESS_SETTINGS) }
            Permiso("Atajos de multitarea (recientes del sistema, dividir, bloquear, captura)", Atajos.vivo != null) { irA(ctx, Settings.ACTION_ACCESSIBILITY_SETTINGS) }
            if (Atajos.vivo == null && Build.VERSION.SDK_INT >= 33) Text("Si Android dice «ajuste restringido»: abre la información de la Capa, toca ⋮ y elige «Permitir ajustes restringidos».", fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Permiso("Pantalla de inicio predeterminada", esInicio(ctx), alInicio)
            Boton("Revisar otra vez", onClick = { refresco++ })
        }
        Seccion("Qué hay de Linux en Android", Icons.Rounded.Info) {
            COMPATIBILIDAD.forEach { (modulo, estado, nota) ->
                Row(verticalAlignment = Alignment.Top) {
                    Icon(when (estado) { "sí" -> Icons.Rounded.CheckCircle; "no" -> Icons.Rounded.Block; else -> Icons.Rounded.Schedule }, estado,
                        Modifier.size(20.dp).padding(top = 2.dp), tint = when (estado) { "sí" -> MaterialTheme.colorScheme.primary; "no" -> MaterialTheme.colorScheme.error
                            else -> MaterialTheme.colorScheme.tertiary })
                    Spacer(Modifier.width(8.dp))
                    Column { Text(modulo + if (estado == "parcial") " (parcial)" else "", fontSize = 14.sp, fontWeight = FontWeight.Medium)
                        Text(nota, fontSize = 12.sp, color = MaterialTheme.colorScheme.onSurfaceVariant) }
                }
            }
            Text("Versión ${ctx.packageManager.getPackageInfo(ctx.packageName, 0).versionName}", fontSize = 12.sp)
        }
    }
}

@Composable
private fun Permiso(texto: String, ok: Boolean, pedir: () -> Unit) = Row(verticalAlignment = Alignment.CenterVertically) {
    Icon(if (ok) Icons.Rounded.CheckCircle else Icons.Rounded.Block, null, Modifier.size(20.dp),
        tint = if (ok) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.error)
    Spacer(Modifier.width(8.dp))
    Text(texto, Modifier.weight(1f), fontSize = 13.sp)
    if (!ok) Boton("Dar", onClick = pedir)
}

fun esInicio(ctx: android.content.Context): Boolean {
    val i = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)
    return ctx.packageManager.resolveActivity(i, 0)?.activityInfo?.packageName == ctx.packageName
}

@Suppress("unused") private val sinUsar: ImageVector = Icons.Rounded.Pets

/** Actualizaciones de la Capa: a mano (de fábrica), avisar o automáticas; buscar e instalar (Novedades.kt). */
@Composable
private fun AjustesNovedades() {
    val ctx = LocalContext.current
    var e by remember { mutableStateOf(Novedades.estado(ctx)) }
    var modo by remember { mutableStateOf(Novedades.modo(ctx)) }
    var permiso by remember { mutableStateOf(ctx.packageManager.canRequestPackageInstalls()) }
    LaunchedEffect(Unit) { while (true) { kotlinx.coroutines.delay(1000); e = Novedades.estado(ctx); permiso = ctx.packageManager.canRequestPackageInstalls() } }
    val hay = Novedades.hay(ctx, e)
    val gris = MaterialTheme.colorScheme.onSurfaceVariant
    Opciones(listOf("apagado" to "A mano", "avisar" to "Avisar", "auto" to "Automáticas"), modo) { modo = it; Novedades.ponerModo(ctx, it) }
    Permiso("Permitir que la Capa se actualice", permiso) {
        ctx.startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:${ctx.packageName}")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }
    val revisado = e.optLong("revisado")
    Text(if (hay) "Hay una versión nueva: ${e.optString("version")}" else if (revisado > 0) "Estás al día (${Novedades.instalada(ctx).second})" else "Todavía no se ha buscado",
        fontWeight = FontWeight.Medium, color = if (hay) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurface)
    if (revisado > 0) Text("Revisado: " + java.text.SimpleDateFormat("d MMM, HH:mm", java.util.Locale("es", "MX")).format(java.util.Date(revisado)), fontSize = 12.sp, color = gris)
    e.optString("situacion").takeIf { it.isNotEmpty() }?.let { Text(it, fontSize = 13.sp) }
    val notas = e.optJSONArray("notas")
    if (notas != null && notas.length() > 0) Text((if (hay) "" else "Lo último que cambió:\n") + (0 until notas.length()).joinToString("\n") { "• " + notas.getString(it) }, fontSize = 12.sp, color = gris)
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        if (hay && permiso) Boton("Instalar", activo = true) { Novedades.pedir(ctx, "aplicar") }
        Boton("Buscar ahora") { Novedades.pedir(ctx, "buscar") }
    }
    Text((if (modo == "auto") "Se bajan solo con wifi y se instalan con la pantalla apagada. " else "") + "Tus ajustes y la mascota se conservan.", fontSize = 12.sp, color = gris)
}
