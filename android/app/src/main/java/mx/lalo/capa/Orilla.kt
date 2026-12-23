package mx.lalo.capa

import android.accessibilityservice.AccessibilityService
import android.annotation.SuppressLint
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.res.Configuration
import android.graphics.PixelFormat
import android.graphics.Rect
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.view.KeyEvent
import android.view.WindowManager
import android.widget.FrameLayout
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.*
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.ComposeView
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleRegistry
import androidx.lifecycle.setViewTreeLifecycleOwner
import androidx.savedstate.SavedStateRegistryController
import androidx.savedstate.SavedStateRegistryOwner
import androidx.savedstate.setViewTreeSavedStateRegistryOwner
import kotlin.random.Random

/**
 * Multitarea desde cualquier app: una pestaña delgada en la orilla derecha; al jalarla o tocarla sale el panel con tus apps
 * recientes. La dibuja el servicio de Atajos (ventana de accesibilidad: no pide el permiso de «mostrar encima»).
 * No sale en el inicio (ahí está el dock), con el celular bloqueado ni acostado (juegos y video).
 */
class Orilla(private val s: AccessibilityService) : SavedStateRegistryOwner {
    companion object { var inicioAlFrente by mutableStateOf(false) }

    private val ciclo = LifecycleRegistry(this)
    private val guardado = SavedStateRegistryController.create(this)
    override val lifecycle: Lifecycle get() = ciclo
    override val savedStateRegistry get() = guardado.savedStateRegistry
    private val wm = s.getSystemService(WindowManager::class.java)
    private val densidad get() = s.resources.displayMetrics.density
    private var asa: ComposeView? = null
    private var panel: FrameLayout? = null
    private var despierto = true
    private var acostado = false

    private val pantalla = object : BroadcastReceiver() {
        override fun onReceive(c: Context, i: Intent) { despierto = i.action != Intent.ACTION_SCREEN_OFF; if (!despierto) cerrar(); acomodar() }
    }

    // ---------- la mascota se asoma sobre otras apps ----------
    private val mano = Handler(Looper.getMainLooper())
    private var asomo: ComposeView? = null
    private val tocaChisme = Runnable { val m = Chisme.motivo(s); if (m == null) asomar() else anotar("no salió: $m"); programarChisme() }
    /** Lo pedido no se pierde: insiste mientras estés en otra app. */
    private val aPedido = object : Runnable { override fun run() { if (Axo.pedidoFuera && !inicioAlFrente) { if (asomar()) Axo.pedidoFuera = false else mano.postDelayed(this, 2500) } } }
    private fun anotar(q: String) { Axo.ultimaFuera = java.time.LocalTime.now().format(java.time.format.DateTimeFormatter.ofPattern("H:mm")) + ": " + q }
    fun salioDelInicio() {
        mano.removeCallbacks(aPedido)
        if (Axo.pedidoFuera) mano.postDelayed(aPedido, 2000)
        else Chisme.pronto()?.let { mano.removeCallbacks(tocaChisme); mano.postDelayed(tocaChisme, it) }
    }
    fun programarChisme() { mano.removeCallbacks(tocaChisme); Chisme.espera()?.let { mano.postDelayed(tocaChisme, it) } }
    private fun asomar(): Boolean {
        if (!Ajustes.chismeFuera || !despierto || inicioAlFrente || asomo != null) return false
        if (acostado || panel != null) { anotar(if (acostado) "no salió: el celular está acostado" else "no salió: estaba abierto «Cambiar a»"); return false }
        val dm = s.resources.displayMetrics
        var b = if (Random.nextBoolean()) Borde.IZQ else Borde.DER
        val t = Chisme.tam(b); val w = (t.width.value * densidad).toInt(); val h = (t.height.value * densidad).toInt()
        val y = (dm.heightPixels * (0.16f + Random.nextFloat() * 0.34f)).toInt()       // arriba del teclado
        val asaY = (dm.heightPixels * Ajustes.orillaAltura).toInt()
        if (b == Borde.DER && asa != null && y < asaY + 120 * densidad && y + h > asaY) b = Borde.IZQ
        val p = capa(w, h, WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS)
        p.gravity = Gravity.TOP or if (b == Borde.IZQ) Gravity.START else Gravity.END; p.y = y
        val v = vista { Asomado(b) { quitarAsomo() } }
        return try { wm.addView(v, p); asomo = v; anotar("salió por la " + if (b == Borde.IZQ) "izquierda" else "derecha"); true } catch (e: Exception) { anotar("Android no la dejó salir (${e.javaClass.simpleName})"); false }
    }
    private fun quitarAsomo() { asomo?.let { try { wm.removeView(it) } catch (_: Exception) { } }; asomo = null }

    fun iniciar() {
        guardado.performRestore(Bundle()); ciclo.currentState = Lifecycle.State.RESUMED
        acostado = s.resources.configuration.orientation == Configuration.ORIENTATION_LANDSCAPE
        despierto = !s.getSystemService(android.app.KeyguardManager::class.java).isKeyguardLocked
        s.registerReceiver(pantalla, IntentFilter().apply { addAction(Intent.ACTION_SCREEN_OFF); addAction(Intent.ACTION_USER_PRESENT) })
        acomodar(); programarChisme()
    }
    fun terminar() { mano.removeCallbacksAndMessages(null); quitarAsomo(); cerrar(); quitarAsa(); try { s.unregisterReceiver(pantalla) } catch (_: Exception) { }; ciclo.currentState = Lifecycle.State.DESTROYED }
    fun giro(c: Configuration) { acostado = c.orientation == Configuration.ORIENTATION_LANDSCAPE; quitarAsomo(); cerrar(); quitarAsa(); acomodar() }

    /** Pone o quita la pestaña según dónde estás. */
    fun acomodar() {
        if (inicioAlFrente || !despierto) quitarAsomo()
        else if (Axo.pedidoFuera) { mano.removeCallbacks(aPedido); mano.postDelayed(aPedido, 2000) }
        val toca = Ajustes.orilla && despierto && !acostado && !inicioAlFrente && panel == null
        if (toca && asa == null) ponerAsa() else if (!toca) quitarAsa()
    }
    private fun quitarAsa() { asa?.let { try { wm.removeView(it) } catch (_: Exception) { } }; asa = null }

    private fun vista(contenido: @Composable () -> Unit) = ComposeView(s).apply {
        setViewTreeLifecycleOwner(this@Orilla); setViewTreeSavedStateRegistryOwner(this@Orilla); setContent { TemaCapa(contenido) }
    }
    private fun capa(w: Int, h: Int, banderas: Int) = WindowManager.LayoutParams(w, h, WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY, banderas, PixelFormat.TRANSLUCENT)

    private fun ponerAsa() {
        val p = capa((22 * densidad).toInt(), (120 * densidad).toInt(), WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS)
        p.gravity = Gravity.END or Gravity.TOP
        val alto = s.resources.displayMetrics.heightPixels
        p.y = (alto * Ajustes.orillaAltura).toInt()
        val v = vista { Asa({ dy -> p.y = (p.y + dy.toInt()).coerceIn(0, (alto - p.height).coerceAtLeast(0)); asa?.let { wm.updateViewLayout(it, p) } }, { Ajustes.orillaAltura = p.y.toFloat() / alto }) { abrir() } }
        // que jalar la pestaña no cuente como el gesto de «atrás»
        if (Build.VERSION.SDK_INT >= 29) v.addOnLayoutChangeListener { it, l, t, r, b, _, _, _, _ -> it.systemGestureExclusionRects = listOf(Rect(0, 0, r - l, b - t)) }
        try { wm.addView(v, p); asa = v } catch (_: Exception) { }
    }

    fun abrir() {
        if (panel != null) return
        quitarAsa(); quitarAsomo()
        val v = @SuppressLint("ViewConstructor") object : FrameLayout(s) {
            override fun dispatchKeyEvent(e: KeyEvent): Boolean { if (e.keyCode == KeyEvent.KEYCODE_BACK) { if (e.action == KeyEvent.ACTION_UP) cerrar(); return true }; return super.dispatchKeyEvent(e) }
        }
        v.setViewTreeLifecycleOwner(this); v.setViewTreeSavedStateRegistryOwner(this)
        v.addView(vista { PanelOrilla(s, ::cerrar) })
        try { wm.addView(v, capa(-1, -1, WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN)); panel = v } catch (_: Exception) { acomodar() }
    }
    fun cerrar() { val v = panel ?: return; panel = null; try { wm.removeView(v) } catch (_: Exception) { }; acomodar() }
}

@Composable
private fun Asa(mover: (Float) -> Unit, soltar: () -> Unit, abrir: () -> Unit) {
    val c = MaterialTheme.colorScheme; val umbral = with(LocalDensity.current) { 14.dp.toPx() }
    Box(Modifier.fillMaxSize().pointerInput(Unit) { detectTapGestures { abrir() } }.pointerInput(Unit) {
        // hacia adentro abre; hacia arriba o abajo la cambia de lugar
        var x = 0f; var y = 0f; var modo = 0
        detectDragGestures(onDragStart = { x = 0f; y = 0f; modo = 0 }, onDragEnd = { if (modo == 2) soltar() }, onDragCancel = { if (modo == 2) soltar() }) { ch, d ->
            ch.consume(); x += d.x; y += d.y
            if (modo == 0) { if (x < -umbral) { modo = 1; abrir() } else if (kotlin.math.abs(y) > umbral * 1.6f) modo = 2 }
            // la ventana se mueve con el dedo: el desfase local es justo lo que falta por mover
            else if (modo == 2) mover(d.y)
        }
    }, contentAlignment = Alignment.CenterEnd) {
        Box(Modifier.padding(end = 4.dp).size(5.dp, 74.dp).clip(RoundedCornerShape(50)).background(Color.Black.copy(alpha = 0.22f)).padding(1.dp).clip(RoundedCornerShape(50)).background(c.primary.copy(alpha = 0.75f)))
    }
}

@Composable
private fun PanelOrilla(s: AccessibilityService, cerrar: () -> Unit) {
    val c = MaterialTheme.colorScheme; val d = LocalDensity.current
    val sale = remember { Animatable(0f) }; var yendo by remember { mutableStateOf<(() -> Unit)?>(null) }
    LaunchedEffect(Unit) { if (Apps.lista.isEmpty()) Apps.cargar(s); Recientes.cargar(s) }
    LaunchedEffect(Unit) { if (Ajustes.optimizado) sale.animateTo(1f, tween(110)) else sale.animateTo(1f, spring(0.78f, 420f)) }
    LaunchedEffect(yendo) { yendo?.let { sale.animateTo(0f, tween(110)); cerrar(); it() } }
    fun ir(f: () -> Unit) { if (yendo == null) yendo = f }
    // la que tienes abierta es la primera de la lista: no hace falta ofrecerla
    val frente = Recientes.frente; val l = Recientes.lista.filter { it.app.paquete != frente }
    val parejas = Recientes.parejas.mapNotNull { p -> val a = Apps.de(p.first); val b = Apps.de(p.second); if (a != null && b != null) a to b else null }
    val ancho = 268.dp; val f = with(d) { FormaLateral(ancho.toPx(), curva = 18.dp.toPx(), radio = 30.dp.toPx()) }
    Box(Modifier.fillMaxSize().background(Color.Black.copy(alpha = 0.32f * sale.value.coerceIn(0f, 1f))).clickable(remember { MutableInteractionSource() }, null) { ir { } }, contentAlignment = Alignment.CenterEnd) {
        Column(Modifier.graphicsLayer { translationX = size.width * (1f - sale.value) }.width(ancho).heightIn(max = 620.dp).clip(f).background(c.surfaceContainer).vidrio(f, borde = false)
            .pointerInput(Unit) { detectTapGestures { } }.padding(start = 16.dp, end = 12.dp, top = 32.dp, bottom = 32.dp)) {
            Text("Cambiar a", fontSize = 20.sp)
            Column(Modifier.weight(1f, fill = false).padding(top = 10.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                parejas.take(3).forEach { (a, b) -> Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).background(c.onSurface.copy(alpha = 0.06f)).clickable { ir { Recientes.juntas(s, a, b) } }.padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
                    Image(a.icono, a.nombre, Modifier.size(32.dp)); Spacer(Modifier.width(6.dp)); Image(b.icono, b.nombre, Modifier.size(32.dp))
                    Text("Juntas", Modifier.padding(start = 12.dp), fontSize = 13.sp, color = c.onSurfaceVariant) } }
                l.take(9).forEach { r -> Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(18.dp)).clickable { ir { Apps.abrir(s, r.app) } }.padding(horizontal = 10.dp, vertical = 7.dp), verticalAlignment = Alignment.CenterVertically) {
                    Image(r.app.icono, null, Modifier.size(38.dp))
                    Text(r.app.nombre, Modifier.weight(1f).padding(horizontal = 12.dp), fontSize = 14.5.sp, maxLines = 1, overflow = TextOverflow.Ellipsis)
                    BotonIcono(Icons.Rounded.VerticalSplit, "Dividir con ${r.app.nombre}", tam = 38.dp, tinte = c.onSurfaceVariant) {
                        val de = Apps.lista.find { it.paquete == frente }
                        ir { if (de != null) Recientes.guardarPareja(de.clave, r.app.clave); Recientes.dividirCon(r.app) } }
                } }
                if (l.isEmpty()) Text(if (Sistema.usoPermitido(s)) "Aquí salen las apps que uses." else "Falta dar «Datos de uso» en Ajustes de la Capa.", Modifier.padding(10.dp), fontSize = 13.sp, color = c.onSurfaceVariant)
            }
            Row(Modifier.fillMaxWidth().padding(top = 12.dp), horizontalArrangement = Arrangement.SpaceBetween) {
                val ico = Modifier.background(c.onSurface.copy(alpha = 0.07f), androidx.compose.foundation.shape.CircleShape)
                fun accion(n: Int) = ir { s.performGlobalAction(n) }
                BotonIcono(Icons.Rounded.Home, "Inicio", ico) { accion(AccessibilityService.GLOBAL_ACTION_HOME) }
                BotonIcono(Icons.Rounded.ViewCarousel, "Ventanas abiertas", ico) { accion(AccessibilityService.GLOBAL_ACTION_RECENTS) }
                if (Build.VERSION.SDK_INT >= 28) { BotonIcono(Icons.Rounded.Screenshot, "Captura", ico) { ir { android.os.Handler(android.os.Looper.getMainLooper()).postDelayed({ s.performGlobalAction(AccessibilityService.GLOBAL_ACTION_TAKE_SCREENSHOT) }, 350) } }
                    BotonIcono(Icons.Rounded.Lock, "Bloquear", ico) { accion(AccessibilityService.GLOBAL_ACTION_LOCK_SCREEN) } }
            }
        }
    }
}
