#!/usr/bin/env python3
"""tareas.py para Windows: mismas órdenes y respuestas que el de Linux. Inicio = lo mismo que muestra el Administrador de tareas."""
import json
import os
import re
import sys
import time
import winreg
from pathlib import Path

import psutil

MODO = Path(os.environ["XDG_CONFIG_HOME"]) / "lalo-widgets/modo"
BASE = r"Software\Microsoft\Windows\CurrentVersion"
CU, LM = winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE
AJENO = "Es de otro usuario o del sistema: haría falta abrir como administrador"


def optimizado():
    try:
        return MODO.read_text().strip() != "normal"
    except OSError:
        return True


def emit(**d):
    print(json.dumps(d, ensure_ascii=False), flush=True)


def _yo():
    try:
        return psutil.Process().username()
    except (psutil.Error, OSError):
        return os.environ.get("USERDOMAIN", "") + "\\" + os.environ.get("USERNAME", "")


def procesos():
    n, antes, cuando, yo = psutil.cpu_count() or 1, {}, time.time(), _yo()
    fijos = {}                                              # usuario y comando: caros, se leen una vez por proceso
    while True:
        lista, vistos, ahora = [], {}, time.time()
        pasado = max(0.1, ahora - cuando)
        for p in psutil.process_iter():
            try:
                i = p.as_dict(["pid", "name", "cpu_times", "num_threads", "memory_info", "create_time"])
            except (psutil.Error, OSError):                 # terminó mientras se leía, o es de un servicio protegido
                continue
            if i["pid"] in (0, 4) or not i["cpu_times"] or not i["memory_info"]:
                continue
            k = (i["pid"], i["create_time"])
            t = i["cpu_times"].user + i["cpu_times"].system
            vistos[k] = t
            if k not in fijos and time.time() - ahora > 1:  # hay procesos que tardan en contestar: el resto, en la siguiente vuelta
                u, cmd = "", ""
            elif k not in fijos:
                try:
                    u = p.username()
                except (psutil.Error, OSError):
                    u = "Sistema"
                try:
                    cmd = " ".join(p.cmdline())[:300]
                except (psutil.Error, OSError):
                    cmd = ""
                fijos[k] = (u, cmd)
            u, cmd = fijos.get(k, ("", ""))
            try:
                nice = 10 if p.nice() in (psutil.IDLE_PRIORITY_CLASS, psutil.BELOW_NORMAL_PRIORITY_CLASS) else 0
            except (psutil.Error, OSError):
                nice = 0
            lista.append({"pid": i["pid"], "nombre": (i["name"] or "?").removesuffix(".exe"), "usuario": u.split("\\")[-1], "mio": u == yo,
                          "cpu": round(100 * (t - antes.get(k, t)) / pasado / n, 1), "ram": i["memory_info"].rss,
                          "hilos": i["num_threads"] or 0, "nice": nice, "cmd": cmd})
        if antes:
            emit(procesos=lista, nucleos=n)
        fijos = {k: v for k, v in fijos.items() if k in vistos}
        antes, cuando = vistos, ahora
        time.sleep(3 if optimizado() else 2)


def senal(pid, cual):
    """TERM pide cerrar la ventana (como la X); si no tiene ventana, o con KILL, termina el proceso."""
    try:
        p = psutil.Process(int(pid))
        if cual != "KILL" and cerrar_ventanas(p.pid):
            return emit(ok=True, mensaje=f"Se le pidió cerrar ({pid})")
        p.kill()
        emit(ok=True, mensaje=("Cierre forzado" if cual == "KILL" else "Tarea finalizada") + f" ({pid})")
    except psutil.AccessDenied:
        emit(error=AJENO)
    except (psutil.Error, ValueError):
        emit(error="El proceso ya no existe")


def cerrar_ventanas(pid):
    import ctypes
    from ctypes import wintypes as w
    u, n = ctypes.WinDLL("user32"), [0]
    u.GetWindow.restype = w.HWND

    def f(h, _):
        d = w.DWORD()
        u.GetWindowThreadProcessId(w.HWND(h), ctypes.byref(d))
        if d.value == pid and u.IsWindowVisible(w.HWND(h)) and not u.GetWindow(w.HWND(h), 4):
            u.PostMessageW(w.HWND(h), 0x10, 0, 0)
            n[0] += 1
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)(f), 0)
    return n[0]


def prioridad(pid):
    try:
        psutil.Process(int(pid)).nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
        emit(ok=True, mensaje=f"Prioridad baja ({pid})")
    except psutil.AccessDenied:
        emit(error=AJENO)
    except (psutil.Error, ValueError):
        emit(error="El proceso ya no existe")


def ubicacion(pid):
    try:
        emit(ok=True, carpeta=str(Path(psutil.Process(int(pid)).exe()).parent))
    except (psutil.Error, OSError, ValueError):
        emit(error="No se puede leer la ubicación (proceso del sistema o terminado)")


def _activo(raiz, tipo, nombre):
    try:
        with winreg.OpenKey(raiz, rf"{BASE}\Explorer\StartupApproved\{tipo}") as k:
            return not winreg.QueryValueEx(k, nombre)[0][0] & 1
    except (OSError, IndexError, TypeError):
        return True


def _run(raiz, tipo, ruta, vista=0):
    r = []
    try:
        with winreg.OpenKey(raiz, ruta, 0, winreg.KEY_READ | vista) as k:
            for i in range(winreg.QueryInfoKey(k)[1]):
                nombre, cmd, _ = winreg.EnumValue(k, i)
                if nombre:
                    yo = raiz == CU
                    r.append({"id": f"{'cu' if yo else 'lm'}:{tipo}:{nombre}", "fuente": "Inicio de Windows" if yo else "Todos los usuarios",
                              "nombre": nombre, "detalle": str(cmd), "icono": "", "activo": _activo(raiz, tipo, nombre), "editable": yo,
                              "motivo": "" if yo else "Es de todos los usuarios: cámbialo en el Administrador de tareas de Windows"})
    except OSError:
        pass
    return r


def _carpeta(raiz, base):
    yo, r = raiz == CU, []
    d = Path(base) / r"Microsoft\Windows\Start Menu\Programs\Startup"
    for f in sorted(d.glob("*")) if d.is_dir() else []:
        if f.name.lower() != "desktop.ini":
            r.append({"id": f"{'cu' if yo else 'lm'}:StartupFolder:{f.name}", "fuente": "Carpeta Inicio", "nombre": f.stem, "detalle": str(f),
                      "icono": "", "activo": _activo(raiz, "StartupFolder", f.name), "editable": yo,
                      "motivo": "" if yo else "Es de todos los usuarios: cámbialo en el Administrador de tareas de Windows"})
    return r


def lista_inicio():
    return (_run(CU, "Run", BASE + r"\Run") + _carpeta(CU, os.environ["APPDATA"]) + _run(LM, "Run", BASE + r"\Run", winreg.KEY_WOW64_64KEY)
            + _run(LM, "Run32", BASE + r"\Run", winreg.KEY_WOW64_32KEY) + _carpeta(LM, os.environ["ProgramData"]))


def inicio():
    emit(inicio=lista_inicio())


def inicio_poner(ident, valor):
    m = re.fullmatch(r"cu:(Run|StartupFolder):(.+)", ident)
    if not m or not any(e["id"] == ident for e in lista_inicio()):
        return emit(error="Entrada desconocida o protegida")
    activo = valor in ("1", "true", "si", "sí")
    try:
        with winreg.CreateKey(CU, rf"{BASE}\Explorer\StartupApproved\{m[1]}") as k:
            fecha = int((time.time() + 11644473600) * 1e7).to_bytes(8, "little")
            winreg.SetValueEx(k, m[2], 0, winreg.REG_BINARY, b"\2" + bytes(11) if activo else b"\3\0\0\0" + fecha)
        emit(ok=True, mensaje="Se aplica al próximo inicio de sesión")
    except OSError as e:
        emit(error=str(e))


def main(a):
    o = {"procesos": (procesos, 0), "senal": (senal, 2), "prioridad": (prioridad, 1), "ubicacion": (ubicacion, 1),
         "inicio": (inicio, 0), "inicio-poner": (inicio_poner, 2)}
    if not a or a[0] not in o or len(a) - 1 != o[a[0]][1]:
        emit(error="Uso: " + ", ".join(o))
        return 2
    try:
        o[a[0]][0](*a[1:])
    except (BrokenPipeError, KeyboardInterrupt):
        pass
    except OSError as e:
        print("tareas.py:", repr(e), file=sys.stderr)
        emit(error=str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
