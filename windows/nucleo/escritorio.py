"""Lo que se cambia en Windows mientras la interfaz está abierta, y cómo se devuelve.

  python -m nucleo.escritorio guardia PID CASA     espera a que muera la interfaz y devuelve la barra de tareas
  python -m nucleo.escritorio restaurar CASA       devuelve todo (barra, fondo, tema): lo usa el desinstalador"""
import ctypes
import json
import subprocess
import sys
import winreg
from ctypes import wintypes as w
from pathlib import Path

TEMA = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"


def _reg(n):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, TEMA) as k:
            return winreg.QueryValueEx(k, n)[0]
    except OSError:
        return None


def guardar_antes(casa):
    """Una sola vez, antes de tocar nada: cómo estaba Windows."""
    from . import win
    f = Path(casa) / "windows-antes.json"
    if f.exists():
        return
    d = win.APPBAR(cb=ctypes.sizeof(win.APPBAR))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"auto": bool(win.s32.SHAppBarMessage(4, ctypes.byref(d)) & 1), "fondo": win.fondo_actual(),
                             "tema": {n: _reg(n) for n in ("AppsUseLightTheme", "SystemUsesLightTheme")}}), encoding="utf-8")


def devolver_barra(casa):
    from . import win
    try:
        antes = json.loads((Path(casa) / "windows-antes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        antes = {"auto": False}
    win.barra_ver(True)
    win.barra_auto(True)                                   # el cambio obliga a Windows a recalcular el área de trabajo
    win.barra_auto(antes["auto"])
    r = w.RECT()
    for x, y, an, al, primario in monitores():             # por si no la recalcula: pantalla completa menos su barra
        alto = 0
        for h in win.barras():
            u = w.RECT()
            win.u32.GetWindowRect(h, ctypes.byref(u))
            if not antes["auto"] and x <= u.left < x + an and y <= u.top < y + al and u.right - u.left > u.bottom - u.top:
                alto = u.bottom - u.top
        r = w.RECT(x, y, x + an, y + al - alto)
        win.u32.SystemParametersInfoW(0x2F, 0, ctypes.byref(r), 2)
    return antes


def monitores():
    from . import win
    lista = []

    class MI(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("m", w.RECT), ("t", w.RECT), ("f", w.DWORD)]

    def f(h, _dc, _r, _l):
        i = MI(cb=ctypes.sizeof(MI))
        win.u32.GetMonitorInfoW(w.HMONITOR(h), ctypes.byref(i))
        lista.append((i.m.left, i.m.top, i.m.right - i.m.left, i.m.bottom - i.m.top, bool(i.f & 1)))
        return True
    P = ctypes.WINFUNCTYPE(w.BOOL, w.HMONITOR, w.HDC, ctypes.POINTER(w.RECT), w.LPARAM)
    win.u32.EnumDisplayMonitors(None, None, P(f), 0)
    return lista


def restaurar(casa):
    antes = devolver_barra(casa)
    u = ctypes.WinDLL("user32")
    if antes.get("fondo") is not None:
        u.SystemParametersInfoW(0x14, 0, antes["fondo"], 3)
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, TEMA) as k:
        for n, v in (antes.get("tema") or {}).items():
            if v is None:
                try:
                    winreg.DeleteValue(k, n)
                except OSError:
                    pass
            else:
                winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, v)
    u.SendNotifyMessageW(0xFFFF, 0x1A, 0, "ImmersiveColorSet")
    g = ctypes.WinDLL("gdi32")                             # luz nocturna: tabla de color normal
    tabla, dc = (w.WORD * 768)(*[i * 257 for _ in range(3) for i in range(256)]), u.GetDC(None)
    g.SetDeviceGammaRamp(w.HDC(dc), ctypes.byref(tabla))
    u.ReleaseDC(None, dc)


class Arreglos:
    def __init__(self, capas, globo, casa):
        from PySide6.QtCore import QTimer
        import os
        self.capas, self.casa, self.zonas = capas, casa, {}
        guardar_antes(casa)
        subprocess.Popen([sys.executable, "-m", "nucleo.escritorio", "guardia", str(os.getpid()), str(casa)],
                         cwd=str(Path(__file__).resolve().parent.parent), creationflags=0x08000008)
        capas.al_reservar = self.reservar
        self.t = QTimer(interval=1500)
        self.t.timeout.connect(self.cuidar)
        self.t.start()
        self.cuidar()

    def cuidar(self):
        """El Explorador puede reiniciarse o volver a mostrar su barra."""
        from . import win
        if any(win.u32.IsWindowVisible(h) for h in win.barras()):
            win.barra_auto(True)
            win.barra_ver(False)
            self.aplicar()
        elif self.zonas:
            r = w.RECT()
            win.u32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
            p = next((z for z in self.zonas if z[0] == 0 and z[1] == 0), None)
            if p:
                iz, ar, de, ab = self.zonas[p]
                if (r.left, r.top, r.right, r.bottom) != (iz, ar, p[2] - de, p[3] - ab):
                    self.aplicar()

    def reservar(self, reserva):
        from PySide6.QtGui import QGuiApplication
        self.zonas = {}
        for s in QGuiApplication.screens():
            g, k = s.geometry(), s.devicePixelRatio()
            f = reserva.get(s.name(), [0] * 4)
            self.zonas[(g.x(), g.y(), round(g.width() * k), round(g.height() * k))] = tuple(round(v * k) for v in f)
        self.aplicar()

    def aplicar(self):
        from . import win
        if self.zonas:
            win.zonas(self.zonas)

    def deshacer(self):
        self.t.stop()
        devolver_barra(self.casa)


if __name__ == "__main__":
    if sys.argv[1] == "guardia":
        k = ctypes.WinDLL("kernel32")
        k.OpenProcess.restype = w.HANDLE
        h = k.OpenProcess(0x100000, False, int(sys.argv[2]))
        if h:
            k.WaitForSingleObject(w.HANDLE(h), 0xFFFFFFFF)
        devolver_barra(sys.argv[3])
    elif sys.argv[1] == "restaurar":
        restaurar(sys.argv[2])
