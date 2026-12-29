package mx.lalo.capa

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.Crossfade
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.AddPhotoAlternate
import androidx.compose.material.icons.rounded.Photo
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

/** Widget de fotos (fotos/ de Linux): copias reducidas de las que eliges con el selector de Android (sin permiso para ver tu galería). */
object Fotos {
    var lista by mutableStateOf<List<File>>(emptyList())
    private fun carpeta(ctx: Context) = File(ctx.filesDir, "fotos").apply { mkdirs() }
    suspend fun leer(ctx: Context) { val l = withContext(Dispatchers.IO) { carpeta(ctx).listFiles { f -> f.extension == "jpg" }?.sortedBy { it.name } ?: emptyList() }; if (l != lista) lista = l }

    /** Decodifica ya reducida: una foto de 50 MP completa no cabe en memoria. */
    fun chica(b: ByteArray, ancho: Int): Bitmap? {
        val o = BitmapFactory.Options().apply { inJustDecodeBounds = true }; BitmapFactory.decodeByteArray(b, 0, b.size, o)
        if (o.outWidth <= 0) return null
        var s = 1; while (minOf(o.outWidth, o.outHeight) / (s * 2) >= ancho) s *= 2
        return BitmapFactory.decodeByteArray(b, 0, b.size, BitmapFactory.Options().apply { inSampleSize = s })
    }
    private fun derecha(b: Bitmap, bytes: ByteArray): Bitmap {
        val g = try { when (android.media.ExifInterface(bytes.inputStream()).getAttributeInt(android.media.ExifInterface.TAG_ORIENTATION, 1)) { 3 -> 180f; 6 -> 90f; 8 -> 270f; else -> 0f } } catch (_: Exception) { 0f }
        return if (g == 0f) b else Bitmap.createBitmap(b, 0, 0, b.width, b.height, android.graphics.Matrix().apply { postRotate(g) }, true)
    }
    /** Devuelve cuántas no se pudieron copiar. */
    suspend fun agregar(ctx: Context, uris: List<Uri>): Int {
        var malas = 0
        withContext(Dispatchers.IO) { uris.forEachIndexed { i, u -> try {
            val b = ctx.contentResolver.openInputStream(u)!!.use { it.readBytes() }
            val f = File(carpeta(ctx), "%d-%03d.jpg".format(System.currentTimeMillis(), i))
            f.outputStream().use { derecha(chica(b, 1000)!!, b).compress(Bitmap.CompressFormat.JPEG, 88, it) }
        } catch (_: Throwable) { malas++ } } }
        leer(ctx); return malas
    }
    suspend fun quitar(ctx: Context, f: File) { withContext(Dispatchers.IO) { f.delete() }; leer(ctx) }
    suspend fun abrir(f: File, ancho: Int): ImageBitmap? = withContext(Dispatchers.IO) { try { chica(f.readBytes(), ancho)?.asImageBitmap() } catch (_: Throwable) { null } }
}

@Composable
private fun Foto(f: File, ancho: Int, m: Modifier) {
    var i by remember(f) { mutableStateOf<ImageBitmap?>(null) }
    LaunchedEffect(f) { i = Fotos.abrir(f, ancho) }
    i?.let { Image(it, null, m, contentScale = ContentScale.Crop) }
}

@Composable
fun WidgetFotos() {
    val ctx = LocalContext.current; val c = MaterialTheme.colorScheme
    LaunchedEffect(Unit) { Fotos.leer(ctx) }
    val l = Fotos.lista
    if (l.isEmpty()) { Column(Modifier.fillMaxSize(), Arrangement.Center, Alignment.CenterHorizontally) { Icon(Icons.Rounded.AddPhotoAlternate, null, Modifier.size(34.dp), tint = c.primary); Text("Elige tus fotos", Modifier.padding(top = 6.dp), fontSize = 13.sp) }; return }
    // la foto depende de la hora: no hay nada corriendo entre un cambio y otro
    val k = ((Axo.reloj / 1000 / Ajustes.fotosCada.toLong().coerceAtLeast(5)) % l.size).toInt()
    if (Ajustes.optimizado) Foto(l[k], 600, Modifier.fillMaxSize())
    else Crossfade(l[k], animationSpec = tween(700), label = "foto") { Foto(it, 600, Modifier.fillMaxSize()) }
}

@Composable
fun PanelFotos() {
    val ctx = LocalContext.current; val c = MaterialTheme.colorScheme; val alcance = rememberCoroutineScope()
    var elegida by remember { mutableStateOf<File?>(null) }; var ocupado by remember { mutableStateOf(false) }
    val pedir = rememberLauncherForActivityResult(ActivityResultContracts.PickMultipleVisualMedia(50)) { u -> if (u.isNotEmpty()) alcance.launch { ocupado = true; val m = Fotos.agregar(ctx, u); ocupado = false
        if (m > 0) Escritorio.avisar(if (m == 1) "Una foto no se pudo copiar" else "$m fotos no se pudieron copiar") } }
    LaunchedEffect(Unit) { Fotos.leer(ctx) }
    Column(Modifier.fillMaxSize().padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Boton(if (ocupado) "Copiando…" else "Agregar fotos", Icons.Rounded.AddPhotoAlternate, true) { if (!ocupado) pedir.launch(PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly)) }
            if (!Escritorio.widgetPuesto("fotos")) Boton("Poner el widget", Icons.Rounded.Photo) { Escritorio.agregarWidget("fotos", 0) }
        }
        Etiqueta("Cambiar cada")
        Opciones(listOf("15" to "15 s", "60" to "1 min", "600" to "10 min", "3600" to "1 hora"), Ajustes.fotosCada) { Ajustes.fotosCada = it }
        elegida?.let { f -> Tarjeta(Modifier.fillMaxWidth()) { Text("¿Quitar esta foto del widget? La de tu galería no se toca.", fontSize = 14.sp); Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) { Boton("No", activo = true) { elegida = null }; Boton("Quitar") { elegida = null; alcance.launch { Fotos.quitar(ctx, f) } } } } }
        if (Fotos.lista.isEmpty()) Text("Se guardan copias más chicas dentro de la Capa; tus originales no se tocan.", fontSize = 13.sp, color = c.onSurfaceVariant)
        LazyVerticalGrid(GridCells.Fixed(3), Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) { items(Fotos.lista, key = { it.name }) { f ->
            Box(Modifier.aspectRatio(1f).clip(RoundedCornerShape(14.dp)).background(c.surfaceContainerHighest).clickable { elegida = f }) { Foto(f, 240, Modifier.fillMaxSize()) } } }
    }
}
