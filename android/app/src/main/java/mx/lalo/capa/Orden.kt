package mx.lalo.capa

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.Settings
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

/** Orden de Descargas (igual que orden-ver/hacer/deshacer de mascota.py). Nunca borra: solo mueve, y deshacer regresa. */
object Orden {
    private val TIPOS = linkedMapOf(
        "Imágenes" to setOf("jpg", "jpeg", "png", "gif", "webp", "heic", "heif", "bmp", "svg", "tif", "tiff", "avif", "raw", "cr2", "nef", "ico"),
        "Documentos" to setOf("pdf", "doc", "docx", "odt", "rtf", "txt", "md", "epub", "pages", "tex"),
        "Hojas y presentaciones" to setOf("xls", "xlsx", "ods", "csv", "ppt", "pptx", "odp", "key", "numbers"),
        "Audio" to setOf("mp3", "flac", "wav", "ogg", "opus", "m4a", "aac", "wma", "mid", "midi"),
        "Video" to setOf("mp4", "mkv", "webm", "mov", "avi", "m4v", "wmv", "flv", "3gp"),
        "Comprimidos" to setOf("zip", "rar", "7z", "tar", "gz", "xz", "bz2", "zst", "tgz"),
        "Instaladores" to setOf("deb", "rpm", "appimage", "exe", "msi", "iso", "img", "apk", "xapk", "apks", "flatpakref", "run", "sh", "pkg"),
        "Código" to setOf("py", "js", "ts", "html", "css", "json", "qml", "lua", "c", "cpp", "h", "java", "rs", "go", "kt", "xml", "yml", "yaml", "toml"),
        "Fuentes" to setOf("ttf", "otf", "woff", "woff2"),
    )
    private val INCOMPLETOS = setOf("part", "crdownload", "download", "tmp", "partial", "pending")

    fun permitido(ctx: Context) = if (Build.VERSION.SDK_INT >= 30) Environment.isExternalStorageManager()
        else ctx.checkSelfPermission(android.Manifest.permission.WRITE_EXTERNAL_STORAGE) == android.content.pm.PackageManager.PERMISSION_GRANTED
    fun pedirPermiso(ctx: Context) {
        val i = if (Build.VERSION.SDK_INT >= 30) Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:${ctx.packageName}"))
        else Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:${ctx.packageName}"))
        ctx.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }

    fun carpeta(): File = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS)
    private fun log(ctx: Context) = File(ctx.filesDir, "orden-ultimo.json")

    fun tipoDe(f: File): String {
        val n = f.name.lowercase()
        if (listOf(".tar.gz", ".tar.xz", ".tar.zst", ".tar.bz2").any { n.endsWith(it) }) return "Comprimidos"
        val ext = f.extension.lowercase()
        return TIPOS.entries.firstOrNull { ext in it.value }?.key ?: "Otros"
    }

    fun sueltos(c: File = carpeta()): List<File> {
        val ahora = System.currentTimeMillis()
        return (c.listFiles() ?: emptyArray()).filter {
            it.isFile && !it.name.startsWith(".") && it.extension.lowercase() !in INCOMPLETOS && ahora - it.lastModified() >= 120_000
        }.sortedBy { it.name.lowercase() }
    }

    data class Grupo(val tipo: String, val cuantos: Int, val ejemplos: List<String>)
    data class Vista(val total: Int, val grupos: List<Grupo>, val ultimo: Int)

    fun ver(ctx: Context): Vista {
        val g = sueltos().groupBy { tipoDe(it) }.map { (k, v) -> Grupo(k, v.size, v.take(3).map { it.name }) }.sortedByDescending { it.cuantos }
        val ultimo = try { JSONObject(log(ctx).readText()).getJSONArray("movidos").length() } catch (_: Exception) { 0 }
        return Vista(g.sumOf { it.cuantos }, g, ultimo)
    }

    private fun libre(d: File): File {
        if (!d.exists()) return d
        var n = 2
        while (File(d.parentFile, "${d.nameWithoutExtension} ($n)${if (d.extension.isNotEmpty()) "." + d.extension else ""}").exists()) n++
        return File(d.parentFile, "${d.nameWithoutExtension} ($n)${if (d.extension.isNotEmpty()) "." + d.extension else ""}")
    }

    fun hacer(ctx: Context, nombre: String): Int {
        val raiz = File(carpeta(), "Ordenado por $nombre")
        val movidos = JSONArray()
        for (f in sueltos()) {
            val d = libre(File(File(raiz, tipoDe(f)), f.name))
            d.parentFile?.mkdirs()
            if (f.renameTo(d)) movidos.put(JSONArray().put(f.path).put(d.path))
        }
        if (movidos.length() > 0) log(ctx).writeText(JSONObject().put("cuando", System.currentTimeMillis() / 1000)
            .put("destino", raiz.path).put("movidos", movidos).toString(1))
        return movidos.length()
    }

    fun deshacer(ctx: Context): Int {
        val o = try { JSONObject(log(ctx).readText()) } catch (_: Exception) { return 0 }
        val m = o.getJSONArray("movidos"); val quedan = JSONArray(); var n = 0
        for (i in 0 until m.length()) {
            val par = m.getJSONArray(i); val orig = File(par.getString(0)); val dest = File(par.getString(1))
            if (dest.exists() && !orig.exists() && dest.renameTo(orig)) { n++; continue }
            if (dest.exists()) quedan.put(par)
        }
        val raiz = File(o.optString("destino"))
        raiz.listFiles()?.filter { it.isDirectory }?.forEach { it.delete() }   // delete() en carpeta solo funciona si está vacía
        raiz.delete()
        if (quedan.length() > 0) log(ctx).writeText(o.put("movidos", quedan).toString(1)) else log(ctx).delete()
        return n
    }
}
