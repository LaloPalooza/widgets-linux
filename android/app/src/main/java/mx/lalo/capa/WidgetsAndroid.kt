package mx.lalo.capa

import android.appwidget.AppWidgetHost
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProviderInfo
import android.content.Context
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView

/** Widgets de cualquier app (clima, calendario, notas…) dentro del escritorio. */
object WidgetsAndroid {
    private var host: AppWidgetHost? = null
    fun host(ctx: Context) = host ?: AppWidgetHost(ctx.applicationContext, 1077).also { host = it }
    fun lista(ctx: Context): List<AppWidgetProviderInfo> = try { AppWidgetManager.getInstance(ctx).installedProviders } catch (_: Exception) { emptyList() }
    fun info(ctx: Context, id: Int): AppWidgetProviderInfo? = AppWidgetManager.getInstance(ctx).getAppWidgetInfo(id)

    /** Cuántas celdas pide el widget. */
    fun celdas(ctx: Context, i: AppWidgetProviderInfo): Pair<Int, Int> {
        val d = ctx.resources.displayMetrics.density
        return kotlin.math.ceil(i.minWidth / d / 74f).toInt().coerceIn(1, Rejilla.COLS) to kotlin.math.ceil(i.minHeight / d / 82f).toInt().coerceIn(1, Rejilla.FILAS)
    }
    fun borrar(ctx: Context, id: Int) = try { host(ctx).deleteAppWidgetId(id) } catch (_: Exception) { }
    /** Libera los que ya no están en el escritorio (se llama al arrancar, para que «Deshacer» funcione mientras tanto). */
    fun limpiar(ctx: Context) {
        val usados = Escritorio.estado.todas.filter { it.tipo == "android" }.mapNotNull { it.clave.toIntOrNull() }.toSet()
        try { host(ctx).appWidgetIds.filter { it !in usados }.forEach { borrar(ctx, it) } } catch (_: Exception) { }
    }
}

@Composable
fun VistaWidget(id: Int, anchoDp: Int, altoDp: Int, modifier: Modifier = Modifier) {
    val ctx = LocalContext.current
    val info = remember(id) { WidgetsAndroid.info(ctx, id) }
    if (info == null) { Text("Este widget ya no está disponible. Mantén presionado para quitarlo.", modifier, fontSize = 12.sp); return }
    AndroidView({ WidgetsAndroid.host(ctx).createView(it, id, info).apply { setAppWidget(id, info) } }, modifier.fillMaxSize()) { v ->
        @Suppress("DEPRECATION") v.updateAppWidgetSize(null, anchoDp, altoDp, anchoDp, altoDp)
    }
}
