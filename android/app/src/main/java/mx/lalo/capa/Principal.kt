package mx.lalo.capa

import android.app.WallpaperManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Build
import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectVerticalDragGestures
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.isImeVisible
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.wrapContentWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Apps
import androidx.compose.material.icons.rounded.BatteryChargingFull
import androidx.compose.material.icons.rounded.BatteryStd
import androidx.compose.material.icons.rounded.MusicNote
import androidx.compose.material.icons.rounded.Settings
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.RectangleShape
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import java.time.LocalDateTime

class Principal : ComponentActivity() {
    private var abierto by mutableStateOf<String?>(null)
    private val receptores = mutableListOf<BroadcastReceiver>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Ajustes.iniciar(this); AxoDatos.iniciar(this); Sistema.iniciar(this); Alarmas.canal(this)
        enableEdgeToEdge()
        val dm = resources.displayMetrics
        Fondo.anchoPantalla = dm.widthPixels; Fondo.altoPantalla = dm.heightPixels
        escuchar(IntentFilter().apply { addAction(Intent.ACTION_PACKAGE_ADDED); addAction(Intent.ACTION_PACKAGE_REMOVED)
            addAction(Intent.ACTION_PACKAGE_CHANGED); addDataScheme("package") }) { lifecycleScope.launch { Apps.cargar(this@Principal) } }
        @Suppress("DEPRECATION")
        escuchar(IntentFilter(Intent.ACTION_WALLPAPER_CHANGED)) {
            // si el fondo se cambió fuera de la capa, se olvida la copia propia
            val p = getSharedPreferences("fondo", MODE_PRIVATE)
            val id = WallpaperManager.getInstance(this).getWallpaperId(WallpaperManager.FLAG_SYSTEM)
            if (p.getInt("id", -1) != id && System.currentTimeMillis() - p.getLong("puesto", 0) > 5000) Fondo.olvidarCopia(this)
            p.edit().putInt("id", id).apply()
            lifecycleScope.launch { Fondo.cargar(this@Principal); Fondo.version++ }
        }
        setContent { TemaCapa { Inicio() } }
        lifecycleScope.launch {
            snapshotFlow { Triple(abierto, Ajustes.optimizado, Ajustes.desenfoque) }.collect { (a, opt, r) -> desenfocar(if (a != null && !opt) r.toInt() else 0) }
        }
        lifecycleScope.launch { snapshotFlow { Ajustes.ocultarBarraAndroid }.collect { ocultarBarra(it) } }
        lifecycleScope.launch { snapshotFlow { Ajustes.desenfoque }.collect { Fondo.cargar(this@Principal) } }
        lifecycleScope.launch { snapshotFlow { Axo.panelAbierto }.collect { if (it && abierto != "axo") abierto = "axo" } }
        lifecycleScope.launch { snapshotFlow { abierto }.collect { Axo.panelAbierto = it == "axo"; Axo.escondido = it == "menu" } }
    }

    private fun escuchar(f: IntentFilter, alRecibir: () -> Unit) {
        val r = object : BroadcastReceiver() { override fun onReceive(c: Context, i: Intent) = alRecibir() }
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(r, f, RECEIVER_EXPORTED) else registerReceiver(r, f)
        receptores += r
    }

    override fun onDestroy() { receptores.forEach { unregisterReceiver(it) }; super.onDestroy() }

    override fun onResume() {
        super.onResume()
        AxoDatos.recargar(); Sistema.refrescar(this); Musica.iniciar(this)
        Alarmas.programar(this, AxoDatos.datos)
        lifecycleScope.launch { Apps.cargar(this@Principal) }
        lifecycleScope.launch { Fondo.cargar(this@Principal) }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        abierto = null          // botón de inicio estando en la capa: se cierra todo
    }

    /** Modo normal: lo que está detrás (el fondo) se difumina cuando hay un panel abierto (Android 12+). */
    private fun desenfocar(r: Int) {
        if (Build.VERSION.SDK_INT < 31) return
        if (r > 0) window.addFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND) else window.clearFlags(WindowManager.LayoutParams.FLAG_BLUR_BEHIND)
        window.attributes = window.attributes.apply { blurBehindRadius = r }
    }

    private fun ocultarBarra(si: Boolean) {
        val c = WindowCompat.getInsetsController(window, window.decorView)
        c.systemBarsBehavior = WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        if (si) c.hide(WindowInsetsCompat.Type.statusBars()) else c.show(WindowInsetsCompat.Type.statusBars())
    }

    @OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)
    @Composable
    private fun Inicio() {
        var dedo by remember { mutableStateOf<Offset?>(null) }
        val c = MaterialTheme.colorScheme
        LaunchedEffect(Unit) { while (true) { Axo.reloj = System.currentTimeMillis(); delay(1000) } }
        BackHandler(abierto != null) { abierto = null }
        val ancho = LocalConfiguration.current.screenWidthDp.dp

        Box(Modifier.fillMaxSize()
            // la posición del dedo (para que Axo te mire) sin quitarle el toque a nadie
            .pointerInput(Unit) { awaitPointerEventScope { while (true) {
                val e = awaitPointerEvent(PointerEventPass.Initial)
                val ch = e.changes.firstOrNull(); dedo = if (ch != null && ch.pressed) ch.position else null } } }
            .pointerInput(Unit) { detectVerticalDragGestures { _, dy -> if (dy < -18 && abierto == null) abierto = "menu" } }
            .pointerInput(Unit) { detectTapGestures { abierto = null } }) {

            // velo cuando hay algo abierto
            AnimatedVisibility(abierto != null, enter = fadeIn(), exit = fadeOut()) {
                Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = if (c.surface.aHsl()[2] < 0.5f) 0.30f else 0.18f))
                    .clickable(remember { MutableInteractionSource() }, null) { abierto = null })
            }

            Column(Modifier.fillMaxSize().imePadding()) {
                // Barra superior (vidrio de lado a lado, como la de end-4)
                Column(Modifier.fillMaxWidth().vidrio(RectangleShape, borde = false)) {
                    if (!Ajustes.ocultarBarraAndroid) Spacer(Modifier.windowInsetsPadding(WindowInsets.statusBars))
                    BarraSuperior()
                }
                // Lo que escurre de la barra
                Box(Modifier.fillMaxWidth().weight(1f)) {
                    if (Ajustes.mostrarAxo) AxoColgado(dedo) { abierto = "axo" }
                    val panel = abierto
                    androidx.compose.animation.AnimatedVisibility(visible = panel != null && panel != "menu", Modifier.align(when (panel) {
                        "sistema", "musica" -> Alignment.TopStart; "ajustes" -> Alignment.TopEnd; else -> Alignment.TopCenter }),
                        enter = expandVertically(tween(if (Ajustes.optimizado) 120 else 260), expandFrom = Alignment.Top) + fadeIn(),
                        exit = shrinkVertically(tween(180), shrinkTowards = Alignment.Top) + fadeOut()) {
                        val anchoPanel = when (panel) { "sistema", "musica" -> minOf(ancho, 440.dp); else -> minOf(ancho, 680.dp) }
                        Box(Modifier.width(anchoPanel).then(if (panel in listOf("axo", "ajustes", "fondos")) Modifier.fillMaxHeight(0.97f) else Modifier.heightIn(max = 760.dp))
                            .vidrio(FormaLiquida(), borde = false)
                            .padding(horizontal = 22.dp).padding(bottom = 6.dp)
                            .pointerInput(Unit) { detectTapGestures { } }) {     // tocar dentro no cierra
                            when (panel) {
                                "axo" -> PanelAxo()
                                "musica" -> PanelMusica()
                                "sistema" -> PanelSistema()
                                "ajustes" -> PanelAjustes { abierto = "fondos" }
                                "fondos" -> PanelFondos()
                            }
                        }
                    }
                }
                if (!WindowInsets.isImeVisible) Dock()
            }

            // Menú de inicio
            AnimatedVisibility(abierto == "menu", Modifier.align(Alignment.BottomCenter),
                enter = slideInVertically(tween(if (Ajustes.optimizado) 140 else 280)) { it / 2 } + fadeIn(),
                exit = slideOutVertically(tween(180)) { it / 3 } + fadeOut()) {
                BoxWithConstraints(Modifier.windowInsetsPadding(WindowInsets.navigationBars).padding(bottom = 82.dp).imePadding()) {
                    Box(Modifier.width(minOf(maxWidth - 20.dp, 560.dp)).height(minOf(maxHeight * 0.8f, 720.dp))
                        .vidrio(RoundedCornerShape(28.dp)).pointerInput(Unit) { detectTapGestures { } }) {
                        MenuApps({ abierto = null }) { abierto = "ajustes" }
                    }
                }
            }
        }
    }

    @Composable
    private fun BarraSuperior() {
        val c = MaterialTheme.colorScheme
        @Suppress("UNUSED_VARIABLE") val t = Axo.reloj
        val n = LocalDateTime.now()
        val dias = listOf("lun", "mar", "mié", "jue", "vie", "sáb", "dom")
        val hora = if (Ajustes.formato24) "%02d:%02d".format(n.hour, n.minute)
            else "%d:%02d %s".format((n.hour + 11) % 12 + 1, n.minute, if (n.hour < 12) "a. m." else "p. m.")
        Row(Modifier.fillMaxWidth().height(44.dp).padding(horizontal = 8.dp), verticalAlignment = Alignment.CenterVertically) {
            Pastilla(abierto == "sistema", { abierto = if (abierto == "sistema") null else "sistema" }) {
                Icon(if (Sistema.cargando) Icons.Rounded.BatteryChargingFull else Icons.Rounded.BatteryStd, null, Modifier.size(16.dp),
                    tint = if (Sistema.bateriaBaja) c.error else c.onSurface)
                Text("${Sistema.bateria}%", fontSize = 13.sp)
            }
            Spacer(Modifier.width(6.dp))
            Pastilla(abierto == "musica", { abierto = if (abierto == "musica") null else "musica" }, Modifier.weight(1f, fill = false).widthIn(max = 150.dp)) {
                Icon(Icons.Rounded.MusicNote, null, Modifier.size(16.dp), tint = if (Musica.sonando) c.primary else c.onSurface)
                if (Musica.titulo.isNotEmpty()) Text(Musica.titulo, fontSize = 13.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            Spacer(Modifier.weight(1f))
            Text("$hora • ${dias[n.dayOfWeek.value - 1]} %d/%02d".format(n.dayOfMonth, n.monthValue), Modifier.wrapContentWidth(),
                fontSize = 14.sp, fontWeight = FontWeight.Medium, color = c.onSurface)
            Spacer(Modifier.weight(1f))
            Pastilla(abierto == "ajustes", { abierto = if (abierto == "ajustes") null else "ajustes" }) {
                Icon(Icons.Rounded.Settings, "Ajustes", Modifier.size(18.dp))
            }
        }
    }

    @Composable
    private fun Pastilla(activa: Boolean, alTocar: () -> Unit, modifier: Modifier = Modifier, contenido: @Composable () -> Unit) {
        val c = MaterialTheme.colorScheme
        Row(modifier.clip(RoundedCornerShape(50)).background(if (activa) c.primaryContainer else c.surfaceContainerHighest.copy(alpha = 0.5f))
            .clickable(onClick = alTocar).padding(horizontal = 10.dp, vertical = 6.dp),
            verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) { contenido() }
    }

    /** Dock abajo: botón de inicio (abre el menú) y las primeras ancladas. */
    @Composable
    private fun Dock() {
        val c = MaterialTheme.colorScheme
        Box(Modifier.fillMaxWidth().windowInsetsPadding(WindowInsets.navigationBars).padding(10.dp), contentAlignment = Alignment.Center) {
            Row(Modifier.vidrio(RoundedCornerShape(26.dp)).padding(horizontal = 10.dp, vertical = 8.dp),
                horizontalArrangement = Arrangement.spacedBy(10.dp), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.size(48.dp).clip(RoundedCornerShape(16.dp)).background(if (abierto == "menu") c.primary else c.primaryContainer)
                    .clickable { abierto = if (abierto == "menu") null else "menu" }, contentAlignment = Alignment.Center) {
                    Icon(Icons.Rounded.Apps, "Menú de apps", tint = if (abierto == "menu") c.onPrimary else c.onPrimaryContainer)
                }
                Apps.ancladasOPorDefecto().take(4).forEach { a ->
                    Image(a.icono, a.nombre, Modifier.size(46.dp).clip(RoundedCornerShape(14.dp)).clickable { Apps.abrir(this@Principal, a) })
                }
            }
        }
    }
}
