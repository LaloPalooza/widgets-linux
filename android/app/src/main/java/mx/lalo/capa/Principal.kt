package mx.lalo.capa

import android.annotation.SuppressLint
import android.app.WallpaperManager
import android.app.role.RoleManager
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProviderInfo
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectVerticalDragGestures
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Home
import androidx.compose.material.icons.rounded.Search
import androidx.compose.material.icons.rounded.ViewCarousel
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.withTimeoutOrNull
import kotlin.random.Random
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.repeatOnLifecycle
import kotlinx.coroutines.launch

class Principal : ComponentActivity() {
    /** axo, musica, ajustes, fondos, widgets, menu, carpeta, editar, isla o nada */
    private var abierto by mutableStateOf<String?>(null)
    private var carpeta by mutableStateOf(0L)
    private var irPagina by mutableIntStateOf(-1)
    private var paginaActual by mutableIntStateOf(0)
    private var inicioPuesto by mutableStateOf(true)
    private val receptores = mutableListOf<BroadcastReceiver>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        Ajustes.iniciar(this); AxoDatos.iniciar(this); Sistema.iniciar(this); Escritorio.iniciar(this); WidgetsAndroid.limpiar(this); Alarmas.canal(this)
        enableEdgeToEdge()
        Fondo.medir(this)
        escuchar(IntentFilter().apply { addAction(Intent.ACTION_PACKAGE_ADDED); addAction(Intent.ACTION_PACKAGE_REMOVED)
            addAction(Intent.ACTION_PACKAGE_CHANGED); addDataScheme("package") }) { i ->
            // al actualizar una app no se quita de su lugar
            lifecycleScope.launch { Apps.cargar(this@Principal); if (!i.getBooleanExtra(Intent.EXTRA_REPLACING, false)) Escritorio.podar(this@Principal); Escritorio.recienInstaladas(this@Principal) } }
        @Suppress("DEPRECATION")
        escuchar(IntentFilter(Intent.ACTION_WALLPAPER_CHANGED)) {
            // si el fondo se cambió fuera de la capa, se olvida la copia propia
            val p = getSharedPreferences("fondo", MODE_PRIVATE)
            val id = WallpaperManager.getInstance(this).getWallpaperId(WallpaperManager.FLAG_SYSTEM)
            if (p.getInt("id", -1) != id && System.currentTimeMillis() - p.getLong("puesto", 0) > 5000) Fondo.olvidarCopia(this)
            p.edit().putInt("id", id).apply()
            lifecycleScope.launch { Fondo.cargar(this@Principal); Fondo.version++ }
        }
        if (savedInstanceState == null) intent.getStringExtra("abrir")?.takeIf { it in ABRIBLES }?.let { abierto = it }
        setContent { TemaCapa { Inicio() } }
        lifecycleScope.launch {
            snapshotFlow { Triple(abierto, Ajustes.optimizado, Ajustes.desenfoque) }.collect { (a, opt, r) -> desenfocar(if (a != null && a != "isla" && a != "editar" && !opt) r.toInt() else 0) }
        }
        lifecycleScope.launch { snapshotFlow { Ajustes.ocultarBarraAndroid }.collect { ocultarBarra(it) } }
        lifecycleScope.launch { snapshotFlow { Ajustes.desenfoque }.collect { Fondo.cargar(this@Principal) } }
        lifecycleScope.launch { snapshotFlow { Axo.panelAbierto }.collect { if (it && abierto != "axo") abierto = "axo" } }
        lifecycleScope.launch { snapshotFlow { abierto }.collect { Axo.panelAbierto = it == "axo" } }
    }

    private fun escuchar(f: IntentFilter, alRecibir: (Intent) -> Unit) {
        val r = object : BroadcastReceiver() { override fun onReceive(c: Context, i: Intent) = alRecibir(i) }
        if (Build.VERSION.SDK_INT >= 33) registerReceiver(r, f, RECEIVER_EXPORTED) else registerReceiver(r, f)
        receptores += r
    }

    override fun onDestroy() { receptores.forEach { unregisterReceiver(it) }; super.onDestroy() }

    override fun onPause() { super.onPause(); Orilla.inicioAlFrente = false; Atajos.vivo?.orilla?.let { it.acomodar(); it.salioDelInicio() } }
    override fun onResume() {
        super.onResume(); Orilla.inicioAlFrente = true; Atajos.vivo?.orilla?.let { it.cerrar(); it.acomodar() }
        inicioPuesto = esInicio(this)
        AxoDatos.recargar(); Cuidados.diaNuevo(); Enlace.pronto(800); Sistema.refrescar(this); Musica.iniciar(this)
        Alarmas.programar(this, AxoDatos.datos)
        lifecycleScope.launch { Apps.cargar(this@Principal); Escritorio.recienInstaladas(this@Principal) }
        lifecycleScope.launch { Fondo.cargar(this@Principal) }
    }

    private val ABRIBLES = listOf("ajustes", "fondos")          // desde una notificación
    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        irPagina = 1
        abierto = intent.getStringExtra("abrir").takeIf { it in ABRIBLES }          // botón de inicio estando en la capa: se cierra todo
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

    // ---------- widgets de otras apps ----------
    private var widgetPendiente = -1
    private val permisoWidget = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
        if (r.resultCode == RESULT_OK) configurarWidget() else { WidgetsAndroid.borrar(this, widgetPendiente); widgetPendiente = -1 }
    }
    private fun pedirWidget(i: AppWidgetProviderInfo) {
        try {
            val id = WidgetsAndroid.host(this).allocateAppWidgetId(); widgetPendiente = id
            if (AppWidgetManager.getInstance(this).bindAppWidgetIdIfAllowed(id, i.profile, i.provider, null)) configurarWidget()
            else permisoWidget.launch(Intent(AppWidgetManager.ACTION_APPWIDGET_BIND).putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id)
                .putExtra(AppWidgetManager.EXTRA_APPWIDGET_PROVIDER, i.provider).putExtra(AppWidgetManager.EXTRA_APPWIDGET_PROVIDER_PROFILE, i.profile))
        } catch (_: Exception) { Escritorio.avisar("Android no dejó agregar ese widget") }
    }
    private fun configurarWidget() {
        val i = WidgetsAndroid.info(this, widgetPendiente) ?: return
        if (i.configure != null) try { WidgetsAndroid.host(this).startAppWidgetConfigureActivityForResult(this, widgetPendiente, 0, 77, null); return } catch (_: Exception) { }
        ponerWidget()
    }
    private fun ponerWidget() {
        val i = WidgetsAndroid.info(this, widgetPendiente) ?: return
        val (w, h) = WidgetsAndroid.celdas(this, i)
        irPagina = 1 + Escritorio.agregarAndroid(widgetPendiente, w, h, i.loadLabel(packageManager), paginaActual.coerceAtLeast(0)); widgetPendiente = -1; abierto = null
    }
    @Deprecated("La configuración de widgets solo llega por aquí")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        @Suppress("DEPRECATION") super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == 77) { if (resultCode == RESULT_OK) ponerWidget() else { WidgetsAndroid.borrar(this, widgetPendiente); widgetPendiente = -1 } }
    }
    override fun onStart() { super.onStart(); try { WidgetsAndroid.host(this).startListening() } catch (_: Exception) { } }
    override fun onStop() { super.onStop(); try { WidgetsAndroid.host(this).stopListening() } catch (_: Exception) { } }

    // ---------- pantalla de inicio predeterminada ----------
    private var pedidoEn = 0L
    private val pedirRol = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        inicioPuesto = esInicio(this)
        // si el celular ni siquiera mostró la pregunta, se abre su pantalla de ajustes
        if (!inicioPuesto && System.currentTimeMillis() - pedidoEn < 700) irA(this, Settings.ACTION_HOME_SETTINGS)
    }
    private fun ponerDeInicio() {
        if (Build.VERSION.SDK_INT >= 29) {
            val rm = getSystemService(RoleManager::class.java)
            if (rm.isRoleAvailable(RoleManager.ROLE_HOME) && !rm.isRoleHeld(RoleManager.ROLE_HOME)) {
                pedidoEn = System.currentTimeMillis(); pedirRol.launch(rm.createRequestRoleIntent(RoleManager.ROLE_HOME)); return }
        }
        irA(this, Settings.ACTION_HOME_SETTINGS)
    }

    @SuppressLint("WrongConstant", "PrivateApi")
    private fun bajarNotificaciones() { try { Class.forName("android.app.StatusBarManager").getMethod("expandNotificationsPanel").invoke(getSystemService("statusbar")) } catch (_: Exception) { } }

    @OptIn(ExperimentalLayoutApi::class)
    @Composable
    private fun Inicio() {
        var dedo by remember { mutableStateOf<Offset?>(null) }
        val c = MaterialTheme.colorScheme; val d = LocalDensity.current
        val pager = rememberPagerState(1) { 1 + Escritorio.estado.paginas.size }
        val st = remember(pager) { EstadoInicio(pager) }
        val haptico = LocalHapticFeedback.current
        LaunchedEffect(Unit) { while (true) { Axo.reloj = System.currentTimeMillis(); delay(1000) } }
        LaunchedEffect(Apps.lista) { Escritorio.primeraVez() }
        LaunchedEffect(irPagina) { if (irPagina >= 0) { delay(50); pager.animateScrollToPage(irPagina.coerceAtMost(pager.pageCount - 1)); irPagina = -1 } }
        LaunchedEffect(pager.currentPage) { paginaActual = pager.currentPage - 1 }
        val enSistema = pager.currentPage == 0
        LaunchedEffect(enSistema, abierto) { Axo.escondido = enSistema || abierto !in listOf(null, "axo", "isla", "editar") }
        // a veces, en vez de colgar, se sube y se asoma por las orillas
        val libre = abierto == null && !enSistema && !st.acomodar && st.arrastre == null && st.menuDe == null
        val libreAhora by rememberUpdatedState(libre)
        suspend fun chismear() { if (!libreAhora) return; try { Axo.deChisme = true; delay(450)
            var antes: Borde? = null
            for (n in 0 until Random.nextInt(1, 4)) { if (!libreAhora || !Axo.deChisme) break
                val b = (if (Ajustes.lateralVer) listOf(Borde.IZQ, Borde.ABAJO) else Borde.entries).filter { it != antes }.random(); antes = b
                Axo.asomo = b; snapshotFlow { Axo.asomo }.first { it == null }; delay(500L + Random.nextLong(1300)) }
        } finally { Axo.asomo = null; Axo.deChisme = false } }
        LaunchedEffect(libre) { if (!libre) { Axo.asomo = null; Axo.deChisme = false } }
        LaunchedEffect(Ajustes.chisme) { if (Ajustes.chisme != "nunca") repeatOnLifecycle(Lifecycle.State.RESUMED) {
            // al llegar al inicio, a veces ya anda de chismosa
            var ms = if (Random.nextFloat() < 0.15f) 1500L else Chisme.espera() ?: return@repeatOnLifecycle
            while (true) { withTimeoutOrNull(ms) { snapshotFlow { Axo.pedido && libreAhora }.first { it } }
                if (Axo.pedido || Chisme.motivo(this@Principal) == null) { if (libreAhora) Axo.pedido = false; chismear() }
                ms = Chisme.espera() ?: break } } }
        // atrás: cierra lo abierto o vuelve a la primera página (inicio nunca se cierra)
        BackHandler { when { st.menuDe != null -> st.menuDe = null; st.acomodar -> st.acomodar = false; abierto != null -> abierto = null; else -> irPagina = 1 } }

        val visibles = Escritorio.estado.paginas.getOrNull(pager.currentPage - 1).orEmpty().filter { it.tipo == "widget" }.map { it.clave }
        Muestreo(enSistema || abierto == "isla" || visibles.any { it.startsWith("sis:") }, enSistema || "sis:procesos" in visibles)

        // el dock de la derecha no necesita datos al segundo
        val verLateral = Ajustes.lateralVer && !enSistema && !st.acomodar
        LaunchedEffect(verLateral) { if (verLateral) while (true) { Sistema.muestrear(this@Principal, false); delay(if (Ajustes.optimizado) 20_000 else 10_000) } }
        LaunchedEffect(abierto, enSistema) { if (!Lateral.fija || enSistema) Lateral.abierta = "" }
        // subir y mantener el dedo quieto: recientes (soltar antes deja el menú de apps)
        var subiendo by remember { mutableStateOf(false) }
        LaunchedEffect(subiendo) { if (subiendo) { var antes = dedo; var quieto = 0
            while (dedo != null && abierto == "menu") { delay(60); val p = dedo ?: break; quieto = if (antes != null && (p - antes!!).getDistance() < 10f) quieto + 1 else 0; antes = p
                if (quieto >= 6) { haptico.performHapticFeedback(HapticFeedbackType.LongPress); abierto = "recientes" } }
            subiendo = false } }

        val barra = maxOf(with(d) { WindowInsets.statusBarsIgnoringVisibility.getTop(d).toDp() }, 22.dp)
        val anchoCamara = remember { if (Build.VERSION.SDK_INT >= 28) window.decorView.rootWindowInsets?.displayCutout?.boundingRects?.firstOrNull { it.top == 0 || it.top < 60 }?.width() ?: 0 else 0 }.let { with(d) { it.toDp() } }
        val altoAxo = if (Ajustes.mostrarAxo) Ajustes.hilo.dp + 92.dp * Ajustes.tamano * (104f / 120f) else 56.dp
        val franja = altoAxo.coerceIn(56.dp, 190.dp) + 6.dp
        val tapado = abierto in listOf("axo", "musica", "ajustes", "fondos", "noticias", "fotos", "menu", "carpeta", "widgets", "recientes", "lateral") && st.base == null
        val fondoInicio by animateFloatAsState(if (tapado) 0f else 1f, tween(if (Ajustes.optimizado) 100 else 220), label = "f")
        fun abrirCarpeta(id: Long) { carpeta = id; abierto = "carpeta" }
        fun abrir(q: String) { if (q == "sistema") { abierto = null; irPagina = 0 } else abierto = q }

        Box(Modifier.fillMaxSize()
            // la posición del dedo (para que Axo te mire) sin quitarle el toque a nadie
            .pointerInput(Unit) { awaitPointerEventScope { while (true) {
                val e = awaitPointerEvent(PointerEventPass.Initial)
                val ch = e.changes.firstOrNull(); dedo = if (ch != null && ch.pressed) ch.position else null } } }
            .gestosDeInicio(st, { abierto == null && st.menuDe == null }, { haptico.performHapticFeedback(HapticFeedbackType.LongPress) }) { abierto = "editar" }
            // deslizar: arriba = todas las apps, abajo = notificaciones
            .pointerInput(Unit) {
                var suma = 0f
                detectVerticalDragGestures(onDragStart = { suma = 0f }) { _, dy ->
                    val antes = suma; suma += dy; val umbral = 48.dp.toPx()
                    if (abierto == null && pager.currentPage > 0 && !st.acomodar) { if (suma < -umbral && antes >= -umbral) { abierto = "menu"; subiendo = true } else if (suma > umbral && antes <= umbral) bajarNotificaciones() }
                }
            }) {

            // ---------- escritorio ----------
            Column(Modifier.fillMaxSize().graphicsLayer { alpha = fondoInicio; val e = 0.94f + 0.06f * fondoInicio; scaleX = e; scaleY = e }) {
                Spacer(Modifier.height(barra + 4.dp))
                Box(Modifier.fillMaxWidth().weight(1f)) {
                    val lejos = (pager.currentPage + pager.currentPageOffsetFraction).coerceIn(0f, 1f)
                    if (lejos > 0.02f && st.arrastre == null && !st.acomodar) Franja(Modifier.height(franja).graphicsLayer { alpha = lejos }, if (Ajustes.mostrarAxo) 100.dp * Ajustes.tamano else 12.dp) { abierto = "axo" }
                    Paginas(st, franja, if (verLateral) 50.dp else 0.dp, abierto == null, ::abrirCarpeta, ::abrir, Modifier.fillMaxSize())
                }
                if (!inicioPuesto) Row(Modifier.align(Alignment.CenterHorizontally).padding(top = 6.dp).clip(RoundedCornerShape(50)).background(c.primary).clickable { ponerDeInicio() }.padding(horizontal = 18.dp, vertical = 9.dp), verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Rounded.Home, null, Modifier.size(18.dp), tint = c.onPrimary); Spacer(Modifier.width(8.dp)); Text("Usar como pantalla de inicio", color = c.onPrimary, fontSize = 14.sp, fontWeight = FontWeight.Medium) }
                Box(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 3.dp), contentAlignment = Alignment.Center) {
                    Puntos(st) { irPagina = it }
                    Redondo(Icons.Rounded.Search, "Buscar apps", Modifier.align(Alignment.CenterStart)) { abierto = "menu" }
                    Redondo(Icons.Rounded.ViewCarousel, "Recientes", Modifier.align(Alignment.CenterEnd)) { abierto = "recientes" }
                }
                // detrás del dock: no ocupa lugar, sale hacia arriba
                Box(Modifier.align(Alignment.CenterHorizontally).height(0.dp).wrapContentHeight(Alignment.Bottom, unbounded = true)) {
                    if (Axo.asomo == Borde.ABAJO) { val x = remember { (Random.nextInt(-70, 71)).dp }; Box(Modifier.offset(x)) { Asomado(Borde.ABAJO) { Axo.asomo = null } } } }
                Dock(st, ::abrirCarpeta, ::abrir)
                Spacer(Modifier.windowInsetsPadding(WindowInsets.navigationBars))
            }

            Axo.asomo?.let { b -> if (b != Borde.ABAJO) { val y = remember(b) { (Random.nextInt(-160, 120)).dp }
                Box(Modifier.align(if (b == Borde.IZQ) Alignment.CenterStart else Alignment.CenterEnd).offset(y = y)) { Asomado(b) { Axo.asomo = null } } } }

            // ---------- dock de la derecha ----------
            if (Lateral.abierta.isNotEmpty() && !Lateral.fija && abierto == null) Box(Modifier.fillMaxSize().clickable(remember { MutableInteractionSource() }, null) { Lateral.abierta = "" })
            AnimatedVisibility(verLateral && st.arrastre == null && st.menuDe == null && !tapado, Modifier.align(Alignment.CenterEnd), enter = slideInHorizontally { it / 3 } + fadeIn(), exit = slideOutHorizontally { it / 3 } + fadeOut()) { DockLateral(::abrir) }

            // velo cuando hay algo abierto
            AnimatedVisibility(abierto != null && st.base == null, enter = fadeIn(), exit = fadeOut()) {
                Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = if (c.surface.aHsl()[2] < 0.5f) 0.34f else 0.20f))
                    .clickable(remember { MutableInteractionSource() }, null) { abierto = null })
            }

            // ---------- Axo cuelga de la isla ----------
            if (Ajustes.mostrarAxo) Box(Modifier.align(Alignment.TopCenter).padding(top = barra - 4.dp).graphicsLayer { alpha = if (st.arrastre != null || st.acomodar) 0f else 1f }) { AxoColgado(dedo) { abierto = "axo" } }
            AnimatedVisibility(Axo.globo.isNotEmpty() && !Axo.escondido && abierto == null, Modifier.align(Alignment.TopCenter).padding(top = barra + altoAxo + 2.dp), enter = fadeIn(), exit = fadeOut()) {
                Text(Axo.globo, Modifier.widthIn(max = 270.dp).clip(RoundedCornerShape(18.dp)).background(c.surfaceContainerHigh).padding(horizontal = 14.dp, vertical = 9.dp), fontSize = 13.sp, textAlign = TextAlign.Center)
            }

            // ---------- lo que escurre desde arriba ----------
            val panel = abierto
            val esPanel = panel in listOf("axo", "musica", "ajustes", "fondos", "noticias", "fotos", "widgets")
            var ultimo by remember { mutableStateOf("axo") }
            if (esPanel) ultimo = panel!!
            Box(Modifier.fillMaxSize().windowInsetsPadding(WindowInsets.navigationBars).imePadding(), contentAlignment = Alignment.TopCenter) {
                androidx.compose.animation.AnimatedVisibility(esPanel,
                    enter = expandVertically(tween(if (Ajustes.optimizado) 120 else 280), expandFrom = Alignment.Top) + fadeIn(),
                    exit = shrinkVertically(tween(180), shrinkTowards = Alignment.Top) + fadeOut()) {
                    Box(Modifier.fillMaxWidth().widthIn(max = 680.dp).then(if (ultimo == "musica") Modifier.heightIn(max = 760.dp) else Modifier.fillMaxHeight(0.97f))
                        .vidrio(FormaLiquida(curva = 10f, radio = 32f), borde = false).padding(horizontal = 10.dp).padding(top = barra + 6.dp, bottom = 6.dp)
                        .pointerInput(Unit) { detectTapGestures { } }) {     // tocar dentro no cierra
                        when (ultimo) {
                            "axo" -> PanelAxo()
                            "musica" -> PanelMusica()
                            "ajustes" -> PanelAjustes(::ponerDeInicio) { abierto = "fondos" }
                            "fondos" -> PanelFondos()
                            "noticias" -> PanelNoticias()
                            "fotos" -> PanelFotos()
                            "widgets" -> PanelWidgets({ irPagina = 1 + Escritorio.agregarWidget(it, paginaActual.coerceAtLeast(0)); abierto = null }, ::pedirWidget)
                        }
                    }
                }
            }

            // ---------- menú de apps, carpeta y opciones ----------
            AnimatedVisibility(abierto == "menu", Modifier.align(Alignment.BottomCenter),
                enter = slideInVertically(tween(if (Ajustes.optimizado) 140 else 280)) { it / 3 } + fadeIn(), exit = slideOutVertically(tween(180)) { it / 3 } + fadeOut()) {
                Box(Modifier.windowInsetsPadding(WindowInsets.navigationBars).imePadding().padding(top = barra + 10.dp, bottom = 8.dp).padding(horizontal = 10.dp).widthIn(max = 560.dp).fillMaxWidth().fillMaxHeight(0.94f)
                    .vidrio(RoundedCornerShape(32.dp)).pointerInput(Unit) { detectTapGestures { } }) { MenuApps(paginaActual, { abierto = null }) { abierto = "ajustes" } }
            }
            AnimatedVisibility(abierto == "carpeta", Modifier.align(Alignment.Center), enter = scaleIn(tween(200), 0.85f) + fadeIn(), exit = scaleOut(tween(150), 0.9f) + fadeOut()) {
                Box(Modifier.graphicsLayer { alpha = if (st.base != null) 0f else 1f }.imePadding().padding(horizontal = 18.dp).widthIn(max = 460.dp).vidrio(RoundedCornerShape(34.dp)).pointerInput(Unit) { detectTapGestures { } }) { VistaCarpeta(st, carpeta) { abierto = null } }
            }
            AnimatedVisibility(abierto == "recientes", Modifier.align(Alignment.BottomCenter),
                enter = slideInVertically(tween(if (Ajustes.optimizado) 140 else 280)) { it / 3 } + fadeIn(), exit = slideOutVertically(tween(180)) { it / 3 } + fadeOut()) {
                Box(Modifier.windowInsetsPadding(WindowInsets.navigationBars).padding(bottom = 8.dp).padding(horizontal = 10.dp).widthIn(max = 560.dp).fillMaxWidth().fillMaxHeight(0.8f)
                    .vidrio(RoundedCornerShape(32.dp)).pointerInput(Unit) { detectTapGestures { } }) { PanelRecientes { abierto = null } }
            }
            AnimatedVisibility(abierto == "lateral", Modifier.align(Alignment.CenterEnd), enter = slideInHorizontally(tween(260)) { it } + fadeIn(), exit = slideOutHorizontally(tween(180)) { it } + fadeOut()) {
                val f = with(d) { FormaLateral(292.dp.toPx(), curva = 18.dp.toPx(), radio = 30.dp.toPx()) }
                Box(Modifier.windowInsetsPadding(WindowInsets.navigationBars).padding(top = barra).width(292.dp).heightIn(max = 640.dp).vidrio(f, borde = false).padding(vertical = 18.dp).pointerInput(Unit) { detectTapGestures { } }) { PanelLateral { abierto = null } }
            }
            AnimatedVisibility(abierto == "editar", Modifier.align(Alignment.BottomCenter), enter = slideInVertically { it / 2 } + fadeIn(), exit = slideOutVertically { it / 2 } + fadeOut()) {
                Box(Modifier.windowInsetsPadding(WindowInsets.navigationBars).padding(10.dp).widthIn(max = 460.dp).clip(RoundedCornerShape(30.dp)).background(c.surfaceContainerHigh).pointerInput(Unit) { detectTapGestures { } }) { OpcionesInicio(st) { abierto = it } }
            }
            MenuCosa(st, barra, ::abrirCarpeta)
            if (st.acomodar && st.arrastre == null && st.menuDe == null) BarraAcomodar(st, Modifier.align(Alignment.TopCenter).padding(top = barra + 30.dp, start = 16.dp, end = 16.dp))
            CapaArrastre(st, barra)
            Isla(barra, anchoCamara, abierto == "isla", { abierto = if (abierto == null) "isla" else null }, ::abrir, { abrir("sistema") }, Modifier.align(Alignment.TopCenter))
            AvisoInicio(Modifier.align(Alignment.BottomCenter).windowInsetsPadding(WindowInsets.navigationBars).padding(bottom = 112.dp, start = 20.dp, end = 20.dp))
        }
    }
}
