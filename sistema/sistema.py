#!/usr/bin/env python3
"""Datos del sistema para la barra inferior izquierda y extracción segura de discos externos.

Salida: un objeto JSON por línea. Entrada: {"op": "eject", "drive": "sdb"} o {"op": "ejectAll"}.
Solo lee del sistema; lo único que cambia es desmontar y apagar discos EXTERNOS cuando se pide.
Nunca fuerza un desmontaje.
"""
import json
import os
import select
import subprocess
import sys
import threading
import time
from pathlib import Path

# Modo de la colección (instalador): "optimizado" refresca más despacio
_MODO = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lalo-widgets/modo"
_modo_visto = [None, True]


def optimizado():
    """Modo rendimiento (interruptor de Ajustes): se vuelve a leer cuando cambia el archivo."""
    try:
        marca = _MODO.stat().st_mtime_ns
    except OSError:
        return True
    if marca != _modo_visto[0]:
        try:
            _modo_visto[:] = [marca, _MODO.read_text().strip() != "normal"]
        except OSError:
            return True
    return _modo_visto[1]

SYS = Path(os.environ.get("LALO_SYS", "/sys"))
PROC = Path(os.environ.get("LALO_PROC", "/proc"))
SYSTEM_MOUNTS = {"/", "/boot", "/boot/efi", "/efi", "/home", "/var", "/usr", "[SWAP]"}
COLUMNS = "NAME,PATH,TYPE,SIZE,FSTYPE,LABEL,MOUNTPOINTS,TRAN,RM,HOTPLUG,MODEL,FSUSED,FSSIZE"
GROUPS = {"coretemp": "CPU", "k10temp": "CPU", "nvme": "SSD NVMe", "drivetemp": "Disco",
          "acpitz": "Placa", "iwlwifi_1": "Wi-Fi", "pch_cannonlake": "Chipset"}
LOCK = threading.Lock()


def emit(**data):
    with LOCK:
        print(json.dumps(data), flush=True)


def read(path, default=None):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


def number(path):
    try:
        return int(read(path))
    except (TypeError, ValueError):
        return None


def run(*command, timeout=15):
    try:
        done = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=timeout)
        return done.returncode, done.stdout, done.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"Falta {command[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", "Tardó demasiado"


# ---------- CPU y memoria ----------

class Cpu:
    def __init__(self):
        self.last = self.sample()

    @staticmethod
    def sample():
        cores = {}
        for line in (read(PROC / "stat") or "").splitlines():
            parts = line.split()
            if parts and parts[0].startswith("cpu"):
                values = [int(v) for v in parts[1:9]]
                cores[parts[0]] = (sum(values), values[3] + (values[4] if len(values) > 4 else 0))
        return cores

    def usage(self):
        now = self.sample()

        def percent(name):
            total = now[name][0] - self.last.get(name, (0, 0))[0]
            idle = now[name][1] - self.last.get(name, (0, 0))[1]
            return round(max(0, min(100, 100 * (total - idle) / total)), 1) if total > 0 else 0

        names = sorted((n for n in now if n != "cpu"), key=lambda n: int(n[3:]))
        threads = []
        for name in names:
            khz = number(SYS / f"devices/system/cpu/{name}/cpufreq/scaling_cur_freq")
            threads.append({"use": percent(name), "ghz": round(khz / 1e6, 2) if khz else None})
        result = {"total": percent("cpu") if "cpu" in now else 0, "threads": threads}
        self.last = now
        return result


def cpu_info():
    """Modelo y frecuencia máxima (no cambian; se leen una vez)."""
    model = next((l.split(":", 1)[1].strip() for l in (read(PROC / "cpuinfo") or "").splitlines()
                  if l.startswith("model name")), "")
    model = " ".join(model.replace("(R)", "").replace("(TM)", "").replace(" CPU", "").split())
    khz = number(SYS / "devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq")
    return {"model": model, "maxGhz": round(khz / 1e6, 2) if khz else None}


def load():
    """Carga media 1/5/15 min, procesos y hilos en ejecución, y tiempo encendido."""
    parts = (read(PROC / "loadavg") or "0 0 0 0/0 0").split()
    running, _, total = parts[3].partition("/")
    up = read(PROC / "uptime")
    return {"avg": [float(v) for v in parts[:3]], "running": int(running or 0), "tasks": int(total or 0),
            "uptime": int(float(up.split()[0])) if up else None}


class Procesos:
    """Apps con más CPU ahora (agrupadas por nombre), con sus hilos y su memoria."""
    TICK = os.sysconf("SC_CLK_TCK")
    PAGE = os.sysconf("SC_PAGE_SIZE")

    def __init__(self):
        self.last, self.when = {}, time.time()

    def read(self, cores):
        now, seen, groups = time.time(), {}, {}
        elapsed, threads, count = max(0.1, now - self.when), 0, 0
        for entry in PROC.iterdir():
            if not entry.name.isdigit():
                continue
            raw = read(entry / "stat")
            if not raw or ")" not in raw:
                continue
            name = raw[raw.index("(") + 1:raw.rindex(")")]
            fields = raw[raw.rindex(")") + 2:].split()
            try:
                ticks, nthreads, rss = int(fields[11]) + int(fields[12]), int(fields[17]), int(fields[21])
            except (IndexError, ValueError):
                continue
            count += 1
            threads += nthreads
            seen[entry.name] = ticks
            if rss == 0:            # hilos del kernel
                continue
            use = 100 * (ticks - self.last.get(entry.name, ticks)) / self.TICK / elapsed / max(1, cores)
            g = groups.setdefault(name, {"name": name, "cpu": 0.0, "threads": 0, "ram": 0, "count": 0})
            g["cpu"] += use
            g["threads"] += nthreads
            g["ram"] += rss * self.PAGE
            g["count"] += 1
        first = not self.last
        self.last, self.when = seen, now
        top = [] if first else sorted(groups.values(), key=lambda g: (-g["cpu"], -g["ram"]))[:5]
        for g in top:
            g["cpu"] = round(g["cpu"], 1)
        return {"top": top, "processes": count, "threads": threads}


def memory():
    info = {}
    for line in (read(PROC / "meminfo") or "").splitlines():
        key, _, value = line.partition(":")
        info[key] = int(value.split()[0]) * 1024 if value.split() else 0
    total = info.get("MemTotal", 0)
    return {"total": total, "used": total - info.get("MemAvailable", total)}


# ---------- Temperaturas ----------

def temperatures():
    found = []
    for hwmon in sorted((SYS / "class/hwmon").glob("hwmon*"), key=lambda p: int(p.name[5:])):
        name = read(hwmon / "name", "sensor")
        for source in sorted(hwmon.glob("temp*_input")):
            value = number(source)
            if value is None or not 0 < value < 150000:
                continue
            stem = str(source)[:-len("_input")]
            critical = number(stem + "_crit") or number(stem + "_max")
            found.append({"group": GROUPS.get(name, name),
                          "label": read(stem + "_label") or source.name.split("_")[0],
                          "c": round(value / 1000, 1),
                          "max": critical / 1000 if critical and 40000 < critical < 150000 else 100})
    return found


class Gpu:
    """NVIDIA: solo se consulta si ya está despierta, y poco, para no gastar batería."""
    def __init__(self):
        self.when, self.value = 0, None

    def read(self):
        for device in (SYS / "bus/pci/devices").glob("*"):
            if read(device / "vendor") != "0x10de" or not read(device / "class", "").startswith("0x03"):
                continue
            if read(device / "power/runtime_status") == "suspended":
                self.value = None
                return {"group": "GPU NVIDIA", "label": "en reposo", "c": None, "max": 100}
            if time.time() - self.when > 15:
                self.when = time.time()
                code, out, _ = run("nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits", timeout=4)
                self.value = float(out.split()[0]) if code == 0 and out.split() and out.split()[0].isdigit() else None
            return {"group": "GPU NVIDIA", "label": "GPU", "c": self.value, "max": 95} if self.value else None
        return None


# ---------- Batería ----------

def batteries():
    result = []
    for supply in sorted((SYS / "class/power_supply").glob("*")):
        if read(supply / "type") != "Battery" or read(supply / "scope") == "Device":
            continue   # las de mouse o audífonos no cuentan
        unit, now, full, design = "Wh", None, None, None
        for prefix, label in (("energy", "Wh"), ("charge", "Ah")):
            if number(supply / f"{prefix}_full") is not None:
                unit = label
                now, full, design = (number(supply / f"{prefix}_{k}") for k in ("now", "full", "full_design"))
                break
        power = number(supply / "power_now")
        if power is None:
            current, voltage = number(supply / "current_now"), number(supply / "voltage_now")
            power = abs(current) * voltage / 1e6 if current is not None and voltage else None
        rate = power if unit == "Wh" else abs(number(supply / "current_now") or 0)
        status = read(supply / "status", "Unknown")
        hours = None
        if rate and now is not None and full:
            if status == "Discharging":
                hours = now / abs(rate)
            elif status == "Charging":
                hours = max(0, full - now) / abs(rate)
        result.append({
            "percent": number(supply / "capacity"), "status": status,
            "health": round(100 * full / design, 1) if full and design else None,
            "cycles": number(supply / "cycle_count"),
            "full": round(full / 1e6, 1) if full else None,
            "design": round(design / 1e6, 1) if design else None, "unit": unit,
            "watts": round(abs(power) / 1e6, 1) if power is not None else None,
            "hours": round(hours, 2) if hours is not None and hours < 48 else None,
        })
    return result


# ---------- Discos ----------

def tree(node):
    yield node
    for child in node.get("children") or []:
        yield from tree(child)


def drives():
    code, out, _ = run("lsblk", "-J", "-b", "-o", COLUMNS)
    if code:
        return []
    result = []
    for disk in json.loads(out).get("blockdevices", []):
        name = disk.get("name", "")
        if disk.get("type") != "disk" or name.startswith(("zram", "loop", "ram")) or not disk.get("size"):
            continue
        nodes = list(tree(disk))
        mounts = [m for n in nodes for m in (n.get("mountpoints") or []) if m]
        system = any(m in SYSTEM_MOUNTS for m in mounts)
        card = name.startswith("mmcblk") and disk.get("rm")
        external = not system and (disk.get("tran") == "usb" or bool(card))
        volumes = [{"name": n.get("label") or n.get("name"), "fs": n.get("fstype"),
                    "mount": next((m for m in (n.get("mountpoints") or []) if m), None),
                    "used": n.get("fsused"), "size": n.get("fssize") or n.get("size")}
                   for n in nodes if n.get("fstype") and n.get("fstype") not in ("swap", "crypto_LUKS")]
        result.append({"name": name, "model": (disk.get("model") or name).strip(), "size": disk["size"],
                       "external": external, "system": system, "mounted": any(m != "[SWAP]" for m in mounts),
                       "volumes": volumes})
    return result


def eject(name):
    """Desmonta todo y apaga un disco externo. Devuelve (ok, mensaje)."""
    drive = next((d for d in drives() if d["name"] == name), None)
    if drive is None:
        return False, "Ese disco ya no está conectado"
    if not drive["external"]:
        return False, "Solo se pueden extraer discos externos"
    code, out, error = run("lsblk", "-J", "-b", "-o", COLUMNS)
    disk = next((d for d in json.loads(out)["blockdevices"] if d["name"] == name), None) if not code else None
    if disk is None:
        return False, error or "No pude leer el disco"
    run("sync", timeout=120)
    for node in reversed(list(tree(disk))):          # primero lo que está encima
        for _ in [m for m in node.get("mountpoints") or [] if m]:   # una vez por punto de montaje
            code, _, error = run("udisksctl", "unmount", "-b", node["path"], timeout=120)
            if code:
                busy = "busy" in error.lower()
                return False, "Está en uso: cierra los archivos o programas" if busy else error[-160:]
        if node.get("type") == "crypt":
            parent = next((n for n in tree(disk) if node in (n.get("children") or [])), None)
            if parent:
                code, _, error = run("udisksctl", "lock", "-b", parent["path"], timeout=60)
                if code:
                    return False, error[-160:]
    code, _, error = run("udisksctl", "power-off", "-b", disk["path"], timeout=60)
    if code:
        return False, "Desmontado, pero no se pudo apagar: " + error[-120:]
    return True, "Ya puedes desconectarlo"


def eject_worker(names, finished):
    try:
        models = {d["name"]: d["model"] for d in drives()}   # antes de que desaparezcan
        for name in names:
            label = models.get(name, name)
            emit(eject={"drive": name, "label": label, "state": "working", "message": "Extrayendo…"})
            try:
                ok, message = eject(name)
            except Exception as error:      # que un fallo no deje la barra "ocupada"
                ok, message = False, str(error)[-160:]
            emit(eject={"drive": name, "label": label, "state": "ok" if ok else "error", "message": message})
    finally:
        emit(done=True)
        finished.set()


# ---------- Bucle ----------

def main():
    cpu, gpu, procs = Cpu(), Gpu(), Procesos()
    emit(info=cpu_info())
    time.sleep(0.25)
    fd, pending = sys.stdin.fileno(), b""
    worker, refresh, next_fast, next_slow = None, threading.Event(), 0, 0
    while True:
        now = time.time()
        if refresh.is_set():
            refresh.clear()
            next_slow = 0
        if now >= next_fast:
            temps = temperatures()
            extra = gpu.read()
            usage = cpu.usage()
            emit(cpu=usage, memory=memory(), temps=temps + ([extra] if extra else []), batteries=batteries(),
                 load=load(), procs=procs.read(len(usage["threads"])))
            next_fast = now + (2 if optimizado() else 1.5)
        if now >= next_slow:
            emit(drives=drives())
            next_slow = now + (6 if optimizado() else 3)
        if select.select([fd], [], [], 0.5)[0]:
            chunk = os.read(fd, 4096)
            if not chunk:
                break
            *lines, pending = (pending + chunk).split(b"\n")
            for line in lines:
                try:
                    message = json.loads(line)
                    op = message.get("op")
                except (ValueError, AttributeError):
                    continue
                if worker and worker.is_alive():
                    continue
                names = ([str(message.get("drive"))] if op == "eject"
                         else [d["name"] for d in drives() if d["external"]] if op == "ejectAll" else [])
                if op == "ejectAll" and not names:
                    emit(done=True)
                if names:
                    worker = threading.Thread(target=eject_worker, args=(names, refresh))
                    worker.start()
    if worker:
        worker.join()       # no cortar una extracción a medias


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, BrokenPipeError):
        pass
