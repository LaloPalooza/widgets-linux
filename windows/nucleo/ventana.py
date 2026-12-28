"""Ventanas de capa: colocar barras y paneles, dejar pasar los clics fuera de su máscara y cerrar globos al hacer clic fuera."""
import os
import sys
import time

from PySide6.QtCore import Property, Q_ARG, Q_RETURN_ARG, QMetaObject, QObject, QPoint, QRect, Qt, QTimer, Signal, Slot
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtQuick import QQuickImageProvider

from .tipos import CapaAdjunta, WlrLayer, puntero

WIN = sys.platform == "win32"
if WIN:
    import ctypes
    from ctypes import wintypes as w
    u32 = ctypes.WinDLL("user32", use_last_error=True)
    u32.SetWindowPos.argtypes = [w.HWND, w.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.UINT]
    u32.GetWindowLongPtrW.argtypes, u32.GetWindowLongPtrW.restype = [w.HWND, ctypes.c_int], ctypes.c_ssize_t
    u32.SetWindowLongPtrW.argtypes, u32.SetWindowLongPtrW.restype = [w.HWND, ctypes.c_int, ctypes.c_ssize_t], ctypes.c_ssize_t
    u32.SetForegroundWindow.argtypes = [w.HWND]
    EXSTYLE, TRANSPARENTE, NO_ACTIVAR, HERRAMIENTA, CAPAS_WS = -20, 0x20, 0x08000000, 0x80, 0x80000
    TOPE, FONDO, SIN_TOPE = -1, 1, -2


def llama(o, f, *args):
    """Función QML del objeto; devuelve su valor como lista/dict/número de Python."""
    r = QMetaObject.invokeMethod(o, f, Qt.ConnectionType.DirectConnection, Q_RETURN_ARG("QVariant"), *[Q_ARG("QVariant", a) for a in args])
    return r.toVariant() if hasattr(r, "toVariant") else r


class Capas(QObject):
    """Singleton de QML «Capas»: conoce todas las ventanas de la interfaz."""
    reservaCambio = Signal()
    BANDERAS = (Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint
                | Qt.WindowType.NoDropShadowWindowHint | (Qt.WindowType(0) if WIN else Qt.WindowType.X11BypassWindowManagerHint))

    def __init__(self, pantallas, parent=None):
        super().__init__(parent)
        self.v, self.pasa, self.enganches, self.pantallas = {}, {}, {}, pantallas
        self.pend = set()
        self.boton = 0
        self.llena, self.vuelta = False, 0
        self.fotos = Fotos()
        self.reserva = {}
        self.al_reservar = None
        self.t = QTimer(self, interval=30)
        self.t.timeout.connect(self._mira)
        self.t.start()
        self.junta = QTimer(self, singleShot=True, interval=0)
        self.junta.timeout.connect(self._coloca_todas)

    banderas = Property(int, lambda s: int(s.BANDERAS.value), constant=True)

    @Slot(QObject, str)
    def agregar(self, v, clase):
        a = CapaAdjunta.DE.get(puntero(v)) if clase == "panel" else None
        if a is not None:
            a.cambio.connect(lambda: self.colocar(v))
        self.v[puntero(v)] = (v, clase, a)
        self.colocar(v)

    @Slot(QObject)
    def quitar(self, v):
        self.v.pop(puntero(v), None)
        self.pasa.pop(puntero(v), None)
        self.junta.start()

    @Slot(QObject)
    def colocar(self, v):
        if puntero(v) in self.v:
            self.pend.add(puntero(v))
            if not self.junta.isActive():
                self.junta.start()

    def _pantalla(self, v):
        p = v.property("screen")
        q = getattr(p, "q", None)
        return q or QGuiApplication.primaryScreen()

    def _coloca_todas(self):
        antes = dict(self.reserva)
        self._reservas()
        ids = set(self.v) if antes != self.reserva else self.pend
        self.pend = set()
        for i in ids:
            if i in self.v:
                (self._panel if self.v[i][1] == "panel" else self._globo)(*self.v[i])
        if antes != self.reserva and self.al_reservar:
            self.al_reservar(self.reserva)
            self.reservaCambio.emit()

    def _reservas(self):
        """Franjas que las ventanas normales deben dejar libres, por pantalla: [izq, arriba, der, abajo]."""
        r = {}
        for v, clase, _ in self.v.values():
            if clase != "panel" or not v.isVisible():
                continue
            d = llama(v, "_datos")
            if d[10] <= 0:
                continue
            solo = [i for i in range(4) if d[i] and not d[(i + 2) % 4]]
            if len(solo) == 2:                              # esquina: manda el lado que se estira
                solo = solo[:1]
            if solo:
                f = r.setdefault(self._pantalla(v).name(), [0, 0, 0, 0])
                f[solo[0]] = max(f[solo[0]], int(d[10] + d[4 + solo[0]]))
        self.reserva = r

    def _panel(self, v, _clase, adj):
        p = self._pantalla(v)
        g = p.geometry()
        iz, ar, de, ab, mi, ma, md, mb, an, al, zona, modo = llama(v, "_datos")
        mi, ma, md, mb, an, al = int(mi), int(ma), int(md), int(mb), max(1, round(an)), max(1, round(al))
        if modo != 1 and zona <= 0:                         # Ignore no se corre por las zonas reservadas
            f = self.reserva.get(p.name(), [0] * 4)
            g = g.adjusted(f[0], f[1], -f[2], -f[3])
        if iz and de:
            x, an = g.x() + mi, g.width() - mi - md
        else:
            x = g.x() + mi if iz else g.right() + 1 - an - md if de else g.x() + (g.width() - an) // 2
        if ar and ab:
            y, al = g.y() + ma, g.height() - ma - mb
        else:
            y = g.y() + ma if ar else g.bottom() + 1 - al - mb if ab else g.y() + (g.height() - al) // 2
        self._pon(v, QRect(x, y, max(1, an), max(1, al)))
        self._capa(v, adj)

    def _globo(self, v, _clase, _a):
        d = llama(v, "_datos")
        if not d:
            return
        ox, oy, rx, ry, ran, ral, e, gr, an, al = d
        an, al = max(1, round(an)), max(1, round(al))
        px = rx if e & 2 else rx + ran if e & 4 else rx + ran / 2
        py = ry if e & 1 else ry + ral if e & 8 else ry + ral / 2
        x = px - an if gr & 2 else px if gr & 4 else px - an / 2
        y = py - al if gr & 1 else py if gr & 8 else py - al / 2
        g = (QGuiApplication.screenAt(QPoint(int(ox + px), int(oy))) or QGuiApplication.primaryScreen()).geometry()
        x = max(g.x(), min(ox + x, g.right() + 1 - an))
        y = max(g.y(), min(oy + y, g.bottom() + 1 - al))
        self._pon(v, QRect(round(x), round(y), an, al))
        self._capa(v, None)

    @staticmethod
    def _pon(v, r):
        if v.geometry() != r:
            v.setGeometry(r)

    def _capa(self, v, adj):
        if not v.isVisible():
            return
        if not WIN:                                         # solo pruebas en Linux: el fondo va detrás de todo
            if adj is not None and adj.property("layer") <= int(WlrLayer.E.Bottom):
                v.lower()
            return
        h = int(v.winId())
        if adj is not None and adj.property("namespace") == "lalo-fondos":      # fondo animado: detrás de los iconos del escritorio
            if v.property("_capaLalo") != "fondo":
                v.setProperty("_capaLalo", "fondo")
                from . import win
                v.setFlag(Qt.WindowType.WindowStaysOnTopHint, False)
                h = int(v.winId())
                g, k = v.screen().geometry(), v.devicePixelRatio()
                win.al_fondo(h, g.x(), g.y(), round(g.width() * k), round(g.height() * k))
            return
        capa = adj.property("layer") if adj is not None else int(WlrLayer.E.Overlay)
        teclas = adj.property("keyboardFocus") if adj is not None else 0
        e = u32.GetWindowLongPtrW(h, EXSTYLE)
        n = (e | HERRAMIENTA | CAPAS_WS) & ~NO_ACTIVAR if teclas else e | HERRAMIENTA | CAPAS_WS | NO_ACTIVAR
        if n != e:
            u32.SetWindowLongPtrW(h, EXSTYLE, n)
            if not e & CAPAS_WS:                            # sin esto Windows puede no mostrar nunca una ventana «por capas»
                u32.SetLayeredWindowAttributes(w.HWND(h), 0, 255, 2)
        abajo = capa <= int(WlrLayer.E.Bottom)
        clave = (capa, teclas)
        if v.property("_capaLalo") != str(clave):
            v.setProperty("_capaLalo", str(clave))
            if abajo:
                u32.SetWindowPos(h, SIN_TOPE, 0, 0, 0, 0, 0x13)
            u32.SetWindowPos(h, FONDO if abajo else TOPE, 0, 0, 0, 0, 0x13)      # sin mover, medir ni activar
            if teclas and not abajo:
                self.al_frente(v)

    @staticmethod
    def al_frente(v):
        """Windows no deja robar el foco sin más: un toque de Alt lo permite."""
        if WIN:
            u32.keybd_event(0xE8, 0, 0, 0)                 # tecla sin uso: cuenta como entrada del usuario
            u32.keybd_event(0xE8, 0, 2, 0)
            u32.SetForegroundWindow(int(v.winId()))
        v.requestActivate()

    # ---------- clics ----------
    def _dentro(self, v, punto):
        """¿El punto global cae donde esta ventana atiende clics?"""
        if not v.isVisible() or not v.geometry().contains(punto):
            return False
        q = punto - v.position()
        return bool(llama(v, "_dentro", float(q.x()), float(q.y())))

    def _llena(self):
        """Una app a pantalla completa (juego, video) tapa la barra, como en Hyprland."""
        from . import win
        h = u32.GetForegroundWindow()
        llena = False
        # Las capas invisibles de Windows, de la tarjeta de video o de grabadores también miden toda la pantalla: no cuentan
        if h and win.pid(h) != os.getpid() and win.clase(h) not in win.OCULTAS | {"ForegroundStaging", "MultitaskingViewFrame", "CEF-OSC-WIDGET"} \
                and u32.IsWindowVisible(h) and not win.cubierta(h) and not u32.GetWindowLongPtrW(h, EXSTYLE) & (HERRAMIENTA | TRANSPARENTE | NO_ACTIVAR):
            r = win.w.RECT()
            u32.GetWindowRect(h, win.ctypes.byref(r))
            for s in QGuiApplication.screens():
                g, k = s.geometry(), s.devicePixelRatio()
                llena |= (r.left, r.top, r.right, r.bottom) == (g.x(), g.y(), g.x() + round(g.width() * k), g.y() + round(g.height() * k))
        if llena != self.llena:
            self.llena = llena
            for v, clase, adj in list(self.v.values()):
                if adj is not None and adj.property("layer") == int(WlrLayer.E.Top) and v.isVisible():
                    u32.SetWindowPos(int(v.winId()), FONDO if llena else TOPE, 0, 0, 0, 0, 0x13)

    def barra_en_pantalla(self):
        """True si la barra se ve de verdad: compara lo que dibujó con lo que hay en el monitor. Si no, el motivo."""
        if os.environ.get("LALO_PRUEBA_SIN_BARRA"):
            return "prueba"
        p = QGuiApplication.primaryScreen()
        for v, clase, adj in list(self.v.values()):
            if clase != "panel" or not v.isVisible() or self._pantalla(v) is not p or adj is not None and adj.property("namespace") == "quickshell:dock":
                continue
            d = llama(v, "_datos")
            if d[10] <= 0:
                continue
            if self.llena:
                return "tapada"
            h, g = int(v.winId()), v.geometry()
            if not u32.IsWindowVisible(w.HWND(h)):
                return "Windows no la muestra"
            from . import win
            k = p.devicePixelRatio()
            o, r, vueltas = u32.GetWindow(w.HWND(h), 3), w.RECT(), 0
            while o and vueltas < 500:                      # ¿hay algo de otro programa encima? (bienvenida de Windows, bloqueo, UAC…)
                if win.pid(o) != os.getpid() and u32.IsWindowVisible(w.HWND(o)) and not win.cubierta(o):
                    u32.GetWindowRect(w.HWND(o), ctypes.byref(r))
                    if r.right - r.left >= g.width() * k * 0.9 and r.top <= g.y() + 4 and r.bottom >= g.y() + d[10] * k:
                        quien = f"{win.clase(o)} {win.exe(win.pid(o))}"
                        if quien != getattr(self, "_tapa", ""):
                            self._tapa = quien
                            print("[barra] tapada por", quien, flush=True)
                        return "tapada"
                o, vueltas = u32.GetWindow(w.HWND(o), 3), vueltas + 1
            suya = v.grabWindow()
            if suya.isNull():
                return "sin dibujo"
            todo = p.grabWindow(0).toImage()
            kx, ky = suya.width() / g.width(), todo.width() / p.geometry().width()
            iguales = total = 0
            for y in range(3, int(d[10]), 4):
                for x in range(4, g.width(), 12):
                    c = suya.pixelColor(min(suya.width() - 1, int(x * kx)), min(suya.height() - 1, int(y * kx)))
                    if c.alpha() < 250:
                        continue
                    e = todo.pixelColor(min(todo.width() - 1, int((g.x() - p.geometry().x() + x) * ky)), min(todo.height() - 1, int((g.y() - p.geometry().y() + y) * ky)))
                    total += 1
                    iguales += abs(c.red() - e.red()) + abs(c.green() - e.green()) + abs(c.blue() - e.blue()) < 60
            if total < 40:
                return True if v.isExposed() and suya.width() > 1 and self._con_dibujo(suya) else "vacía"
            return True if iguales > total * 0.6 else f"no coincide con el monitor ({iguales} de {total})"
        return "no ha cargado"

    @staticmethod
    def _con_dibujo(img):
        return any(img.pixelColor(x, y).alpha() > 40 for x in range(0, img.width(), 7) for y in range(0, min(40, img.height()), 5))

    def _mira(self):
        self.vuelta = (self.vuelta + 1) % 12
        if WIN and not self.vuelta:
            from . import win
            self._llena()
            win.cuidar_fondos()
        punto = QCursor.pos()
        for i, (v, *_r) in list(self.v.items()):
            try:
                if not v.isVisible():
                    continue
                pasa = v.property("mask") is not None and not self._dentro(v, punto)
            except RuntimeError:
                self.v.pop(i, None)
                continue
            if self.pasa.get(i) != pasa:
                self.pasa[i] = pasa
                if WIN:
                    h = int(v.winId())
                    e = u32.GetWindowLongPtrW(h, EXSTYLE)
                    u32.SetWindowLongPtrW(h, EXSTYLE, e | TRANSPARENTE | CAPAS_WS if pasa else e & ~TRANSPARENTE)
                    if pasa and not e & CAPAS_WS:
                        u32.SetLayeredWindowAttributes(w.HWND(h), 0, 255, 2)
        abajo = self._botones()
        if abajo and not self.boton:
            self._clic(punto)
        self.boton = abajo

    @staticmethod
    def _botones():
        if WIN:
            return any(u32.GetAsyncKeyState(k) & 0x8000 for k in (1, 2, 4))
        return bool(QGuiApplication.mouseButtons())

    def _clic(self, punto):
        for i, (o, cuando) in list(self.enganches.items()):
            if time.monotonic() - cuando < 0.15:
                continue
            ventanas = o.property("windows")
            ventanas = ventanas.toVariant() if hasattr(ventanas, "toVariant") else ventanas
            if not any(v is not None and self._dentro(v, punto) for v in ventanas or []):
                self.enganches.pop(i, None)
                o.metaObject().invokeMethod(o, "soltar")

    @Slot(QObject, bool)
    def enganchar(self, o, si):
        if si:
            self.enganches[id(o)] = (o, time.monotonic())
        else:
            self.enganches.pop(id(o), None)

    @Slot("QVariant", result=str)
    def foto(self, de):
        return self.fotos.tomar(de)

    @Slot(result=QPoint)
    def cursor(self):
        return QCursor.pos()

    @Slot()
    def bloquear(self):
        if WIN:
            u32.LockWorkStation()


class Fotos(QQuickImageProvider):
    """image://foto/N : pantalla completa o ventana (ScreencopyView)."""
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.n, self.guardadas = 0, {}

    def tomar(self, de):
        from .servicios import ficha_ventana
        hwnd = ficha_ventana(de)
        s = getattr(de, "q", None) or QGuiApplication.primaryScreen()
        if hwnd and WIN:
            from . import win
            img = win.foto_ventana(hwnd)
        elif hwnd:
            return ""
        else:
            img = s.grabWindow(0).toImage()
        if img is None or img.isNull():
            return ""
        self.n += 1
        self.guardadas[str(self.n)] = img
        for k in [k for k in self.guardadas if int(k) < self.n - 24]:
            del self.guardadas[k]
        return f"image://foto/{self.n}"

    def requestImage(self, ident, tam, pedido):
        from PySide6.QtGui import QImage
        img = self.guardadas.get(ident.split("?")[0]) or QImage(1, 1, QImage.Format.Format_ARGB32)
        return img
