"""Atajos y acomodo de ventanas (proceso aparte, para que un tirón de la interfaz nunca retrase el teclado).

  python -m nucleo.escolta PID CASA TUBO INTERFAZ
Lee dos archivos de <config>/lalo-widgets y los relee cuando cambian:
  atajos    windows | linux
  ventanas  clasicas | mosaico | desplazables
Al salir (o si muere la interfaz) quita los ganchos y devuelve cada ventana a su lugar."""
import atexit
import ctypes
import json
import os
import queue
import subprocess
import sys
import threading
import time
import webbrowser
from ctypes import wintypes as w
from pathlib import Path

from . import win

u32 = win.u32
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
LR = ctypes.c_ssize_t
GANCHO = ctypes.WINFUNCTYPE(LR, ctypes.c_int, w.WPARAM, w.LPARAM)
EVENTO = ctypes.WINFUNCTYPE(None, w.HANDLE, w.DWORD, w.HWND, w.LONG, w.LONG, w.DWORD, w.DWORD)
u32.SetWindowsHookExW.restype = w.HHOOK
u32.SetWindowsHookExW.argtypes = [ctypes.c_int, GANCHO, w.HINSTANCE, w.DWORD]
u32.CallNextHookEx.restype = LR
u32.CallNextHookEx.argtypes = [w.HHOOK, ctypes.c_int, w.WPARAM, w.LPARAM]
u32.UnhookWindowsHookEx.argtypes = [w.HHOOK]
u32.SetWinEventHook.restype = w.HANDLE
u32.SetWinEventHook.argtypes = [w.DWORD, w.DWORD, w.HMODULE, EVENTO, w.DWORD, w.DWORD, w.DWORD]
k32.GetModuleHandleW.restype = w.HMODULE
k32.GetModuleHandleW.argtypes = [w.LPCWSTR]


PRUEBA = os.environ.get("LALO_PRUEBA") == "1"              # las pruebas mandan teclas simuladas


class KB(ctypes.Structure):
    _fields_ = [("vk", w.DWORD), ("scan", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]


class MS(ctypes.Structure):
    _fields_ = [("pt", w.POINT), ("data", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]


VK = {**{c: ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}, "Izq": 0x25, "Arr": 0x26, "Der": 0x27, "Aba": 0x28, "Tab": 9, "Enter": 13,
      "Esp": 0x20, "Supr": 0x2E, "RePag": 0x21, "AvPag": 0x22, "Impr": 0x2C, "Punto": 0xBE, **{f"N{i}": 0x60 + i for i in range(10)}}
NOMBRE = {v: k for k, v in VK.items()}
# Por posición (código de tecla), para que funcionen igual en teclado español, latino o inglés
FISICA = {0x27: "PuntoComa", 0x28: "Comilla", 0x35: "Diagonal", 0x0C: "Menos", 0x0D: "Igual"}


def app(*a):
    return lambda s: lanza(*a)


def lanza(*a):
    try:
        if len(a) == 1:
            os.startfile(a[0])
        else:
            subprocess.Popen(a, creationflags=0x00000010 if a[0].endswith("shell.exe") else 0)
    except OSError as e:
        print("[atajo]", a[0], e, file=sys.stderr)


def terminal(_s):
    from shutil import which
    lanza("wt.exe") if which("wt") else lanza("powershell.exe", "-NoLogo")


def editor(_s):
    from shutil import which
    lanza(which("code") or "notepad.exe")


def g(n):
    return lambda s: s.pide(op="atajo", nombre=n)


def ipc(d, f, *a):
    return lambda s: s.pide(destino=d, funcion=f, args=list(a))


def orden(*cmd):
    return lambda s: s.pide(op="orden", cmd=list(cmd))


def medio(vk):
    def f(_s):
        u32.keybd_event(vk, 0, 0, 0)
        u32.keybd_event(vk, 0, 2, 0)
    return f


def ir(v):
    return lambda s: s.pide(op="hypr", texto=f'hl.dsp.focus({{ workspace = "{v}" }})')


def llevar(v):
    return lambda s: s.pide(op="hypr", texto=f'hl.dsp.window.move({{ workspace = "{v}" }})')


def acomodo(que, *a):
    return lambda s: s.mesa.accion(que, *a)


# Los mismos de end-4 y la colección (config/hypr/hyprland/keybinds.lua y custom/keybinds.lua)
LINUX = {
    "S+Tab": g("overviewWorkspacesToggle"), "S+V": g("overviewClipboardToggle"), "S+Punto": g("overviewEmojiToggle"),
    "S+A": g("sidebarLeftToggle"), "S+B": g("sidebarLeftToggle"), "S+O": g("sidebarLeftToggle"), "S+A+A": g("sidebarLeftToggleDetach"),
    "S+N": g("sidebarRightToggle"), "S+Diagonal": g("cheatsheetToggle"), "S+K": g("oskToggle"), "S+M": g("mediaControlsToggle"),
    "S+G": g("overlayToggle"), "S+J": g("barToggle"), "C+S+T": g("wallpaperSelectorToggle"), "C+S+A+T": g("wallpaperSelectorRandom"),
    "C+S+M+D": g("toggleLightDark"), "S+M+S": g("regionScreenshot"), "S+M+A": g("regionSearch"), "S+M+X": g("regionOcr"),
    "S+M+T": g("screenTranslate"), "S+M+R": g("regionRecord"), "S+A+R": g("regionRecord"), "S+M+C": orden("hyprpicker", "-a"),
    "S+Z": ipc("menuApps", "toggle"), "S+A+P": ipc("spotify", "toggle"), "S+A+V": ipc("pozolphone", "portapapeles"),
    "S+M+W": orden("sh", "abrir-fondos.sh", "alternar"),
    "S+M+N": medio(0xB0), "S+M+B": medio(0xB1), "S+M+P": medio(0xB3), "S+M+M": medio(0xAD), "S+A+M": orden("wpctl", "set-mute", "@DEFAULT_SOURCE@", "toggle"),
    "S+Izq": acomodo("foco", "l"), "S+Der": acomodo("foco", "r"), "S+Arr": acomodo("foco", "u"), "S+Aba": acomodo("foco", "d"),
    "S+M+Izq": acomodo("mover", "l"), "S+M+Der": acomodo("mover", "r"), "S+M+Arr": acomodo("mover", "u"), "S+M+Aba": acomodo("mover", "d"),
    "S+A+Izq": acomodo("mover", "l"), "S+A+Der": acomodo("mover", "r"), "S+A+Arr": acomodo("fijo", 1), "S+A+Aba": acomodo("fijo", -1),
    "S+Q": acomodo("cerrar"), "S+A+Esp": acomodo("flotar"), "S+D": acomodo("maximizar"), "S+F": acomodo("completa"), "S+P": acomodo("fijar"),
    "S+PuntoComa": acomodo("ancho", -0.1), "S+Comilla": acomodo("ancho", 0.1),
    "C+S+Izq": ir("r-1"), "C+S+Der": ir("r+1"), "S+RePag": ir("r-1"), "S+AvPag": ir("r+1"), "S+M+RePag": llevar("r-1"), "S+M+AvPag": llevar("r+1"),
    **{f"S+{i % 10}": ir(i) for i in range(1, 11)}, **{f"S+N{i % 10}": ir(i) for i in range(1, 11)},
    **{f"S+A+{i % 10}": llevar(i) for i in range(1, 11)},
    "S+Enter": terminal, "S+T": terminal, "C+A+T": terminal, "S+E": app("explorer.exe"), "S+C": editor, "S+X": app("notepad.exe"),
    "S+W": lambda s: webbrowser.open("https://www.google.com"), "S+I": lambda s: s.pide(op="orden", cmd=["qs", "-p", str(s.interfaz / "qs/settings.qml")]), "C+S+V": app("ms-settings:apps-volume"),
    "S+M+L": lambda s: subprocess.run(["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"]),
}
SIEMPRE = {"C+S+A+V": lambda s: s.siguiente_modo(), "C+S+A+Q": lambda s: s.pide(op="salir")}           # en los dos juegos de atajos
REPITE = {"S+PuntoComa", "S+Comilla"}


def combo(vk, scan, m):
    base = FISICA.get(scan) or NOMBRE.get(vk)
    return base and "+".join([x for x in ("C", "S", "A", "M") if x in m] + [base])


class Mesa:
    """Acomodo de las ventanas de verdad. Mosaico = dwindle de Hyprland; desplazables = una columna por ventana."""
    HUECO = 6
    FIJOS = (1 / 3, 0.5, 2 / 3, 1.0)

    def __init__(self, dueno):
        self.modo, self.dueno, self.orden, self.partes, self.anchos = "clasicas", dueno, {}, {}, {}
        self.sueltas, self.no, self.antes, self.x0, self.llenas = set(), set(), {}, {}, {}
        self.puesto = {}

    # -- datos --
    def lista(self):
        return [v for v in win.ventanas(self.dueno) if v["aqui"] and not v["min"]]

    def monitor(self, h):
        return u32.MonitorFromWindow(w.HWND(h), 2)

    @staticmethod
    def area(m, trabajo=True):
        class MI(ctypes.Structure):
            _fields_ = [("cb", w.DWORD), ("m", w.RECT), ("t", w.RECT), ("f", w.DWORD)]
        i = MI(cb=ctypes.sizeof(MI))
        u32.GetMonitorInfoW(w.HMONITOR(m), ctypes.byref(i))
        r = i.t if trabajo else i.m
        return r.left, r.top, r.right - r.left, r.bottom - r.top

    def sirve(self, v):
        h = v["h"]
        if h in self.sueltas or h in self.no or h in self.llenas or v["max"] or v["marco"][0] <= -30000 or v["clase"] in ("textinputhost", "applicationframehost_vacia"):
            return False
        return bool(u32.GetWindowLongPtrW(w.HWND(h), -16) & 0x40000)          # solo las que cambian de tamaño

    # -- acomodo --
    def acomodar(self):
        if self.modo == "clasicas":
            return
        activa, vivas = u32.GetForegroundWindow(), {}
        for v in self.lista():
            if self.sirve(v):
                vivas.setdefault(self.monitor(v["h"]), {})[v["h"]] = v
        for m, vs in vivas.items():
            o = [h for h in self.orden.get(m, []) if u32.IsWindow(w.HWND(h)) and not any(h in x for k, x in vivas.items() if k != m)]
            for h in vs:
                if h not in o:
                    i = o.index(activa) + 1 if activa in o else o.index(self.ult) + 1 if getattr(self, "ult", None) in o else len(o)
                    o.insert(i, h)
            self.orden[m] = o
            aqui = [h for h in o if h in vs]
            (self.dwindle if self.modo == "mosaico" else self.columnas)(m, aqui, activa)
        if activa:
            self.ult = activa

    def dwindle(self, m, hs, _a):
        g = self.HUECO
        x, y, an, al = self.area(m)
        x, y, an, al = x + g, y + g, an - 2 * g, al - 2 * g
        for i, h in enumerate(hs):
            if i == len(hs) - 1:
                self.pon(h, x, y, an, al)
                break
            p = self.partes.get(h, 0.5)
            if an >= al:
                a = round((an - g) * p)
                self.pon(h, x, y, a, al)
                x, an = x + a + g, an - a - g
            else:
                a = round((al - g) * p)
                self.pon(h, x, y, an, a)
                y, al = y + a + g, al - a - g

    def columnas(self, m, hs, activa):
        g = self.HUECO
        x, y, an, al = self.area(m)
        pos, lugar = 0, {}
        for h in hs:
            a = an - 2 * g if len(hs) == 1 else round((an - g) * self.anchos.get(h, 0.5)) - g
            lugar[h] = (pos, a)
            pos += a + g
        off, total = self.x0.get(m, 0), pos + g
        if activa in lugar:                                  # la columna con foco siempre se ve entera
            p, a = lugar[activa]
            off = min(off, p)
            off = max(off, p + a + 2 * g - an)
        off = max(0, min(off, total - an))
        self.x0[m] = off
        vx, vw = u32.GetSystemMetrics(76), u32.GetSystemMetrics(78)
        for h, (p, a) in lugar.items():
            xx = x + g + p - off
            if xx + a <= x:                                  # fuera de vista: más allá de todos los monitores
                xx = min(xx, vx - a - 50)
            elif xx >= x + an:
                xx = max(xx, vx + vw + 50)
            self.pon(h, xx, y + g, a, al - 2 * g)

    def pon(self, h, x, y, an, al):
        if h not in self.antes:
            self.antes[h] = self.lugar(h)
        if self.puesto.get(h) == (x, y, an, al) == win.marco(w.HWND(h)):
            return
        r = w.RECT()
        u32.GetWindowRect(w.HWND(h), ctypes.byref(r))
        mx, my, ma, ml = win.marco(w.HWND(h))
        iz, ar, de, ab = mx - r.left, my - r.top, r.right - mx - ma, r.bottom - my - ml
        self.puesto[h] = (x, y, an, al)
        if not u32.SetWindowPos(w.HWND(h), None, x - iz, y - ar, an + iz + de, al + ar + ab, 0x4214 | 0x10):
            self.no.add(h)                                  # ventana de administrador: Windows no deja moverla

    # -- volver a como estaba --
    @staticmethod
    def lugar(h):
        b = (w.UINT * 11)()
        b[0] = 44
        u32.GetWindowPlacement(w.HWND(h), b)
        return list(b)

    def devolver(self):
        for h, l in self.antes.items():
            if u32.IsWindow(w.HWND(h)) and h not in self.no:
                b = (w.UINT * 11)(*l)
                if u32.IsIconic(w.HWND(h)):
                    b[2] = 7
                else:
                    b[2] = 4 if l[2] == 1 else l[2]
                u32.SetWindowPlacement(w.HWND(h), b)
        for h in list(self.llenas):
            self.completa(h)
        self.antes, self.puesto, self.orden, self.x0 = {}, {}, {}, {}

    def cambiar(self, modo):
        if modo == self.modo:
            return
        self.modo = modo
        if modo == "clasicas":
            self.devolver()
        else:
            self.puesto, self.x0 = {}, {}
            self.acomodar()

    # -- acciones --
    def vecina(self, h, d):
        """La ventana más cercana hacia un lado."""
        x, y, an, al = win.marco(w.HWND(h))
        cx, cy, mejor = x + an / 2, y + al / 2, None
        for v in self.lista():
            if v["h"] == h:
                continue
            a, b, c, e = v["marco"]
            dx, dy = a + c / 2 - cx, b + e / 2 - cy
            va = {"l": -dx, "r": dx, "u": -dy, "d": dy}[d]
            lado = abs(dy if d in "lr" else dx)
            if va > 8 and (mejor is None or va + 2 * lado < mejor[0]):
                mejor = (va + 2 * lado, v["h"])
        return mejor and mejor[1]

    def fila(self, h):
        return next((o for o in self.orden.values() if h in o), None)

    def accion(self, que, *a):
        h = u32.GetForegroundWindow()
        if win.pid(h) == self.dueno or not win.es_app(h, self.dueno):
            h = next((v["h"] for v in self.lista()), 0)
        if not h:
            return
        H, o = w.HWND(h), self.fila(h)
        if que == "foco":
            if self.modo == "desplazables" and a[0] in "lr" and o:
                vis = [x for x in o if any(v["h"] == x for v in self.lista()) and x not in self.sueltas]
                i = vis.index(h) + (1 if a[0] == "r" else -1) if h in vis else -1
                n = vis[i] if 0 <= i < len(vis) else None
            else:
                n = self.vecina(h, a[0])
            if n:
                win.activar(n)
                self.ult = n
        elif que == "mover":
            if self.modo == "clasicas":                      # como Win+flecha: media pantalla
                x, y, an, al = self.area(self.monitor(h))
                if u32.IsZoomed(H):
                    u32.ShowWindow(H, 9)
                self.suelta_en(h, {"l": (x, y, an // 2, al), "r": (x + an // 2, y, an - an // 2, al), "u": (x, y, an, al // 2),
                                   "d": (x, y + al // 2, an, al - al // 2)}[a[0]])
                return
            if not o:
                return
            if self.modo == "desplazables":
                i = o.index(h)
                n = o[i + (1 if a[0] in "rd" else -1)] if 0 <= i + (1 if a[0] in "rd" else -1) < len(o) else None
            else:
                n = self.vecina(h, a[0])
            if n in o:
                i, j = o.index(h), o.index(n)
                o[i], o[j] = n, h
        elif que == "cerrar":
            win.cerrar(h)
        elif que == "flotar":
            self.sueltas ^= {h}
            if h in self.sueltas and h in self.antes:
                b = (w.UINT * 11)(*self.antes.pop(h))
                u32.SetWindowPlacement(H, b)
                self.puesto.pop(h, None)
        elif que == "maximizar":
            u32.ShowWindow(H, 9 if u32.IsZoomed(H) else 3)
        elif que == "completa":
            self.completa(h)
        elif que == "fijar":
            arriba = u32.GetWindowLongPtrW(H, -20) & 8
            u32.SetWindowPos(H, w.HWND(-2 if arriba else -1), 0, 0, 0, 0, 0x13)
            self.sueltas.add(h)
        elif que == "ancho":
            if self.modo == "desplazables":
                self.anchos[h] = max(0.1, min(1.0, self.anchos.get(h, 0.5) + a[0]))
            elif o:
                i = o.index(h)
                nodo, s = (h, 1) if i < len(o) - 1 else (o[i - 1], -1)
                self.partes[nodo] = max(0.1, min(0.9, self.partes.get(nodo, 0.5) + s * a[0]))
        elif que == "fijo":
            if self.modo == "desplazables":
                n = min(range(4), key=lambda i: abs(self.FIJOS[i] - self.anchos.get(h, 0.5)))
                self.anchos[h] = self.FIJOS[max(0, min(3, n + a[0]))]
        self.acomodar()

    def suelta_en(self, h, r):
        self.pon(h, *r)
        self.antes.pop(h, None) if self.modo == "clasicas" else None
        self.puesto.pop(h, None)

    def completa(self, h):
        H = w.HWND(h)
        if h in self.llenas:
            estilo, l = self.llenas.pop(h)
            u32.SetWindowLongPtrW(H, -16, estilo)
            u32.SetWindowPos(H, None, 0, 0, 0, 0, 0x37)
            u32.SetWindowPlacement(H, (w.UINT * 11)(*l))
            return
        estilo = u32.GetWindowLongPtrW(H, -16)
        self.llenas[h] = (estilo, self.lugar(h))
        u32.SetWindowLongPtrW(H, -16, estilo & ~0xC40000)
        x, y, an, al = self.area(self.monitor(h), False)
        if not u32.SetWindowPos(H, None, x, y, an, al, 0x24):
            self.llenas.pop(h)

    def solto(self, h):
        """Terminó de arrastrar o estirar una ventana con el ratón."""
        o = self.fila(h)
        if self.modo == "clasicas" or not o or h in self.sueltas or h not in self.puesto:
            return
        x, y, an, al = win.marco(w.HWND(h))
        px, py, pa, pl = self.puesto[h]
        if abs(an - pa) > 8 or abs(al - pl) > 8:
            _, _, ta, _ = self.area(self.monitor(h))
            if self.modo == "desplazables":
                self.anchos[h] = max(0.1, min(1.0, an / ta))
            elif o.index(h) < len(o) - 1:
                p = self.partes.get(h, 0.5)
                self.partes[h] = max(0.1, min(0.9, p * (an / pa if abs(an - pa) > abs(al - pl) else al / pl)))
        else:
            c = w.POINT()
            u32.GetCursorPos(ctypes.byref(c))
            for n in o:
                a = self.puesto.get(n)
                if n != h and a and a[0] <= c.x < a[0] + a[2] and a[1] <= c.y < a[1] + a[3]:
                    i, j = o.index(h), o.index(n)
                    o[i], o[j] = n, h
                    break
        self.puesto.pop(h, None)
        self.acomodar()


class Escolta:
    def __init__(self, dueno, casa, tubo, interfaz):
        self.dueno, self.dir, self.tubo = dueno, Path(casa) / "config/lalo-widgets", tubo
        self.cola, self.mesa, self.atajos = queue.Queue(), Mesa(dueno), "windows"
        self.super = self.usada = False
        self.tapadas, self.raton, self.arrastre = set(), None, None
        self.interfaz = Path(interfaz)
        self.sucio, self.hilo = 0, k32.GetCurrentThreadId()
        self.f_kb, self.f_ms, self.f_ev = GANCHO(self.teclado), GANCHO(self.ratones), EVENTO(self.evento)
        self.h_kb = None

    # -- hablar con la interfaz --
    def pide(self, **d):
        for _ in range(3):
            try:
                with open(rf"\\.\pipe\{self.tubo}", "r+b", buffering=0) as f:
                    f.write((json.dumps(d) + "\n").encode())
                    return json.loads(f.readline() or b'""')
            except (OSError, ValueError):
                time.sleep(0.05)

    def leer(self):
        def uno(n, vale):
            try:
                t = (self.dir / n).read_text(encoding="utf-8-sig").strip()
            except OSError:
                t = ""
            return t if t in vale else vale[0]
        return uno("atajos", ("windows", "linux")), uno("ventanas", ("clasicas", "mosaico", "desplazables"))

    def siguiente_modo(self):
        m = ("clasicas", "mosaico", "desplazables")
        self.pide(op="orden", cmd=["sh", "ventanas.sh", m[(m.index(self.mesa.modo) + 1) % 3]])

    # -- ganchos (hilo principal; deben volver enseguida) --
    def teclado(self, n, wp, lp):
        if n == 0:
            k = ctypes.cast(lp, ctypes.POINTER(KB))[0]
            if (not k.flags & 0x10 or PRUEBA and k.vk != 0xE8) and self.tecla(k, wp in (0x100, 0x104)):
                return 1
        return u32.CallNextHookEx(None, n, wp, lp)

    def tecla(self, k, abajo):
        linux = self.atajos == "linux"
        if k.vk in (0x5B, 0x5C):
            if abajo:
                if not self.super:
                    self.super, self.usada = True, False
                    if linux:
                        self.cola.put(lambda s: s.pide(op="atajo", nombre="workspaceNumber", abajo=True))
                        self.raton = u32.SetWindowsHookExW(14, self.f_ms, k32.GetModuleHandleW(None), 0)
            elif self.super:
                self.super = False
                if self.raton:
                    u32.UnhookWindowsHookEx(self.raton)
                    self.raton = None
                if linux:
                    self.muda()                             # que Windows no abra su menú Inicio
                    self.cola.put(lambda s: s.pide(op="atajo", nombre="workspaceNumber", abajo=False))
                    if not self.usada:
                        self.cola.put(g("searchToggle"))
            return False
        if k.vk in (0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5):
            return False
        if not abajo:
            if k.vk in self.tapadas:
                self.tapadas.discard(k.vk)
                return True
            return False
        self.usada = True
        est = lambda v: u32.GetAsyncKeyState(v) & 0x8000                  # noqa: E731
        m = {x for x, v in (("C", 0x11), ("A", 0x12), ("M", 0x10)) if est(v)} | ({"S"} if self.super else set())
        if not m & {"S", "C"}:
            return False
        c = combo(k.vk, k.scan, m)
        f = SIEMPRE.get(c) or (LINUX.get(c) if linux else None)
        if not f:
            return False
        repetida = k.vk in self.tapadas
        self.tapadas.add(k.vk)
        self.muda()
        if not repetida or c in REPITE:
            self.cola.put(f)
        return True

    @staticmethod
    def muda():
        u32.keybd_event(0xE8, 0, 0, 0)
        u32.keybd_event(0xE8, 0, 2, 0)

    def ratones(self, n, wp, lp):
        if n == 0 and self.super and wp != 0x200:
            d = ctypes.cast(lp, ctypes.POINTER(MS))[0]
            if wp == 0x20A:
                self.usada = True
                arriba = ctypes.c_short(d.data >> 16).value > 0
                if u32.GetAsyncKeyState(0x10) & 0x8000:
                    self.cola.put(acomodo("foco", "l" if arriba else "r"))
                elif u32.GetAsyncKeyState(0x12) & 0x8000:
                    self.cola.put(llevar("r-1" if arriba else "r+1"))
                else:
                    self.cola.put(ir("r-1" if arriba else "r+1"))
                self.muda()
                return 1
            if wp in (0x201, 0x204):                         # Super + botón: mover o estirar desde cualquier parte
                self.usada = True
                self.muda()
                self.arrastre = wp
                threading.Thread(target=self.arrastra, args=(wp == 0x204,), daemon=True).start()
                return 1
            if wp in (0x202, 0x205) and self.arrastre:
                self.arrastre = None
                return 1
        return u32.CallNextHookEx(None, n, wp, lp)

    def arrastra(self, estira):
        p = w.POINT()
        u32.GetCursorPos(ctypes.byref(p))
        u32.WindowFromPoint.restype = w.HWND
        u32.WindowFromPoint.argtypes = [w.POINT]
        u32.GetAncestor.restype = w.HWND
        h = u32.GetAncestor(w.HWND(u32.WindowFromPoint(p)), 2)
        if not h or not win.es_app(h, self.dueno):
            return
        if u32.IsZoomed(w.HWND(h)):
            u32.ShowWindow(w.HWND(h), 9)
        r = w.RECT()
        u32.GetWindowRect(w.HWND(h), ctypes.byref(r))
        x0, y0, boton = p.x, p.y, 2 if estira else 1
        # El clic se le ocultó a Windows: el estado real se sabe por self.arrastre (o si se suelta Super)
        while self.arrastre and self.super:
            u32.GetCursorPos(ctypes.byref(p))
            dx, dy = p.x - x0, p.y - y0
            if estira:
                u32.SetWindowPos(w.HWND(h), None, 0, 0, max(160, r.right - r.left + dx), max(90, r.bottom - r.top + dy), 0x4016)
            else:
                u32.SetWindowPos(w.HWND(h), None, r.left + dx, r.top + dy, 0, 0, 0x4015)
            time.sleep(1 / 90)
        self.arrastre = None
        self.cola.put(lambda s: s.mesa.solto(h))

    def evento(self, _g, ev, h, obj, hijo, _hilo, _t):
        if not h or obj != 0 or hijo != 0 or self.mesa.modo == "clasicas":
            return
        if ev == 0x0B:                                       # terminó de mover o estirar
            self.cola.put(lambda s, h=h: s.mesa.solto(h))
        else:
            self.sucio = time.monotonic()

    # -- trabajo --
    def trabaja(self):
        u32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
        visto = visto_v = 0
        while True:
            try:
                f = self.cola.get(timeout=0.08)
                f(self)
            except queue.Empty:
                pass
            except Exception as e:                           # noqa: BLE001
                print("[escolta]", type(e).__name__, e, file=sys.stderr)
            ya = time.monotonic()
            if self.sucio and ya - self.sucio > 0.06:
                self.sucio = 0
                self.mesa.acomodar()
            if ya - visto > 0.4:
                visto = ya
                self.atajos, modo = self.leer()
                self.mesa.cambiar(modo)
                if (self.dir / "saliendo").exists():
                    (self.dir / "saliendo").unlink(missing_ok=True)
                    u32.PostThreadMessageW(self.hilo, 0x12, 0, 0)
                    return
            if ya - visto_v > 3:
                visto_v = ya
                self.mesa.acomodar()
                if not vivo(self.dueno):
                    u32.PostThreadMessageW(self.hilo, 0x12, 0, 0)
                    return

    def correr(self):
        atexit.register(self.mesa.devolver)
        self.h_kb = u32.SetWindowsHookExW(13, self.f_kb, k32.GetModuleHandleW(None), 0)
        if not self.h_kb:
            print("[escolta] sin atajos:", ctypes.get_last_error(), file=sys.stderr)
        for a, b in ((0x03, 0x03), (0x0B, 0x0B), (0x16, 0x17), (0x8001, 0x8003), (0x8017, 0x8018)):
            u32.SetWinEventHook(a, b, None, self.f_ev, 0, 0, 2)
        threading.Thread(target=self.trabaja, daemon=True).start()
        print("ESCOLTA", flush=True)
        m = w.MSG()
        while u32.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            pass
        u32.UnhookWindowsHookEx(self.h_kb)


def vivo(p):
    k32.OpenProcess.restype = w.HANDLE
    h = k32.OpenProcess(0x100000, False, p)
    if not h:
        return False
    r = k32.WaitForSingleObject(w.HANDLE(h), 0)
    k32.CloseHandle(w.HANDLE(h))
    return r == 0x102


if __name__ == "__main__":
    u32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    Escolta(int(sys.argv[1]), *sys.argv[2:5]).correr()
