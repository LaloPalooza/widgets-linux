#!/usr/bin/env python3
"""sistema.py para Windows: mismos mensajes que el de Linux (un JSON por línea). Extraer discos usa la opción «Expulsar» de Windows."""
import ctypes
import json
import os
import subprocess
import sys
import threading
import time
import winreg
from ctypes import wintypes as w
from pathlib import Path

import psutil

MODO = Path(os.environ["XDG_CONFIG_HOME"]) / "lalo-widgets/modo"
LOCK = threading.Lock()
SIN = {"creationflags": 0x08000000}


def optimizado():
    try:
        return MODO.read_text().strip() != "normal"
    except OSError:
        return True


def emit(**d):
    with LOCK:
        print(json.dumps(d), flush=True)


def ps(guion, espera=25):
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + guion], capture_output=True, timeout=espera, **SIN)
    return r.stdout.decode("utf-8", "replace").strip()


def info():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
        m = winreg.QueryValueEx(k, "ProcessorNameString")[0]
    m = " ".join(m.replace("(R)", "").replace("(TM)", "").replace(" CPU", "").split())
    f = psutil.cpu_freq()
    return {"model": m, "maxGhz": round((f.max or f.current) / 1000, 2) if f else None}


def cpu():
    hilos = psutil.cpu_percent(percpu=True)
    f = psutil.cpu_freq()
    g = round(f.current / 1000, 2) if f else None
    return {"total": round(sum(hilos) / max(1, len(hilos)), 1), "threads": [{"use": x, "ghz": g} for x in hilos]}


class Procesos:
    def __init__(self):
        self.antes, self.cuando = {}, time.time()

    def leer(self, n):
        ahora, vistos, grupos, cuantos, hilos = time.time(), {}, {}, 0, 0
        pasado = max(0.1, ahora - self.cuando)
        for p in psutil.process_iter(["pid", "name", "cpu_times", "num_threads", "memory_info"]):
            i = p.info
            if i["pid"] == 0:
                continue
            cuantos += 1
            hilos += i["num_threads"] or 0
            if not i["cpu_times"] or not i["memory_info"]:
                continue
            t = i["cpu_times"].user + i["cpu_times"].system
            vistos[i["pid"]] = t
            nombre = (i["name"] or "?").removesuffix(".exe")
            g = grupos.setdefault(nombre, {"name": nombre, "cpu": 0.0, "threads": 0, "ram": 0, "count": 0})
            g["cpu"] += 100 * (t - self.antes.get(i["pid"], t)) / pasado / n
            g["threads"] += i["num_threads"] or 0
            g["ram"] += i["memory_info"].rss
            g["count"] += 1
        primero, self.antes, self.cuando = not self.antes, vistos, ahora
        top = [] if primero else sorted(grupos.values(), key=lambda g: (-g["cpu"], -g["ram"]))[:5]
        for g in top:
            g["cpu"] = round(g["cpu"], 1)
        return {"top": top, "processes": cuantos, "threads": hilos}


class Lentos:
    """Temperaturas, batería y discos: consultas lentas (WMI) en otro hilo para no detener los números rápidos."""
    def __init__(self):
        self.temps, self.bat, self.fijo = [], None, None
        threading.Thread(target=self.hilo, daemon=True).start()

    def hilo(self):
        while True:
            t = []
            try:
                # Windows solo da la temperatura de la placa, y casi siempre pide administrador; la de NVIDIA sí se puede leer
                x = ps("(Get-CimInstance -Namespace root/cimv2 Win32_PerfFormattedData_Counters_ThermalZoneInformation "
                       "-ErrorAction SilentlyContinue).Temperature")
                t = [{"group": "Placa", "label": f"zona {i + 1}", "c": round(float(v) - 273.15, 1), "max": 100}
                     for i, v in enumerate(x.split()) if v.isdigit() and 280 < int(v) < 400]
            except (subprocess.SubprocessError, OSError, ValueError):
                pass
            try:
                r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"], capture_output=True,
                                   text=True, timeout=5, **SIN)
                if r.stdout.strip().isdigit():
                    t.append({"group": "GPU NVIDIA", "label": "GPU", "c": float(r.stdout), "max": 95})
            except (OSError, subprocess.SubprocessError):
                pass
            self.temps = t
            if self.fijo is None:
                try:
                    self.fijo = json.loads(ps("$s=Get-CimInstance -Namespace root/wmi BatteryStaticData -EA SilentlyContinue|select -First 1; "
                                              "$f=Get-CimInstance -Namespace root/wmi BatteryFullChargedCapacity -EA SilentlyContinue|select -First 1; "
                                              "$c=Get-CimInstance -Namespace root/wmi BatteryCycleCount -EA SilentlyContinue|select -First 1; "
                                              "@{d=$s.DesignedCapacity;f=$f.FullChargedCapacity;c=$c.CycleCount}|ConvertTo-Json -Compress"))
                except (ValueError, OSError, subprocess.SubprocessError):
                    self.fijo = {}
            if psutil.sensors_battery():
                try:
                    self.vatios = json.loads(ps("Get-CimInstance -Namespace root/wmi BatteryStatus -EA SilentlyContinue|select -First 1 "
                                                "ChargeRate,DischargeRate|ConvertTo-Json -Compress") or "{}")
                except (ValueError, OSError, subprocess.SubprocessError):
                    self.vatios = {}
            time.sleep(20 if optimizado() else 10)

    def baterias(self):
        b = psutil.sensors_battery()
        if not b:
            return []
        f, v = self.fijo or {}, getattr(self, "vatios", {}) or {}
        lleno, dis = f.get("f"), f.get("d")
        mw = v.get("ChargeRate") or v.get("DischargeRate")
        return [{"percent": round(b.percent), "status": "Full" if b.percent >= 99.5 and b.power_plugged else "Charging" if b.power_plugged else "Discharging",
                 "health": round(min(100, 100 * lleno / dis), 1) if lleno and dis else None, "cycles": f.get("c") or None,
                 "full": round(lleno / 1000, 1) if lleno else None, "design": round(dis / 1000, 1) if dis else None, "unit": "Wh",
                 "watts": round(mw / 1000, 1) if mw else None,
                 "hours": round(b.secsleft / 3600, 2) if not b.power_plugged and b.secsleft and 0 < b.secsleft < 172800 else None}]


k32 = ctypes.WinDLL("kernel32")
k32.CreateFileW.restype = w.HANDLE
k32.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
k32.DeviceIoControl.argtypes = [w.HANDLE, w.DWORD, ctypes.c_void_p, w.DWORD, ctypes.c_void_p, w.DWORD, ctypes.POINTER(w.DWORD), ctypes.c_void_p]
k32.CloseHandle.argtypes = [w.HANDLE]


def usb(letra):
    """(número de disco, ¿USB?, modelo) de una unidad, sin permisos de administrador."""
    h = k32.CreateFileW(f"\\\\.\\{letra}", 0, 3, None, 3, 0, None)
    if h in (None, w.HANDLE(-1).value):
        return None, False, ""
    try:
        n, sal = w.DWORD(), (w.DWORD * 3)()
        num = sal[1] if k32.DeviceIoControl(h, 0x2D1080, None, 0, sal, 12, ctypes.byref(n), None) else None
        num = sal[1] if num is not None else None
        ent, b = (w.DWORD * 3)(0, 0, 0), ctypes.create_string_buffer(1024)
        if not k32.DeviceIoControl(h, 0x2D1400, ent, 12, b, 1024, ctypes.byref(n), None):
            return num, False, ""
        d = b.raw
        lee = lambda o: int.from_bytes(d[o:o + 4], "little")                  # noqa: E731
        txt = lambda o: d[o:d.index(b"\0", o)].decode("ascii", "replace").strip() if o else ""   # noqa: E731
        return num, lee(28) in (7, 12, 13), " ".join(x for x in (txt(lee(12)), txt(lee(16))) if x)
    finally:
        k32.CloseHandle(h)


def discos():
    r, sistema = {}, os.environ.get("SystemDrive", "C:")
    for p in psutil.disk_partitions(all=False):
        letra = p.device[:2]
        if "cdrom" in p.opts:
            continue
        n, ext, modelo = usb(letra)
        try:
            u = psutil.disk_usage(p.mountpoint)
        except OSError:
            continue
        nombre = ctypes.create_unicode_buffer(261)
        k32.GetVolumeInformationW(p.device, nombre, 261, None, None, None, None, 0)
        clave = f"disco{n if n is not None else letra}"
        d = r.setdefault(clave, {"name": clave, "model": modelo or "Disco", "size": 0, "external": ext, "system": False, "mounted": True, "volumes": []})
        d["system"] = d["system"] or letra.upper() == sistema.upper()
        d["external"] = ext and not d["system"]
        d["size"] += u.total
        d["volumes"].append({"name": f"{nombre.value or 'Disco local'} ({letra})", "fs": p.fstype.lower(), "mount": p.mountpoint, "used": u.used, "size": u.total})
    return list(r.values())


def expulsar(d):
    """La misma orden «Expulsar» del Explorador; nunca fuerza."""
    letras = [v["mount"][:2] for v in d["volumes"]]
    ps("$s=New-Object -ComObject Shell.Application; $s.Namespace(17).ParseName('" + letras[0] + "').InvokeVerb('Eject'); Start-Sleep 3")
    if any(os.path.exists(x + "\\") for x in letras):
        return False, "Está en uso: cierra los archivos o programas"
    return True, "Ya puedes desconectarlo"


def trabajador(nombres, listo):
    try:
        for d in [d for d in discos() if d["name"] in nombres]:
            if not d["external"]:
                emit(eject={"drive": d["name"], "label": d["model"], "state": "error", "message": "Solo se pueden extraer discos externos"})
                continue
            emit(eject={"drive": d["name"], "label": d["model"], "state": "working", "message": "Extrayendo…"})
            try:
                ok, m = expulsar(d)
            except Exception as e:                          # noqa: BLE001
                ok, m = False, str(e)[-160:]
            emit(eject={"drive": d["name"], "label": d["model"], "state": "ok" if ok else "error", "message": m})
    finally:
        emit(done=True)
        listo.set()


def main():
    psutil.cpu_percent(percpu=True)
    lentos, procs, refresca = Lentos(), Procesos(), threading.Event()
    emit(info=info())
    estado = {"w": None}

    def entrada():
        for linea in sys.stdin:
            try:
                m = json.loads(linea)
            except ValueError:
                continue
            if estado["w"] and estado["w"].is_alive():
                continue
            nombres = [str(m.get("drive"))] if m.get("op") == "eject" else [d["name"] for d in discos() if d["external"]] if m.get("op") == "ejectAll" else []
            if m.get("op") == "ejectAll" and not nombres:
                emit(done=True)
            elif nombres:
                estado["w"] = threading.Thread(target=trabajador, args=(nombres, refresca))
                estado["w"].start()
        if estado["w"]:
            estado["w"].join()
        os._exit(0)
    threading.Thread(target=entrada, daemon=True).start()
    lento = 0
    time.sleep(0.3)
    while True:
        c, m = cpu(), psutil.virtual_memory()
        emit(cpu=c, memory={"total": m.total, "used": m.total - m.available}, temps=lentos.temps, batteries=lentos.baterias(),
             load={"avg": [round(c["total"] / 100 * len(c["threads"]), 2)] * 3, "running": 0, "tasks": 0, "uptime": int(time.time() - psutil.boot_time())},
             procs=procs.leer(len(c["threads"])))
        if time.time() >= lento or refresca.is_set():
            refresca.clear()
            emit(drives=discos())
            lento = time.time() + (6 if optimizado() else 3)
        time.sleep(2 if optimizado() else 1.5)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, BrokenPipeError, OSError):
        pass
