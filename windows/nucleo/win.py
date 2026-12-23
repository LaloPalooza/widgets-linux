"""Win32 a mano (ctypes): lista de ventanas, iconos, miniaturas, barra de tareas y zonas reservadas."""
import ctypes
import os
import re
import sys
from ctypes import wintypes as w

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage

u32 = ctypes.WinDLL("user32", use_last_error=True)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
g32 = ctypes.WinDLL("gdi32")
dwm = ctypes.WinDLL("dwmapi")
s32 = ctypes.WinDLL("shell32")
ole = ctypes.WinDLL("ole32")
PROC = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
for f, a, r in ((u32.GetWindowLongPtrW, [w.HWND, ctypes.c_int], ctypes.c_ssize_t), (u32.GetWindow, [w.HWND, w.UINT], w.HWND),
                (u32.GetForegroundWindow, [], w.HWND), (u32.SetForegroundWindow, [w.HWND], w.BOOL), (u32.IsIconic, [w.HWND], w.BOOL),
                (u32.IsZoomed, [w.HWND], w.BOOL), (u32.ShowWindow, [w.HWND, ctypes.c_int], w.BOOL), (u32.IsWindowVisible, [w.HWND], w.BOOL),
                (u32.PostMessageW, [w.HWND, w.UINT, w.WPARAM, w.LPARAM], w.BOOL), (u32.GetWindowRect, [w.HWND, ctypes.POINTER(w.RECT)], w.BOOL),
                (u32.GetWindowTextW, [w.HWND, w.LPWSTR, ctypes.c_int], ctypes.c_int), (u32.GetClassNameW, [w.HWND, w.LPWSTR, ctypes.c_int], ctypes.c_int),
                (u32.FindWindowW, [w.LPCWSTR, w.LPCWSTR], w.HWND), (u32.FindWindowExW, [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR], w.HWND),
                (u32.GetWindowThreadProcessId, [w.HWND, ctypes.POINTER(w.DWORD)], w.DWORD), (u32.PrintWindow, [w.HWND, w.HDC, w.UINT], w.BOOL),
                (u32.GetWindowDC, [w.HWND], w.HDC), (u32.ReleaseDC, [w.HWND, w.HDC], ctypes.c_int), (g32.CreateCompatibleDC, [w.HDC], w.HDC),
                (g32.CreateCompatibleBitmap, [w.HDC, ctypes.c_int, ctypes.c_int], w.HBITMAP), (g32.SelectObject, [w.HDC, w.HGDIOBJ], w.HGDIOBJ),
                (g32.DeleteObject, [w.HGDIOBJ], w.BOOL), (g32.DeleteDC, [w.HDC], w.BOOL), (u32.MonitorFromWindow, [w.HWND, w.DWORD], w.HMONITOR),
                (dwm.DwmGetWindowAttribute, [w.HWND, w.DWORD, ctypes.c_void_p, w.DWORD], ctypes.c_long),
                (k32.OpenProcess, [w.DWORD, w.BOOL, w.DWORD], w.HANDLE), (k32.CloseHandle, [w.HANDLE], w.BOOL),
                (k32.QueryFullProcessImageNameW, [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)], w.BOOL)):
    f.argtypes, f.restype = a, r
OCULTAS = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Windows.UI.Core.CoreWindow", "XamlExplorerHostIslandWindow"}
_exe = {}


def texto(h):
    b = ctypes.create_unicode_buffer(512)
    u32.GetWindowTextW(h, b, 512)
    return b.value


def clase(h):
    b = ctypes.create_unicode_buffer(256)
    u32.GetClassNameW(h, b, 256)
    return b.value


def pid(h):
    d = w.DWORD()
    u32.GetWindowThreadProcessId(h, ctypes.byref(d))
    return d.value


def exe(p):
    if p not in _exe:
        r, h = "", k32.OpenProcess(0x1000, False, p)
        if h:
            n = w.DWORD(1024)
            b = ctypes.create_unicode_buffer(1024)
            if k32.QueryFullProcessImageNameW(h, 0, b, ctypes.byref(n)):
                r = b.value
            k32.CloseHandle(h)
        _exe[p] = r
        if len(_exe) > 400:
            _exe.pop(next(iter(_exe)))
    return _exe[p]


def marco(h):
    """Rectángulo visible (sin el borde invisible de Windows)."""
    r = w.RECT()
    if dwm.DwmGetWindowAttribute(h, 9, ctypes.byref(r), ctypes.sizeof(r)) != 0:
        u32.GetWindowRect(h, ctypes.byref(r))
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def cubierta(h):
    """1 si DWM la oculta (otro escritorio virtual o app suspendida)."""
    v = w.DWORD()
    dwm.DwmGetWindowAttribute(h, 14, ctypes.byref(v), 4)
    return v.value


def es_app(h, propio):
    if not u32.IsWindowVisible(h) or not texto(h) or clase(h) in OCULTAS or pid(h) == propio:
        return False
    e = u32.GetWindowLongPtrW(h, -20)
    if e & 0x80 and not e & 0x40000:                            # herramienta
        return False
    if u32.GetWindow(h, 4) and not e & 0x40000:                 # tiene dueña (diálogo)
        return False
    return cubierta(h) in (0, 2)                                # 2 = en otro escritorio virtual


def ventanas(propio=None):
    propio = os.getpid() if propio is None else propio
    lista = []

    def f(h, _):
        if es_app(h, propio):
            p = pid(h)
            x = exe(p)
            nombre = os.path.basename(x)[:-4].lower() if x.lower().endswith(".exe") else os.path.basename(x).lower()
            if nombre == "applicationframehost":                # app de la Store: el proceso real está dentro
                hijo = u32.FindWindowExW(h, None, "Windows.UI.Core.CoreWindow", None)
                if hijo:
                    p = pid(hijo)
                    x = exe(p)
                    nombre = os.path.basename(x)[:-4].lower()
            lista.append({"h": h, "titulo": texto(h), "clase": nombre, "exe": x, "pid": p, "marco": marco(h),
                          "min": bool(u32.IsIconic(h)), "max": bool(u32.IsZoomed(h)), "aqui": cubierta(h) == 0})
        return True
    u32.EnumWindows(PROC(f), 0)
    return lista


def activar(h):
    if u32.IsIconic(h):
        u32.ShowWindow(h, 9)
    u32.keybd_event(0xE8, 0, 0, 0)
    u32.keybd_event(0xE8, 0, 2, 0)
    u32.SetForegroundWindow(h)


def cerrar(h):
    u32.PostMessageW(h, 0x10, 0, 0)


def minimizar(h, si=True):
    u32.ShowWindow(h, 6 if si else 9)


def foto_ventana(h):
    if u32.IsIconic(h):
        return None
    r = w.RECT()
    u32.GetWindowRect(h, ctypes.byref(r))
    an, al = r.right - r.left, r.bottom - r.top
    if an <= 0 or al <= 0:
        return None
    dc = u32.GetWindowDC(h)
    m = g32.CreateCompatibleDC(dc)
    b = g32.CreateCompatibleBitmap(dc, an, al)
    antes = g32.SelectObject(m, b)
    u32.PrintWindow(h, m, 2)
    g32.SelectObject(m, antes)
    img = QImage.fromHBITMAP(int(b)) if hasattr(QImage, "fromHBITMAP") else None
    g32.DeleteObject(b)
    g32.DeleteDC(m)
    u32.ReleaseDC(h, dc)
    return img.scaled(800, 600, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation) if img else None


# ---------- iconos ----------
class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class GUID(ctypes.Structure):
    _fields_ = [("a", w.DWORD), ("b", w.WORD), ("c", w.WORD), ("d", ctypes.c_ubyte * 8)]

    def __init__(self, t):
        super().__init__()
        ole.CLSIDFromString(ctypes.c_wchar_p(t), ctypes.byref(self))


class DIB(ctypes.Structure):
    _fields_ = [("t", w.LONG), ("an", w.LONG), ("al", w.LONG), ("fila", w.LONG), ("pl", w.WORD), ("bpp", w.WORD), ("bits", ctypes.c_void_p)]


def icono(nombre, lado=96):
    """Icono de un .exe, un archivo o una app («shell:AppsFolder\\AUMID»)."""
    f = s32.SHCreateItemFromParsingName
    f.argtypes = [w.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)]
    p = ctypes.c_void_p()
    if f(nombre, None, ctypes.byref(GUID("{BCC18B79-BA16-442F-80C4-8A59C30C463B}")), ctypes.byref(p)) != 0 or not p:
        return None
    tabla = ctypes.cast(ctypes.cast(p, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    get = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, SIZE, ctypes.c_int, ctypes.POINTER(w.HBITMAP))(tabla[3])
    suelta = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(tabla[2])
    b = w.HBITMAP()
    r = get(p, SIZE(lado, lado), 0x4, ctypes.byref(b))           # SIIGBF_ICONONLY
    suelta(p)
    if r != 0 or not b:
        return None
    d = DIB()
    g32.GetObjectW(b, ctypes.sizeof(d), ctypes.byref(d))
    img = None
    if d.bits and d.bpp == 32:
        crudo = ctypes.string_at(d.bits, d.fila * abs(d.al))
        img = QImage(crudo, d.an, abs(d.al), d.fila, QImage.Format.Format_ARGB32_Premultiplied).copy()
        if d.al > 0:
            img = img.flipped(Qt.Orientation.Vertical) if hasattr(img, "flipped") else img.mirrored(False, True)
        arriba = QImage(img)
        img = arriba
    g32.DeleteObject(b)
    return img


# ---------- barra de tareas y zonas ----------
class APPBAR(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("h", w.HWND), ("msg", w.UINT), ("lado", w.UINT), ("r", w.RECT), ("l", w.LPARAM)]


s32.SHAppBarMessage.argtypes, s32.SHAppBarMessage.restype = [w.DWORD, ctypes.POINTER(APPBAR)], ctypes.c_size_t


def barras():
    lista, h = [u32.FindWindowW("Shell_TrayWnd", None)], None
    while True:
        h = u32.FindWindowExW(None, h, "Shell_SecondaryTrayWnd", None)
        if not h:
            return [x for x in lista if x]
        lista.append(h)


def barra_auto(si):
    """Pone (o quita) «ocultar automáticamente» en la barra de tareas. Devuelve cómo estaba."""
    d = APPBAR(cb=ctypes.sizeof(APPBAR), h=u32.FindWindowW("Shell_TrayWnd", None))
    antes = s32.SHAppBarMessage(4, ctypes.byref(d))
    d.l = (antes | 1) if si else (antes & ~1)
    s32.SHAppBarMessage(10, ctypes.byref(d))
    return bool(antes & 1)


def barra_ver(si):
    for h in barras():
        u32.ShowWindow(h, 5 if si else 0)


u32.CreateWindowExW.restype = w.HWND
u32.CreateWindowExW.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND, w.HMENU,
                                w.HINSTANCE, ctypes.c_void_p]
_franjas = {}


def zonas(por_monitor):
    """Reserva franjas como una barra de herramientas de Windows, así las ventanas maximizadas no las tapan.
    por_monitor: {(x, y, an, al): (izq, arriba, der, abajo)} en píxeles reales"""
    pide = {(*m, lado): g for m, f in por_monitor.items() for lado, g in enumerate(f) if g > 0}
    for k in [k for k in _franjas if k not in pide]:
        d = APPBAR(cb=ctypes.sizeof(APPBAR), h=_franjas.pop(k)[0])
        s32.SHAppBarMessage(1, ctypes.byref(d))
        u32.DestroyWindow(w.HWND(d.h))
    for k, g in pide.items():
        x, y, an, al, lado = k
        if k in _franjas and _franjas[k][1] == g:
            continue
        h = _franjas[k][0] if k in _franjas else u32.CreateWindowExW(0x80, "STATIC", "lalo-franja", 0x80000000, x, y, 1, 1, None, None, None, None)
        d = APPBAR(cb=ctypes.sizeof(APPBAR), h=h, msg=0x8001, lado=lado)
        if k not in _franjas:
            s32.SHAppBarMessage(0, ctypes.byref(d))
        d.r = w.RECT(x if lado != 2 else x + an - g, y if lado != 3 else y + al - g, x + an if lado != 0 else x + g, y + al if lado != 1 else y + g)
        s32.SHAppBarMessage(3, ctypes.byref(d))
        _franjas[k] = (h, g)


_fondos = {}


def cuidar_fondos():
    """Qt vuelve a subir su ventana al mostrarla: se devuelve debajo de los iconos."""
    for h, tras in list(_fondos.items()):
        if not u32.IsWindow(w.HWND(h)):
            del _fondos[h]
        elif u32.GetWindow(w.HWND(h), 3) != tras:
            u32.SetWindowPos(h, tras, 0, 0, 0, 0, 0x13)


def al_fondo(h, x, y, an, al):
    """Mete una ventana entre el fondo de Windows y los iconos (la misma técnica de Wallpaper Engine y Lively)."""
    u32.FindWindowExW.restype = u32.FindWindowW.restype = u32.SetParent.restype = w.HWND
    u32.FindWindowExW.argtypes = [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR]
    prog = u32.FindWindowW("Progman", None)
    r = ctypes.c_void_p()
    u32.SendMessageTimeoutW(w.HWND(prog), 0x052C, w.WPARAM(0xD), w.LPARAM(1), 0, 1000, ctypes.byref(r))
    iconos = u32.FindWindowExW(prog, None, "SHELLDLL_DefView", None)
    if iconos:                                              # Windows 11 24H2 y posteriores: todo cuelga de Progman
        padre, tras = prog, iconos
    else:
        padre, tras, a = None, 0, None
        while a := u32.FindWindowExW(None, a, "WorkerW", None):
            if u32.FindWindowExW(a, None, "SHELLDLL_DefView", None):
                padre = u32.FindWindowExW(None, a, "WorkerW", None)
                break
        if not padre:
            print("[fondos] no encontré la capa del escritorio", file=sys.stderr)
            return
    u32.SetWindowPos(h, -2, 0, 0, 0, 0, 0x13)               # «siempre encima» también cuenta entre ventanas hijas
    e = u32.GetWindowLongPtrW(h, -16)
    u32.SetWindowLongPtrW(h, -16, (e & ~0x80000000 | 0x40000000) & 0xFFFFFFFF)
    u32.SetWindowLongPtrW(h, -20, 0x80000 | 0x08000000 | 0x80)
    u32.SetLayeredWindowAttributes(w.HWND(h), 0, 255, 2)
    u32.SetParent(w.HWND(h), w.HWND(padre))
    _fondos[h] = tras
    print("[fondos] capa del escritorio:", clase(padre), "debajo de", clase(tras) if tras else "nada")
    u32.SetWindowPos(h, tras, x - u32.GetSystemMetrics(76), y - u32.GetSystemMetrics(77), an, al, 0x10 | 0x20 | 0x40)


def fondo_actual():
    b = ctypes.create_unicode_buffer(520)
    u32.SystemParametersInfoW(0x73, 520, b, 0)
    return b.value


def rampa(kelvin, gamma=1.0):
    """Luz nocturna: tabla de color del monitor (Windows no acepta tonos muy fuertes)."""
    import math
    t = max(1000, min(10000, kelvin)) / 100
    r = 255 if t <= 66 else 329.7 * (t - 60) ** -0.1332
    g = 99.47 * math.log(t) - 161.12 if t <= 66 else 288.12 * (t - 60) ** -0.0755
    b = 255 if t >= 66 else 0 if t <= 19 else 138.52 * math.log(t - 10) - 305.04
    c = [max(0, min(255, v)) / 255 * gamma for v in (r, g, b)]
    tabla = (w.WORD * 768)(*[min(65535, int(i * 257 * k)) for k in c for i in range(256)])
    dc = u32.GetDC(None)
    ok = g32.SetDeviceGammaRamp(w.HDC(dc), ctypes.byref(tabla))
    u32.ReleaseDC(None, dc)
    return bool(ok)


def nombre_limpio(t):
    return re.sub(r"[^a-z0-9]+", "", t.lower())
