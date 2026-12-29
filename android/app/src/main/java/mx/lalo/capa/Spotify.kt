package mx.lalo.capa

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.util.Base64
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.rounded.ArrowBack
import androidx.compose.material.icons.automirrored.rounded.PlaylistAdd
import androidx.compose.material.icons.automirrored.rounded.QueueMusic
import androidx.compose.material.icons.rounded.Favorite
import androidx.compose.material.icons.rounded.FavoriteBorder
import androidx.compose.material.icons.rounded.MusicNote
import androidx.compose.material.icons.rounded.PlayArrow
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.Shuffle
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.InetAddress
import java.net.ServerSocket
import java.net.URL
import java.net.URLEncoder
import java.security.MessageDigest
import java.security.SecureRandom

/**
 * Spotify (spotify/spotify.py): fila, playlists y búsqueda con la API web. Mismo permiso que en Linux (OAuth con PKCE, sin contraseña ni secreto) y el
 * mismo Client ID: el navegador del celular regresa a http://127.0.0.1:8767/callback, que atiende la Capa mientras autorizas.
 * El token vive en noBackupFilesDir: no sale en los respaldos de Google.
 */
object Spotify {
    class Error(val cod: String) : Exception(cod)
    data class Cancion(val uri: String, val titulo: String, val artista: String, val imagen: String, val ms: Long)
    data class Lista(val id: String, val uri: String, val nombre: String, val imagen: String, val total: Int)

    private val PRUEBA = BuildConfig.NOVEDADES.startsWith("http://")       // solo el APK de prueba (nunca el de dist/) habla con un Spotify simulado
    private val API = if (PRUEBA) "http://10.0.2.2:8125/v1" else "https://api.spotify.com/v1"
    private val CUENTAS = if (PRUEBA) "http://10.0.2.2:8125" else "https://accounts.spotify.com"
    private const val PUERTO = 8767
    private const val VUELTA = "http://127.0.0.1:$PUERTO/callback"
    private const val PERMISOS = "user-read-playback-state user-modify-playback-state user-read-currently-playing playlist-read-private playlist-read-collaborative user-library-read user-library-modify"
    const val GUSTA = "gusta"

    var sesion by mutableStateOf(false)
    var nombre by mutableStateOf("")
    var premium by mutableStateOf(false)
    var esperando by mutableStateOf(false)
    private val turno = Mutex()
    private fun archivo(ctx: Context) = File(ctx.noBackupFilesDir, "spotify.json")
    private fun leer(ctx: Context) = try { JSONObject(archivo(ctx).readText()) } catch (_: Exception) { null }
    fun iniciar(ctx: Context) { leer(ctx)?.let { sesion = it.has("refresh_token"); nombre = it.optString("nombre"); premium = it.optBoolean("premium") } }
    fun salir(ctx: Context) { archivo(ctx).delete(); sesion = false; nombre = ""; premium = false }

    fun mensaje(e: Throwable) = when ((e as? Error)?.cod) {
        "sin_sesion" -> "Conecta tu cuenta de Spotify"; "sin_dispositivo" -> "Abre Spotify un momento y vuelve a intentar"; "premium" -> "Eso requiere Spotify Premium"
        "no_existe" -> "Spotify no lo encontró"; "vacia" -> "No hay canciones"; null -> "Sin conexión con Spotify"; else -> e.cod }

    // ---------- red ----------
    private fun pedir(metodo: String, url: String, tipo: String, cuerpo: String?, llave: String?): Pair<Int, String> {
        val c = URL(url).openConnection() as HttpURLConnection
        try {
            c.requestMethod = metodo; c.connectTimeout = 12_000; c.readTimeout = 15_000; c.setRequestProperty("Content-Type", tipo)
            if (llave != null) c.setRequestProperty("Authorization", "Bearer $llave")
            if (cuerpo != null || metodo in listOf("PUT", "POST")) { c.doOutput = true; c.outputStream.use { it.write((cuerpo ?: "").toByteArray()) } }
            val n = c.responseCode
            return n to ((if (n < 400) c.inputStream else c.errorStream)?.use { it.readBytes().decodeToString() } ?: "")
        } finally { c.disconnect() }
    }
    private fun u(s: String) = URLEncoder.encode(s, "UTF-8")
    private fun formulario(vararg p: Pair<String, String>) = p.joinToString("&") { "${it.first}=${u(it.second)}" }
    private fun cuentas(ctx: Context, antes: JSONObject, vararg p: Pair<String, String>): JSONObject {
        val (n, t) = pedir("POST", "$CUENTAS/api/token", "application/x-www-form-urlencoded", formulario(*p), null)
        if (n in 400..401) { if (antes.has("refresh_token")) salirDe(ctx); throw Error("Spotify rechazó el permiso: vuelve a conectar") }
        if (n >= 400) throw Error("Spotify no responde ($n)")
        val o = JSONObject(t)
        return antes.put("access_token", o.getString("access_token")).put("refresh_token", o.optString("refresh_token").ifEmpty { antes.optString("refresh_token") })
            .put("expira", System.currentTimeMillis() + o.optLong("expires_in", 3600) * 1000).also { archivo(ctx).writeText(it.toString()) }
    }
    private fun salirDe(ctx: Context) { archivo(ctx).delete(); sesion = false }
    private suspend fun llave(ctx: Context): String = turno.withLock {
        val t = leer(ctx) ?: throw Error("sin_sesion")
        if (t.optLong("expira") - 60_000 > System.currentTimeMillis()) t.getString("access_token")
        else cuentas(ctx, t, "grant_type" to "refresh_token", "refresh_token" to t.getString("refresh_token"), "client_id" to t.getString("cid")).getString("access_token")
    }
    private suspend fun api(ctx: Context, metodo: String, ruta: String, cuerpo: JSONObject? = null, vararg q: Pair<String, String>): String = withContext(Dispatchers.IO) {
        val (n, t) = pedir(metodo, API + ruta + if (q.isEmpty()) "" else "?" + formulario(*q), "application/json", cuerpo?.toString(), llave(ctx))
        if (n < 400) return@withContext t
        val e = try { JSONObject(t).optJSONObject("error") } catch (_: Exception) { null }; val r = e?.optString("reason").orEmpty(); val m = e?.optString("message").orEmpty()
        throw Error(when { n == 404 && ("NO_ACTIVE_DEVICE" in r || "device" in m.lowercase()) -> "sin_dispositivo"; n == 403 && ("PREMIUM" in r || "premium" in m.lowercase()) -> "premium"
            n == 404 -> "no_existe"; n == 429 -> "Spotify pide esperar un momento"; else -> "Spotify: $n $m".trim() })
    }
    private suspend fun obj(ctx: Context, ruta: String, vararg q: Pair<String, String>) = api(ctx, "GET", ruta, null, *q).let { if (it.isBlank()) JSONObject() else JSONObject(it) }

    // ---------- formato ----------
    private fun JSONArray?.objetos() = if (this == null) emptyList() else (0 until length()).mapNotNull { optJSONObject(it) }
    private fun imagen(a: JSONArray?): String { val l = a.objetos().filter { it.optString("url").isNotEmpty() }.sortedBy { it.optInt("width") }; return (l.firstOrNull { it.optInt("width") >= 150 } ?: l.lastOrNull())?.optString("url").orEmpty() }
    /** Elementos de playlist: {"track": …} o {"item": …} (2026); la fila y la búsqueda dan la canción directa. */
    fun cancion(x: JSONObject?): Cancion? { val t = x?.optJSONObject("track") ?: x?.optJSONObject("item") ?: x ?: return null
        if (t.optString("uri").isEmpty()) return null
        val al = t.optJSONObject("album") ?: t.optJSONObject("show")
        return Cancion(t.getString("uri"), t.optString("name"), t.optJSONArray("artists").objetos().joinToString { it.optString("name") }.ifEmpty { al?.optString("publisher").orEmpty() },
            imagen(al?.optJSONArray("images") ?: t.optJSONArray("images")), t.optLong("duration_ms")) }
    fun lista(p: JSONObject) = Lista(p.getString("id"), p.optString("uri"), p.optString("name"), imagen(p.optJSONArray("images")), (p.optJSONObject("items") ?: p.optJSONObject("tracks"))?.optInt("total") ?: 0)

    // ---------- órdenes ----------
    suspend fun fila(ctx: Context) = obj(ctx, "/me/player/queue").let { o -> cancion(o.optJSONObject("currently_playing")) to o.optJSONArray("queue").objetos().mapNotNull(::cancion).distinctBy { it.uri } }
    suspend fun playlists(ctx: Context): List<Lista> {
        val r = mutableListOf<Lista>()
        try { r += Lista(GUSTA, GUSTA, "Tus me gusta", "", obj(ctx, "/me/tracks", "limit" to "1").optInt("total")) } catch (_: Error) { }
        var k = 0
        while (k < 200) { val d = obj(ctx, "/me/playlists", "limit" to "50", "offset" to "$k"); r += d.optJSONArray("items").objetos().map(::lista); if (d.isNull("next")) break; k += 50 }
        return r
    }
    suspend fun canciones(ctx: Context, id: String): List<Cancion> {
        if (id == GUSTA) return listOf("0", "50").flatMap { obj(ctx, "/me/tracks", "limit" to "50", "offset" to it).optJSONArray("items").objetos().mapNotNull(::cancion) }.distinctBy { it.uri }
        val d = try { obj(ctx, "/playlists/$id/items", "limit" to "100") } catch (e: Error) { if (e.cod != "no_existe") throw e; obj(ctx, "/playlists/$id/tracks", "limit" to "100") }
        return d.optJSONArray("items").objetos().mapNotNull(::cancion)
    }
    suspend fun buscar(ctx: Context, q: String): Pair<List<Cancion>, List<Lista>> { val d = obj(ctx, "/search", "q" to q, "type" to "track,playlist", "limit" to "10", "market" to "from_token")
        return d.optJSONObject("tracks")?.optJSONArray("items").objetos().mapNotNull(::cancion) to d.optJSONObject("playlists")?.optJSONArray("items").objetos().map(::lista) }
    /** Con Premium por la API; sin Premium, o si no hay dónde sonar, la app de Spotify la abre. Devuelve lo que hay que decir. */
    suspend fun tocar(ctx: Context, uri: String, contexto: String = "", todas: List<Cancion> = emptyList()): String {
        if (premium) try {
            val c = JSONObject()
            when { contexto == GUSTA || contexto.isEmpty() && todas.isNotEmpty() -> c.put("uris", JSONArray(todas.map { it.uri })).put("offset", JSONObject().put("uri", uri))
                contexto.isNotEmpty() -> { c.put("context_uri", contexto); if (uri.isNotEmpty()) c.put("offset", JSONObject().put("uri", uri)) }
                else -> c.put("uris", JSONArray(listOf(uri))) }
            api(ctx, "PUT", "/me/player/play", c); return ""
        } catch (e: Error) { if (e.cod !in listOf("sin_dispositivo", "premium")) throw e }
        val u = uri.ifEmpty { contexto }; if (u == GUSTA || u.isEmpty()) throw Error("vacia")
        return if (abrirApp(ctx, u)) "Se abrió en Spotify" else "Instala Spotify para escucharla"
    }
    private fun abrirApp(ctx: Context, uri: String) = try { ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(uri)).setPackage("com.spotify.music").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); true } catch (_: Exception) { false }
    suspend fun encolar(ctx: Context, uri: String) { api(ctx, "POST", "/me/player/queue", null, "uri" to uri) }
    suspend fun saltar(ctx: Context, n: Int) = repeat(n.coerceIn(0, 30)) { api(ctx, "POST", "/me/player/next"); delay(250) }
    suspend fun aleatorio(ctx: Context): Boolean { val si = !obj(ctx, "/me/player").optBoolean("shuffle_state"); api(ctx, "PUT", "/me/player/shuffle", null, "state" to "$si"); return si }
    private fun ids(uri: String) = uri.substringAfterLast(':')
    suspend fun leGusta(ctx: Context, uri: String) = JSONArray(try { api(ctx, "GET", "/me/library/contains", null, "uris" to uri) } catch (e: Error) { if (e.cod != "no_existe") throw e; api(ctx, "GET", "/me/tracks/contains", null, "ids" to ids(uri)) }).optBoolean(0)
    suspend fun meGusta(ctx: Context, uri: String, si: Boolean) { val m = if (si) "PUT" else "DELETE"
        try { api(ctx, m, "/me/library", null, "uris" to uri) } catch (e: Error) { if (e.cod != "no_existe") throw e; api(ctx, m, "/me/tracks", null, "ids" to ids(uri)) } }

    // ---------- conectar (PKCE) ----------
    fun azar(n: Int): String = Base64.encodeToString(ByteArray(n).also { SecureRandom().nextBytes(it) }, Base64.URL_SAFE or Base64.NO_PADDING or Base64.NO_WRAP)
    private var puerta: ServerSocket? = null
    fun cancelar() { try { puerta?.close() } catch (_: Exception) { }; esperando = false }
    suspend fun entrar(ctx: Context, cid: String) {
        cancelar(); val secreto = azar(64); val estado = azar(16)
        val reto = Base64.encodeToString(MessageDigest.getInstance("SHA-256").digest(secreto.toByteArray()), Base64.URL_SAFE or Base64.NO_PADDING or Base64.NO_WRAP)
        val s = withContext(Dispatchers.IO) { try { ServerSocket(PUERTO, 4, InetAddress.getByName("127.0.0.1")).apply { soTimeout = 300_000 } } catch (_: Exception) { throw Error("El puerto $PUERTO está ocupado por otra app") } }
        puerta = s; esperando = true
        try {
            abrirEnlace(ctx, "$CUENTAS/authorize?" + formulario("client_id" to cid, "response_type" to "code", "redirect_uri" to VUELTA, "scope" to PERMISOS, "code_challenge_method" to "S256", "code_challenge" to reto, "state" to estado))
            val codigo = withContext(Dispatchers.IO) { esperar(s, estado) }
            withContext(Dispatchers.IO) { cuentas(ctx, JSONObject().put("cid", cid), "grant_type" to "authorization_code", "code" to codigo, "redirect_uri" to VUELTA, "client_id" to cid, "code_verifier" to secreto) }
            val yo = obj(ctx, "/me"); nombre = yo.optString("display_name").ifEmpty { yo.optString("id") }; premium = yo.optString("product") == "premium"
            leer(ctx)?.put("nombre", nombre)?.put("premium", premium)?.let { archivo(ctx).writeText(it.toString()) }; sesion = true
        } finally { try { s.close() } catch (_: Exception) { }; if (puerta === s) { puerta = null; esperando = false } }
    }
    private fun esperar(s: ServerSocket, estado: String): String {
        while (true) {
            val k = try { s.accept() } catch (_: Exception) { throw Error("No se autorizó (tiempo agotado o cancelado)") }
            val r = k.use { try {
                it.soTimeout = 5000
                val ruta = it.getInputStream().bufferedReader().readLine().orEmpty().split(' ').getOrElse(1) { "" }; val d = Uri.parse("http://x$ruta")
                val vuelve = d.path == "/callback"; val ok = vuelve && d.getQueryParameter("state") == estado && !d.getQueryParameter("code").isNullOrEmpty()
                val html = "<meta charset=utf-8><meta name=viewport content='width=device-width'><body style='font:20px system-ui;text-align:center;margin-top:30vh'>" + (if (ok) "Listo. Presiona el botón de inicio para volver a la Capa." else "No se autorizó. Intenta de nuevo.")
                it.getOutputStream().write(((if (vuelve) "HTTP/1.1 200 OK" else "HTTP/1.1 404 Not Found") + "\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: ${html.toByteArray().size}\r\nConnection: close\r\n\r\n$html").toByteArray())
                if (!vuelve) null else if (ok) d.getQueryParameter("code") else ""
            } catch (_: java.io.IOException) { null } } ?: continue
            if (r.isEmpty()) throw Error("No se autorizó"); return r
        }
    }
}

@Composable
private fun Conectar() {
    val ctx = LocalContext.current; val alcance = rememberCoroutineScope(); var error by remember { mutableStateOf("") }
    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("Fila, playlists y búsqueda. Usa el mismo Client ID que en Linux: Ajustes → Spotify en la laptop, o developer.spotify.com/dashboard (Redirect URI: http://127.0.0.1:8767/callback).", fontSize = 13.sp, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Campo(Ajustes.spotifyId, { Ajustes.spotifyId = it.trim() }, "Client ID", Modifier.fillMaxWidth())
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Boton(if (Spotify.esperando) "Esperando que autorices…" else "Conectar", activo = true) { val id = Ajustes.spotifyId
                if (!Regex("[0-9a-zA-Z]{20,64}").matches(id)) error = "Ese Client ID no parece completo" else { error = ""; AxoAlcance.lanzar { try { Spotify.entrar(ctx.applicationContext, id) } catch (e: CancellationException) { throw e } catch (e: Exception) { error = Spotify.mensaje(e) } } } }
            if (Spotify.esperando) Boton("Cancelar") { Spotify.cancelar() }
            else Boton("Abrir la página") { abrirEnlace(ctx, "https://developer.spotify.com/dashboard") }
        }
        if (error.isNotEmpty()) Text(error, fontSize = 13.sp, color = MaterialTheme.colorScheme.error)
    }
}

/** Alcance que sigue vivo aunque el panel se cierre (al autorizar se va al navegador). */
object AxoAlcance { private val a = kotlinx.coroutines.CoroutineScope(kotlinx.coroutines.SupervisorJob() + Dispatchers.Main.immediate); fun lanzar(f: suspend () -> Unit): Job = a.launch { f() } }

@Composable
fun PestanaSpotify(modifier: Modifier = Modifier) {
    val ctx = LocalContext.current; val c = MaterialTheme.colorScheme; val alcance = rememberCoroutineScope()
    LaunchedEffect(Unit) { Spotify.iniciar(ctx) }
    if (!Spotify.sesion) { Conectar(); return }
    var ver by rememberSaveable { mutableStateOf("fila") }; var estado by remember { mutableStateOf("") }; var q by rememberSaveable { mutableStateOf("") }
    var actual by remember { mutableStateOf<Spotify.Cancion?>(null) }; var gusta by remember { mutableStateOf(false) }
    var canciones by remember { mutableStateOf<List<Spotify.Cancion>>(emptyList()) }; var listas by remember { mutableStateOf<List<Spotify.Lista>>(emptyList()) }; var abierta by remember { mutableStateOf<Spotify.Lista?>(null) }
    fun hacer(f: suspend () -> Unit) = alcance.launch { try { f() } catch (e: CancellationException) { throw e } catch (e: Exception) { estado = Spotify.mensaje(e) } }
    suspend fun leerFila() { val (a, f) = Spotify.fila(ctx); if (a?.uri != actual?.uri) { actual = a; gusta = a != null && try { Spotify.leGusta(ctx, a.uri) } catch (_: Spotify.Error) { false } }; canciones = f; estado = if (a == null && f.isEmpty()) "Nada en la fila. Pon algo en Spotify o elige una playlist." else "" }
    fun refrescar() = hacer { delay(900); if (ver == "fila") leerFila() }
    LaunchedEffect(ver, Musica.titulo) { if (ver == "fila") { try { delay(300); leerFila() } catch (e: CancellationException) { throw e } catch (e: Exception) { estado = Spotify.mensaje(e) } } }
    LaunchedEffect(ver) { abierta = null; estado = ""; if (ver != "fila") canciones = emptyList(); listas = emptyList(); if (ver == "listas") { estado = "Cargando…"; try { listas = Spotify.playlists(ctx); estado = "" } catch (e: CancellationException) { throw e } catch (e: Exception) { estado = Spotify.mensaje(e) } } }
    @Composable
    fun Fila(x: Spotify.Cancion, al: () -> Unit) = Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).clickable(onClick = al).padding(6.dp), verticalAlignment = Alignment.CenterVertically) {
        FotoRed(x.imagen, Icons.Rounded.MusicNote, Modifier.size(44.dp).clip(RoundedCornerShape(10.dp)), 150); Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) { Text(x.titulo, fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis); Text(x.artista, fontSize = 12.sp, color = c.onSurfaceVariant, maxLines = 1, overflow = TextOverflow.Ellipsis) }
        if (ver != "fila") BotonIcono(Icons.AutoMirrored.Rounded.PlaylistAdd, "Agregar a la fila", tinte = c.onSurfaceVariant) { hacer { Spotify.encolar(ctx, x.uri); estado = "En la fila: ${x.titulo}" } } }
    @Composable
    fun FilaLista(l: Spotify.Lista) = Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).clickable { hacer { abierta = l; estado = "Cargando…"; canciones = emptyList(); canciones = Spotify.canciones(ctx, l.id); estado = if (canciones.isEmpty()) "No hay canciones" else "" } }.padding(6.dp), verticalAlignment = Alignment.CenterVertically) {
        FotoRed(l.imagen, if (l.id == Spotify.GUSTA) Icons.Rounded.Favorite else Icons.AutoMirrored.Rounded.QueueMusic, Modifier.size(48.dp).clip(RoundedCornerShape(10.dp)), 150); Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) { Text(l.nombre, fontSize = 14.sp, maxLines = 1, overflow = TextOverflow.Ellipsis); if (l.total > 0) Text("${l.total} canciones", fontSize = 12.sp, color = c.onSurfaceVariant) } }
    Column(modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) { Box(Modifier.weight(1f)) { Opciones(listOf("fila" to "Fila", "listas" to "Playlists", "buscar" to "Buscar"), ver) { ver = it } }
            BotonIcono(Icons.Rounded.Shuffle, "Aleatorio") { hacer { estado = if (Spotify.aleatorio(ctx)) "Aleatorio encendido" else "Aleatorio apagado"; refrescar() } } }
        if (ver == "buscar") Campo(q, { q = it }, "Canción, artista o playlist", Modifier.fillMaxWidth(), alEnviar = { hacer { abierta = null; estado = "Buscando…"; val (a, b) = Spotify.buscar(ctx, q); canciones = a; listas = b; estado = if (a.isEmpty() && b.isEmpty()) "Sin resultados" else "" } }) { Box(Modifier.padding(10.dp)) { androidx.compose.material3.Icon(Icons.Rounded.Search, null) } }
        abierta?.let { l -> Row(verticalAlignment = Alignment.CenterVertically) { BotonIcono(Icons.AutoMirrored.Rounded.ArrowBack, "Volver") { abierta = null; canciones = emptyList(); estado = "" }
            Text(l.nombre, Modifier.weight(1f), fontSize = 16.sp, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            if (canciones.isNotEmpty()) BotonIcono(Icons.Rounded.PlayArrow, "Reproducir la lista", relleno = true) { hacer { estado = Spotify.tocar(ctx, canciones[0].uri, l.uri, canciones); refrescar() } } } }
        if (estado.isNotEmpty()) Text(estado, fontSize = 13.sp, color = c.onSurfaceVariant)
        LazyColumn(Modifier.fillMaxWidth().weight(1f, false)) {
            if (ver == "fila") actual?.let { a -> item(key = "actual") { Row(Modifier.clip(RoundedCornerShape(16.dp)).background(c.secondaryContainer.copy(alpha = 0.7f)), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.weight(1f)) { Fila(a) { } }; BotonIcono(if (gusta) Icons.Rounded.Favorite else Icons.Rounded.FavoriteBorder, if (gusta) "Quitar de me gusta" else "Me gusta", tinte = c.primary) { hacer { val s = !gusta; Spotify.meGusta(ctx, a.uri, s); gusta = s } } } } }
            if (ver != "fila" && abierta == null) items(listas, key = { "l" + it.id }) { FilaLista(it) }
            itemsIndexed(canciones, key = { i, x -> "$i${x.uri}" }) { i, x -> Fila(x) { hacer { if (ver == "fila") { if (Spotify.premium) Spotify.saltar(ctx, i + 1) else Spotify.tocar(ctx, x.uri) } else { val l = abierta; estado = Spotify.tocar(ctx, x.uri, l?.uri ?: "", if (l != null) canciones else emptyList()) }; refrescar() } } }
        }
    }
}
