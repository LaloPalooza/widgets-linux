package mx.lalo.capa

import android.app.WallpaperColors
import android.app.WallpaperManager
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.opengl.EGL14
import android.opengl.EGLConfig
import android.opengl.GLES30
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.service.wallpaper.WallpaperService
import android.view.MotionEvent
import android.view.SurfaceHolder
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.toArgb
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/**
 * Fondos animados: los mismos shaders de Linux (fondos-app/shaders/NOMBRE.frag) como fondo de pantalla animado de Android. Siguen al dedo como allá al ratón.
 * Se dibujan a la mitad de tamaño y 30 cuadros por segundo (optimizado: un tercio y 20); con el fondo tapado no gastan nada.
 */
object Vivos {
    val NOMBRES = listOf("aurora" to "Aurora", "fluido" to "Fluido", "ondas" to "Ondas", "estrellas" to "Estrellas")
    fun colores(tono: Float): Triple<Color, Color, Color> = Triple(hsl(tono, 0.62f, 0.66f), hsl(tono + 45, 0.48f, 0.60f), hsl(tono, 0.25f, 0.10f))
    fun puesto(ctx: Context) = try { WallpaperManager.getInstance(ctx).wallpaperInfo?.packageName == ctx.packageName } catch (_: Exception) { false }
    /** Android siempre enseña su propia pantalla de vista previa para confirmarlo. */
    fun poner(ctx: Context) = try {
        ctx.startActivity(Intent(WallpaperManager.ACTION_CHANGE_LIVE_WALLPAPER).putExtra(WallpaperManager.EXTRA_LIVE_WALLPAPER_COMPONENT, ComponentName(ctx, FondoVivo::class.java)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (_: Exception) { Escritorio.avisar("Este celular no acepta fondos animados") }

    /** El .frag de Linux (Vulkan, bloque de uniformes) pasado a OpenGL ES 3: cambia el encabezado; el dibujo queda igual. */
    fun aEs(frag: String): String = """#version 300 es
precision highp float;
in vec2 qt_TexCoord0;
out vec4 fragColor;
uniform float tiempo, cerca;
uniform vec2 res, raton;
uniform vec4 color1, color2, fondo;
const float qt_Opacity = 1.0;
""" + frag.substringAfter("};")
}

class FondoVivo : WallpaperService() {
    override fun onCreateEngine(): Engine { Ajustes.iniciar(this); return Motor() }

    inner class Motor : Engine() {
        private val hilo = HandlerThread("fondo-vivo").apply { start() }
        private val mano = Handler(hilo.looper)
        private var pantalla = EGL14.EGL_NO_DISPLAY; private var contexto = EGL14.EGL_NO_CONTEXT; private var sup = EGL14.EGL_NO_SURFACE
        private var config: EGLConfig? = null
        private var prog = 0; private var cual = ""; private var fbo = 0; private var tex = 0
        private var w = 1; private var h = 1; private var rw = 0; private var rh = 0
        private var seg = 0f; private var antes = 0L
        @Volatile private var visto = false; @Volatile private var dx = 0f; @Volatile private var dy = 0f; @Volatile private var toca = false
        private var rx = 0f; private var ry = 0f; private var cerca = 0f
        private var tonoAvisado = -1f
        private val cuadro = object : Runnable { override fun run() { if (visto && sup != EGL14.EGL_NO_SURFACE) { val t = System.nanoTime(); try { dibujar() } catch (e: Exception) { android.util.Log.w("Capa", "fondo animado", e); return }
            mano.postDelayed(this, ((if (Ajustes.optimizado) 50 else 33) - (System.nanoTime() - t) / 1_000_000).coerceAtLeast(2)) } } }

        override fun onCreate(s: SurfaceHolder) { super.onCreate(s); setTouchEventsEnabled(true) }
        override fun onTouchEvent(e: MotionEvent) { dx = e.x; dy = e.y; toca = e.actionMasked != MotionEvent.ACTION_UP && e.actionMasked != MotionEvent.ACTION_CANCEL }
        override fun onVisibilityChanged(v: Boolean) { visto = v; mano.removeCallbacks(cuadro); if (v) { antes = 0; mano.post(cuadro)
            if (Build.VERSION.SDK_INT >= 27 && tonoAvisado != Ajustes.vivoTono) { tonoAvisado = Ajustes.vivoTono; notifyColorsChanged() } } }
        override fun onComputeColors(): WallpaperColors? = if (Build.VERSION.SDK_INT < 27) null else Vivos.colores(Ajustes.vivoTono).let { (a, b, f) ->
            WallpaperColors(android.graphics.Color.valueOf(a.toArgb()), android.graphics.Color.valueOf(b.toArgb()), android.graphics.Color.valueOf(f.toArgb())) }
        override fun onSurfaceChanged(s: SurfaceHolder, f: Int, ancho: Int, alto: Int) { super.onSurfaceChanged(s, f, ancho, alto)
            mano.post { w = ancho; h = alto; if (sup == EGL14.EGL_NO_SURFACE) try { abrir(s) } catch (e: Exception) { android.util.Log.w("Capa", "fondo animado", e) }; mano.removeCallbacks(cuadro); mano.post(cuadro) } }
        override fun onSurfaceDestroyed(s: SurfaceHolder) { val l = CountDownLatch(1); mano.post { cerrar(); l.countDown() }; l.await(2, TimeUnit.SECONDS); super.onSurfaceDestroyed(s) }
        override fun onDestroy() { visto = false; super.onDestroy(); mano.post { cerrar() }; hilo.quitSafely() }

        private fun abrir(s: SurfaceHolder) {
            pantalla = EGL14.eglGetDisplay(EGL14.EGL_DEFAULT_DISPLAY); val v = IntArray(2); check(EGL14.eglInitialize(pantalla, v, 0, v, 1)) { "sin EGL" }
            val cs = arrayOfNulls<EGLConfig>(1); val n = IntArray(1)
            EGL14.eglChooseConfig(pantalla, intArrayOf(EGL14.EGL_RED_SIZE, 8, EGL14.EGL_GREEN_SIZE, 8, EGL14.EGL_BLUE_SIZE, 8, EGL14.EGL_RENDERABLE_TYPE, 0x40, EGL14.EGL_NONE), 0, cs, 0, 1, n, 0)
            config = checkNotNull(cs[0]) { "sin OpenGL ES 3" }
            contexto = EGL14.eglCreateContext(pantalla, config, EGL14.EGL_NO_CONTEXT, intArrayOf(EGL14.EGL_CONTEXT_CLIENT_VERSION, 3, EGL14.EGL_NONE), 0)
            sup = EGL14.eglCreateWindowSurface(pantalla, config, s.surface, intArrayOf(EGL14.EGL_NONE), 0)
            check(EGL14.eglMakeCurrent(pantalla, sup, sup, contexto)) { "sin contexto" }
        }
        private fun cerrar() { mano.removeCallbacks(cuadro); if (pantalla == EGL14.EGL_NO_DISPLAY) return
            EGL14.eglMakeCurrent(pantalla, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_SURFACE, EGL14.EGL_NO_CONTEXT)
            if (sup != EGL14.EGL_NO_SURFACE) EGL14.eglDestroySurface(pantalla, sup); if (contexto != EGL14.EGL_NO_CONTEXT) EGL14.eglDestroyContext(pantalla, contexto)
            sup = EGL14.EGL_NO_SURFACE; contexto = EGL14.EGL_NO_CONTEXT; pantalla = EGL14.EGL_NO_DISPLAY; prog = 0; cual = ""; fbo = 0; rw = 0 }

        private fun compilar(tipo: Int, src: String): Int { val s = GLES30.glCreateShader(tipo); GLES30.glShaderSource(s, src); GLES30.glCompileShader(s)
            val ok = IntArray(1); GLES30.glGetShaderiv(s, GLES30.GL_COMPILE_STATUS, ok, 0); check(ok[0] != 0) { GLES30.glGetShaderInfoLog(s) }; return s }
        private fun preparar() {
            val quiero = Ajustes.vivo.takeIf { q -> Vivos.NOMBRES.any { it.first == q } } ?: "aurora"
            if (quiero != cual) {
                if (prog != 0) GLES30.glDeleteProgram(prog)
                prog = GLES30.glCreateProgram()
                GLES30.glAttachShader(prog, compilar(GLES30.GL_VERTEX_SHADER, "#version 300 es\nin vec2 p; out vec2 qt_TexCoord0; void main() { qt_TexCoord0 = vec2(p.x, -p.y) * 0.5 + 0.5; gl_Position = vec4(p, 0.0, 1.0); }"))
                GLES30.glAttachShader(prog, compilar(GLES30.GL_FRAGMENT_SHADER, Vivos.aEs(assets.open("$quiero.frag").use { it.readBytes().decodeToString() })))
                GLES30.glBindAttribLocation(prog, 0, "p"); GLES30.glLinkProgram(prog)
                val ok = IntArray(1); GLES30.glGetProgramiv(prog, GLES30.GL_LINK_STATUS, ok, 0); check(ok[0] != 0) { GLES30.glGetProgramInfoLog(prog) }
                cual = quiero; android.util.Log.i("Capa", "fondo animado: $cual ${w}x$h")
            }
            val f = if (Ajustes.optimizado) 3 else 2
            if (rw != w / f || rh != h / f) { rw = (w / f).coerceAtLeast(1); rh = (h / f).coerceAtLeast(1); val i = IntArray(1)
                if (fbo == 0) { GLES30.glGenFramebuffers(1, i, 0); fbo = i[0]; GLES30.glGenTextures(1, i, 0); tex = i[0] }
                GLES30.glBindTexture(GLES30.GL_TEXTURE_2D, tex); GLES30.glTexImage2D(GLES30.GL_TEXTURE_2D, 0, GLES30.GL_RGBA8, rw, rh, 0, GLES30.GL_RGBA, GLES30.GL_UNSIGNED_BYTE, null)
                GLES30.glTexParameteri(GLES30.GL_TEXTURE_2D, GLES30.GL_TEXTURE_MIN_FILTER, GLES30.GL_LINEAR)
                GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, fbo); GLES30.glFramebufferTexture2D(GLES30.GL_FRAMEBUFFER, GLES30.GL_COLOR_ATTACHMENT0, GLES30.GL_TEXTURE_2D, tex, 0) }
        }
        private val puntos = ByteBuffer.allocateDirect(32).order(ByteOrder.nativeOrder()).asFloatBuffer().apply { put(floatArrayOf(-1f, -1f, 1f, -1f, -1f, 1f, 1f, 1f)); position(0) }
        private fun u(n: String) = GLES30.glGetUniformLocation(prog, n)
        private fun color(n: String, c: Color) = GLES30.glUniform4f(u(n), c.red, c.green, c.blue, 1f)
        private fun dibujar() {
            preparar()
            val t = System.nanoTime(); val dt = if (antes == 0L) 0f else ((t - antes) / 1e9f).coerceAtMost(0.1f); antes = t; seg = (seg + dt) % 3600f
            cerca += ((if (toca) 1f else 0f) - cerca) * (dt * 5f).coerceAtMost(1f); rx += (dx - rx) * (dt * 10f).coerceAtMost(1f); ry += (dy - ry) * (dt * 10f).coerceAtMost(1f)
            GLES30.glBindFramebuffer(GLES30.GL_FRAMEBUFFER, fbo); GLES30.glViewport(0, 0, rw, rh); GLES30.glUseProgram(prog)
            GLES30.glUniform1f(u("tiempo"), seg); GLES30.glUniform1f(u("cerca"), cerca); GLES30.glUniform2f(u("res"), rw.toFloat(), rh.toFloat()); GLES30.glUniform2f(u("raton"), rx * rw / w, ry * rh / h)
            val (a, b, f) = Vivos.colores(Ajustes.vivoTono); color("color1", a); color("color2", b); color("fondo", f)
            GLES30.glEnableVertexAttribArray(0); GLES30.glVertexAttribPointer(0, 2, GLES30.GL_FLOAT, false, 0, puntos); GLES30.glDrawArrays(GLES30.GL_TRIANGLE_STRIP, 0, 4)
            GLES30.glBindFramebuffer(GLES30.GL_READ_FRAMEBUFFER, fbo); GLES30.glBindFramebuffer(GLES30.GL_DRAW_FRAMEBUFFER, 0)
            GLES30.glBlitFramebuffer(0, 0, rw, rh, 0, 0, w, h, GLES30.GL_COLOR_BUFFER_BIT, GLES30.GL_LINEAR)
            EGL14.eglSwapBuffers(pantalla, sup)
        }
    }
}
