#!/usr/bin/env python3
"""Administrador de tareas de la colección de Lalo (sin sudo).

  tareas.py procesos            -> una línea JSON cada 2 s con todos los procesos (hasta que se cierre)
  tareas.py senal PID TERM|KILL -> finalizar / forzar el cierre de un proceso propio
  tareas.py prioridad PID       -> bajar la prioridad (nice 10); subirla necesita root
  tareas.py ubicacion PID       -> carpeta del ejecutable
  tareas.py inicio              -> lo que arranca con la sesión (Hyprland, autostart, servicios de usuario)
  tareas.py inicio-poner ID 0|1 -> desactivar / activar una entrada de inicio

Hyprland: solo se cambian las líneas de ~/.config/hypr/custom/execs.lua (se comentan con «-- lalo-off »);
las de end-4 se muestran protegidas. Autostart: «Hidden=true» en ~/.config/autostart (estándar XDG).
Servicios de usuario: systemctl --user enable|disable (solo afecta al próximo inicio)."""
import hashlib, json, os, pwd, re, signal, subprocess, sys, time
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

HOME = Path.home()
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config")
PROC = Path(os.environ.get("LALO_PROC", "/proc"))
HYPR_END4 = CONFIG / "hypr/hyprland/execs.lua"
HYPR_PROPIO = CONFIG / "hypr/custom/execs.lua"
AUTOSTART = CONFIG / "autostart"
AUTOSTART_SISTEMA = [Path(p) / "autostart" for p in
                     os.environ.get("XDG_CONFIG_DIRS", "/etc/xdg").split(":") if p]
APAGADO = "-- lalo-off "
NUESTRO = "# lalo: desactivado desde el administrador de tareas"
APAGADOS = CONFIG / "lalo-widgets/tareas-apagados.json"     # servicios que apagó Lalo (para poder reactivarlos)
# Sin estos la sesión pierde audio, llaves o el escritorio: se muestran pero no se pueden apagar
ESENCIALES = re.compile(r"^(pipewire|wireplumber|dbus|xdg-|p11-kit|gcr-|gnome-keyring|at-spi|filter-chain|"
                        r"systemd-|lalo-eq)")
EXEC = re.compile(r'^(?P<pre>\s*)(?P<off>-- lalo-off )?hl\.exec_cmd\((?P<q>["\'])(?P<cmd>.*)(?P=q)\)\s*(--.*)?$')


def emit(**datos):
    print(json.dumps(datos, ensure_ascii=False), flush=True)


def leer(ruta, defecto=""):
    try:
        return Path(ruta).read_text(errors="replace")
    except OSError:
        return defecto


# ---------------------------------------------------------------- procesos
class Muestreo:
    TICK = os.sysconf("SC_CLK_TCK")
    PAGINA = os.sysconf("SC_PAGE_SIZE")

    def __init__(self):
        self.antes, self.cuando, self.usuarios = {}, time.time(), {}
        self.nucleos = os.cpu_count() or 1
        self.yo = os.getuid()

    def usuario(self, uid):
        if uid not in self.usuarios:
            try:
                self.usuarios[uid] = pwd.getpwuid(uid).pw_name
            except KeyError:
                self.usuarios[uid] = str(uid)
        return self.usuarios[uid]

    def leer(self):
        ahora, vistos, lista = time.time(), {}, []
        pasado = max(0.1, ahora - self.cuando)
        for e in PROC.iterdir():
            if not e.name.isdigit():
                continue
            crudo = leer(e / "stat")
            if ")" not in crudo:
                continue
            nombre = crudo[crudo.index("(") + 1:crudo.rindex(")")]
            f = crudo[crudo.rindex(")") + 2:].split()
            try:
                ticks, nice, hilos, rss = int(f[11]) + int(f[12]), int(f[16]), int(f[17]), int(f[21])
                uid = (e / "stat").stat().st_uid
            except (IndexError, ValueError, OSError):
                continue
            vistos[e.name] = ticks
            if rss == 0:                       # hilos del kernel
                continue
            uso = 100 * (ticks - self.antes.get(e.name, ticks)) / self.TICK / pasado / self.nucleos
            cmd = leer(e / "cmdline").replace("\0", " ").strip()
            lista.append({"pid": int(e.name), "nombre": nombre, "usuario": self.usuario(uid), "mio": uid == self.yo,
                          "cpu": round(uso, 1), "ram": rss * self.PAGINA, "hilos": hilos, "nice": nice,
                          "cmd": cmd[:300]})
        self.antes, self.cuando = vistos, ahora
        return lista


def procesos():
    m = Muestreo()
    m.leer()
    while True:
        time.sleep(3 if optimizado() else 2)
        emit(procesos=m.leer(), nucleos=m.nucleos)


def senal(pid, cual):
    try:
        os.kill(int(pid), signal.SIGKILL if cual == "KILL" else signal.SIGTERM)
        emit(ok=True, mensaje=("Cierre forzado" if cual == "KILL" else "Tarea finalizada") + f" ({pid})")
    except PermissionError:
        emit(error="Es de otro usuario o del sistema: no se puede sin sudo")
    except (ProcessLookupError, ValueError):
        emit(error="El proceso ya no existe")


def prioridad(pid):
    try:
        os.setpriority(os.PRIO_PROCESS, int(pid), max(10, os.getpriority(os.PRIO_PROCESS, int(pid))))
        emit(ok=True, mensaje=f"Prioridad baja ({pid})")
    except PermissionError:
        emit(error="Es de otro usuario o del sistema: no se puede sin sudo")
    except (ProcessLookupError, ValueError):
        emit(error="El proceso ya no existe")


def ubicacion(pid):
    try:
        emit(ok=True, carpeta=str(Path(os.readlink(PROC / str(int(pid)) / "exe")).parent))
    except (OSError, ValueError):
        emit(error="No se puede leer la ubicación (proceso de otro usuario o terminado)")


# ---------------------------------------------------------------- inicio
def _id(*partes):
    return hashlib.sha1("\0".join(partes).encode()).hexdigest()[:12]


def _hypr(ruta, editable):
    salida = []
    for linea in leer(ruta).splitlines():
        m = EXEC.match(linea)
        if not m or (m["off"] and not editable):
            continue
        cmd = m["cmd"]
        salida.append({"id": "hypr:" + _id(str(ruta), cmd), "fuente": "Hyprland" if editable else "Hyprland (end-4)",
                       "nombre": cmd.split()[0].split("/")[-1] if cmd.split() else cmd, "detalle": cmd,
                       "activo": not m["off"], "editable": editable,
                       "motivo": "" if editable else "Es de end-4; para cambiarlo cópialo a hypr/custom/execs.lua"})
    return salida


def _desktop(ruta):
    datos, seccion = {}, None
    for linea in leer(ruta).splitlines():
        linea = linea.strip()
        if linea.startswith("["):
            seccion = linea
        elif seccion == "[Desktop Entry]" and "=" in linea and not linea.startswith("#"):
            k, v = linea.split("=", 1)
            datos.setdefault(k.strip(), v.strip())
    return datos


def _autostart():
    archivos = {}
    for carpeta in list(reversed(AUTOSTART_SISTEMA)) + [AUTOSTART]:  # el del usuario gana
        if carpeta.is_dir():
            for f in carpeta.glob("*.desktop"):
                archivos[f.name] = f
    salida = []
    for nombre, f in sorted(archivos.items()):
        d = _desktop(f)
        solo = [x for x in d.get("OnlyShowIn", "").split(";") if x]
        if (solo and "Hyprland" not in solo) or "Hyprland" in d.get("NotShowIn", "").split(";"):
            continue                       # no corre en Hyprland (p. ej. solo KDE o GNOME)
        sistema = next((c / nombre for c in AUTOSTART_SISTEMA if (c / nombre).exists()), None)
        base = _desktop(sistema) if sistema and f.parent == AUTOSTART else d
        salida.append({"id": "xdg:" + nombre, "fuente": "Autostart",
                       "nombre": d.get("Name") or base.get("Name") or nombre[:-8],
                       "detalle": d.get("Exec") or base.get("Exec", ""), "icono": d.get("Icon") or base.get("Icon", ""),
                       "activo": d.get("Hidden", "false").lower() != "true", "editable": True, "motivo": ""})
    return salida


def _systemctl(*args):
    try:
        r = subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True, timeout=20)
        return r.returncode, r.stdout + r.stderr
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def _servicios():
    codigo, texto = _systemctl("list-unit-files", "--type=service", "--no-legend", "--no-pager")
    if codigo != 0 and not texto.strip():
        return []
    propios = {p.name for p in (CONFIG / "systemd/user").glob("*.service")} | set(_apagados())
    salida = []
    for linea in texto.splitlines():
        partes = linea.split()
        if len(partes) < 2 or "@" in partes[0] or partes[1] not in ("enabled", "disabled"):
            continue
        nombre, estado = partes[0], partes[1]
        if estado == "disabled" and nombre not in propios:
            continue                      # los del sistema apagados no son "de arranque"
        esencial = bool(ESENCIALES.match(nombre))
        salida.append({"id": "svc:" + nombre, "fuente": "Servicio de usuario", "nombre": nombre[:-8],
                       "detalle": nombre, "activo": estado == "enabled", "editable": not esencial,
                       "motivo": "Esencial para la sesión (audio, llaves o escritorio)" if esencial else ""})
    return salida


def inicio():
    emit(inicio=_hypr(HYPR_PROPIO, True) + _hypr(HYPR_END4, False) + _autostart() + _servicios())


def _poner_hypr(ident, activo):
    lineas = leer(HYPR_PROPIO).splitlines(True)
    for i, linea in enumerate(lineas):
        m = EXEC.match(linea.rstrip("\n"))
        if m and "hypr:" + _id(str(HYPR_PROPIO), m["cmd"]) == ident:
            if activo and m["off"]:
                lineas[i] = linea.replace(APAGADO, "", 1)
            elif not activo and not m["off"]:
                lineas[i] = m["pre"] + APAGADO + linea[len(m["pre"]):]
            HYPR_PROPIO.write_text("".join(lineas))
            return "Hyprland: se aplica al próximo inicio de sesión"
    raise LookupError("No encontré esa línea en hypr/custom/execs.lua")


def _poner_xdg(nombre, activo):
    if "/" in nombre or not nombre.endswith(".desktop"):
        raise LookupError("Nombre no válido")
    propio = AUTOSTART / nombre
    sistema = next((c / nombre for c in AUTOSTART_SISTEMA if (c / nombre).exists()), None)
    if propio.exists():
        texto = propio.read_text(errors="replace")
        if activo and NUESTRO in texto and sistema:
            propio.unlink()                                       # era solo nuestra anulación
        else:
            lineas = [l for l in texto.splitlines() if not re.match(r"\s*Hidden\s*=", l)]
            if not activo:
                i = next((n + 1 for n, l in enumerate(lineas) if l.strip() == "[Desktop Entry]"), len(lineas))
                lineas.insert(i, "Hidden=true")
            propio.write_text("\n".join(lineas) + "\n")
    elif sistema and not activo:
        AUTOSTART.mkdir(parents=True, exist_ok=True)
        propio.write_text(f"[Desktop Entry]\n{NUESTRO}\nType=Application\nName={_desktop(sistema).get('Name', nombre)}\n"
                          "Hidden=true\n")
    elif not sistema:
        raise LookupError("No existe esa entrada")
    return "Autostart: se aplica al próximo inicio de sesión"


def _apagados():
    try:
        return json.loads(APAGADOS.read_text())
    except (OSError, ValueError):
        return []


def _poner_svc(nombre, activo):
    if ESENCIALES.match(nombre) or not re.fullmatch(r"[\w.\-]+\.service", nombre):
        raise LookupError("Ese servicio está protegido")
    codigo, texto = _systemctl("enable" if activo else "disable", nombre)
    if codigo != 0:
        raise LookupError(texto.strip().splitlines()[-1] if texto.strip() else "systemctl falló")
    lista = [n for n in _apagados() if n != nombre] + ([] if activo else [nombre])
    APAGADOS.parent.mkdir(parents=True, exist_ok=True)
    APAGADOS.write_text(json.dumps(lista))
    return "Servicio: se aplica al próximo inicio de sesión"


def inicio_poner(ident, valor):
    activo = valor in ("1", "true", "si", "sí")
    tipo, _, resto = ident.partition(":")
    try:
        mensaje = {"hypr": lambda: _poner_hypr(ident, activo), "xdg": lambda: _poner_xdg(resto, activo),
                   "svc": lambda: _poner_svc(resto, activo)}[tipo]()
        emit(ok=True, mensaje=mensaje)
    except (KeyError, LookupError, OSError) as e:
        emit(error=str(e) or "Entrada desconocida")


def main(args):
    ordenes = {"procesos": (procesos, 0), "senal": (senal, 2), "prioridad": (prioridad, 1),
               "ubicacion": (ubicacion, 1), "inicio": (inicio, 0), "inicio-poner": (inicio_poner, 2)}
    if not args or args[0] not in ordenes or len(args) - 1 != ordenes[args[0]][1]:
        emit(error="Uso: " + ", ".join(ordenes))
        return 2
    try:
        ordenes[args[0]][0](*args[1:])
    except (BrokenPipeError, KeyboardInterrupt):
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
