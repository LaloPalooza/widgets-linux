"""Órdenes de Linux que usa el QML, traducidas. Lo que no existe en Windows termina con código 127 y queda anotado en el registro."""
import fnmatch
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

WIN = sys.platform == "win32"
ENTORNO = {}                  # lo que reciben los programas (HOME, XDG_*, PYTHONPATH…); lo llena principal.py
PYTHON = sys.executable
GUIONES = Path(__file__).resolve().parent.parent / "guiones"
PUENTE = None                 # funciones del hilo principal (servicios.Puente)
SIN_VENTANA = {"creationflags": 0x08000000} if WIN else {}
_dichas = set()


def ruta(t):
    """Texto → ruta usable: sin file://, sin la barra de /C:/ y con /tmp en la carpeta temporal."""
    t = re.sub(r"^file://", "", str(t))
    if WIN:
        t = re.sub(r"^/(?=[A-Za-z]:)", "", t)
    return re.sub(r"^/tmp(?=/quickshell)", lambda _: TEMPORAL, t)


TEMPORAL = os.environ.get("LALO_TMP") or tempfile.gettempdir().replace("\\", "/")


def limpia(t):
    """Igual que ruta() pero dentro de un texto largo (guiones de bash)."""
    t = t.replace("file://", "")
    if WIN:
        t = re.sub(r"(?<![\w:/.])/(?=[A-Za-z]:/)", "", t)
    return re.sub(r"(?<![\w:/.])/tmp(?=/quickshell)", lambda _: TEMPORAL, t)


# ---------- órdenes internas: f(args, sale, alto) -> código ----------
INTERNAS = {}


def orden(*nombres):
    def f(fn):
        for n in nombres:
            INTERNAS[n] = fn
        return fn
    return f


def _sin_opciones(a):
    return [ruta(x) for x in a if not x.startswith("-")]


@orden("mkdir")
def _mkdir(a, sale, alto):
    for x in _sin_opciones(a):
        Path(x).mkdir(parents=True, exist_ok=True)
    return 0


@orden("playerctl")
def _playerctl(a, sale, alto):
    quien = a[a.index("-p") + 1] if "-p" in a else ""
    PUENTE.medio.emit(quien.lower(), a[-1])
    return 0


@orden("rm")
def _rm(a, sale, alto):
    propias = [os.path.normcase(os.path.abspath(p)) for p in (TEMPORAL, ENTORNO.get("XDG_CACHE_HOME"), ENTORNO.get("XDG_STATE_HOME"),
                                                               ENTORNO.get("XDG_CONFIG_HOME")) if p]
    for x in _sin_opciones(a):
        r = os.path.normcase(os.path.abspath(ruta(x)))
        if not any(r.startswith(p + os.sep) for p in propias):       # solo lo que es de la interfaz
            print("rm fuera de las carpetas de la interfaz, no se hace:", x, file=sys.stderr)
            return 1
        if os.path.isdir(r):
            shutil.rmtree(r, ignore_errors=True)
        else:
            Path(r).unlink(missing_ok=True)
    return 0


@orden("true", ":")
def _true(a, sale, alto):
    return 0


@orden("cat")
def _cat(a, sale, alto):
    try:
        for x in _sin_opciones(a):
            sale(Path(x).read_text(encoding="utf-8", errors="replace"))
        return 0
    except OSError:
        return 1


@orden("ls")
def _ls(a, sale, alto):
    try:
        for x in _sin_opciones(a) or ["."]:
            sale("".join(n + "\n" for n in sorted(os.listdir(x))))
        return 0
    except OSError:
        return 2


@orden("test", "[")
def _test(a, sale, alto):
    a = [x for x in a if x != "]"]
    pruebas = {"-d": os.path.isdir, "-f": os.path.isfile, "-e": os.path.exists, "-S": os.path.exists, "-x": os.path.exists}
    return 0 if len(a) == 2 and a[0] in pruebas and pruebas[a[0]](ruta(a[1])) else 1


@orden("find")
def _find(a, sale, alto):
    base = ruta(a[0])
    patron = a[a.index("-name") + 1] if "-name" in a else "*"
    quita = a[a.index("basename") + 2] if "basename" in a else None
    for d, _, fs in os.walk(base):
        for f in fnmatch.filter(sorted(fs), patron):
            sale((f[:-len(quita)] if quita and f.endswith(quita) else os.path.join(d, f) if quita is None else f) + "\n")
    return 0


@orden("whoami")
def _whoami(a, sale, alto):
    import getpass
    sale(getpass.getuser() + "\n")
    return 0


@orden("which", "pidof", "fprintd-list")
def _no(a, sale, alto):
    return 1


@orden("df")
def _df(a, sale, alto):
    u = shutil.disk_usage(ruta(a[-1]))
    sale(f"Used 1B-blocks\n{u.used} {u.total}\n")
    return 0


@orden("file")
def _file(a, sale, alto):
    import mimetypes
    r = ruta(a[-1])
    sale(("inode/directory" if os.path.isdir(r) else mimetypes.guess_type(r)[0] or "application/octet-stream") + "\n")
    return 0


@orden("identify", "magick")
def _identify(a, sale, alto):
    if "identify" not in a and "-format" not in a:
        return 127
    from PySide6.QtGui import QImageReader
    t = QImageReader(ruta(a[-1])).size()
    if not t.isValid():
        return 1
    sale(a[a.index("-format") + 1].replace("%w", str(t.width())).replace("%h", str(t.height())))
    return 0


@orden("notify-send")
def _avisa(a, sale, alto):
    d, libres, i = {"app": "Shell", "icono": "", "urgencia": "normal", "ms": -1}, [], 0
    con = {"-a": "app", "--app-name": "app", "-i": "icono", "--icon": "icono", "-u": "urgencia", "--urgency": "urgencia",
           "-t": "ms", "--expire-time": "ms"}
    while i < len(a):
        k, _, v = a[i].partition("=")
        if k in con and a[i].startswith("-"):
            if not v:
                i += 1
                v = a[i] if i < len(a) else ""
            d[con[k]] = int(v) if con[k] == "ms" else v
        elif a[i] in ("-h", "--hint", "-A", "--action", "-c", "-r"):
            i += 1
        elif not a[i].startswith("-"):
            libres.append(a[i])
        i += 1
    PUENTE.avisar.emit(d["app"], d["icono"], libres[0] if libres else "", libres[1] if len(libres) > 1 else "", d["urgencia"], d["ms"])
    return 0


@orden("xdg-open")
def _abre(a, sale, alto):
    x = a[0]
    if not re.match(r"^(https?|ms-settings|ms-screenclip|mailto|spotify):", x):
        x = ruta(x)
    if WIN:
        os.startfile(x)                                     # noqa: S606
    else:
        subprocess.Popen(["xdg-open", x])
    return 0


@orden("qs", "quickshell")
def _qs(a, sale, alto):
    if "ipc" in a:
        r = a[a.index("ipc") + 1:]
        if r[:1] == ["call"] and len(r) >= 3:
            sale(str(PUENTE.ipc(r[1], r[2], r[3:]) or ""))
            return 0
    elif "-p" in a and str(a[a.index("-p") + 1]).endswith(".qml"):
        PUENTE.abrir_qml.emit(ruta(a[a.index("-p") + 1]))
        return 0
    elif "lalo-musica" in " ".join(a) or "lalo-fondos" in " ".join(a):
        return 127
    return 1


@orden("hyprctl")
def _hyprctl(a, sale, alto):
    r = [x for x in a if not x.startswith("-")]
    if r and r[0] == "hyprsunset":
        if len(r) > 2:
            PUENTE.luz.emit(r[1], float(r[2]))
            return 0
        sale(str(PUENTE.temperatura()) + "\n")
        return 0
    if r[:1] == ["binds"]:
        from . import teclas
        sale(json.dumps(teclas.chuleta()))
        return 0
    datos = PUENTE.hypr(r[0] if r else "")
    if datos is None:
        return 0 if r and r[0] in ("reload", "keyword", "eval", "dispatch") or "--batch" in a else 1
    sale(json.dumps(datos))
    return 0


@orden("hyprsunset", "hyprlock")
def _nada(a, sale, alto):
    return 0


@orden("systemctl", "loginctl", "reboot", "poweroff", "shutdown")
def _energia(a, sale, alto, que=None):
    que = que or next((x for x in a if not x.startswith("-")), "reboot")
    if not WIN:
        return 1
    hacer = {"poweroff": ["shutdown", "/s", "/t", "0"], "hibernate": ["shutdown", "/h"],
             "reboot": ["shutdown", "/r", "/o", "/t", "0"] if "--firmware-setup" in a else ["shutdown", "/r", "/t", "0"]}
    if que == "suspend":
        import ctypes
        ctypes.WinDLL("powrprof").SetSuspendState(0, 0, 0)
    elif que == "lock-session":
        import ctypes
        ctypes.WinDLL("user32").LockWorkStation()
    elif que in hacer:
        return subprocess.run(hacer[que], **SIN_VENTANA).returncode
    else:
        return 1
    return 0


@orden("pkill")
def _pkill(a, sale, alto):
    if WIN and "Hyprland" in a:                              # «Cerrar sesión» de end-4
        return subprocess.run(["shutdown", "/l"], **SIN_VENTANA).returncode
    return 1


@orden("brightnessctl")
def _brillo(a, sale, alto):
    v = next((x for x in a if x.endswith("%")), None)
    if v:
        PUENTE.brillo_pon(float(v[:-1]))
        return 0
    b = PUENTE.brillo()
    if b is None:
        return 1
    sale(f"{b}\n")
    return 0


@orden("ddcutil")
def _ddc(a, sale, alto):
    return 1


@orden("nmcli")
def _nmcli(a, sale, alto):
    from . import red
    return red.nmcli(a, sale, alto)


@orden("wpctl", "pactl")
def _audio(a, sale, alto):
    PUENTE.audio.emit("mic" if any("SOURCE" in x for x in a) else "salida", "alternar")
    return 0


@orden("cava")
def _cava(a, sale, alto):
    return _hijo([PYTHON, str(GUIONES / "espectro.py"), ruta(a[a.index("-p") + 1])], sale, alto)


@orden("cliphist")
def _cliphist(a, sale, alto):
    r = PUENTE.portapapeles(a, None)
    if r is None:
        return 1
    sale(r)
    return 0


@orden("hyprpicker")
def _gotero(a, sale, alto):
    PUENTE.gotero.emit()
    return 0


@orden("kill", "killall")
def _kill(a, sale, alto):
    return 1


@orden("sleep")
def _sleep(a, sale, alto):
    alto.wait(float(a[0]))
    return 0


# ---------- guiones «bash -c» y archivos .sh ----------
def _switchwall(a, sale, alto):
    return _hijo([PYTHON, str(GUIONES / "colores.py"), *map(ruta, a)], sale, alto)


def _clima(m, sale, alto):
    import urllib.request
    url = m.group(1).replace("\\ ", "+").replace(" ", "+")
    with urllib.request.urlopen(url, timeout=20) as r:
        d = json.load(r)
    sale(json.dumps({"current": d["current_condition"][0], "location": d["nearest_area"][0], "astronomy": d["weather"][0]["astronomy"][0]}))
    return 0


def _baja(url, destino, agente=None, sobre=False):
    import urllib.request
    d = Path(ruta(destino))
    if d.exists() and not sobre:
        return 0
    d.parent.mkdir(parents=True, exist_ok=True)
    if url.startswith(("file:", "/")) or re.match(r"^[A-Za-z]:", url):
        shutil.copyfile(ruta(url), d)
        return 0
    q = urllib.request.Request(url, headers={"User-Agent": agente or "Mozilla/5.0"})
    with urllib.request.urlopen(q, timeout=20) as r:
        datos = r.read()
    t = d.with_name(d.name + ".parte")
    t.write_bytes(datos)
    os.replace(t, d)
    return 0


def _varias(pares):
    def f(m, sale, alto):
        for o in pares(m):
            c = INTERNAS[o[0]](o[1:], sale, alto)
        return c
    return f


BASH = [
    (r'echo "\$\(pidof kded6\)', lambda m, s, x: s(";\n") or 0),
    (r"magick '(?P<o>[^']+)' -resize (?P<n>\d+)x\d+ '(?P<d>[^']+)'", lambda m, s, x: _hijo(
        [PYTHON, str(GUIONES / "miniaturas.py"), "una", ruta(m["o"]), ruta(m["d"]), m["n"]], s, x)),
    (r"thumbgen-venv\.sh (?P<a>--size \S+ --machine_progress -d (?P<d>.+?)) \|\|", lambda m, s, x: _hijo(
        [PYTHON, str(GUIONES / "miniaturas.py"), *m["a"].split(" ", 4)[:4], ruta(m["d"])], s, x)),
    (r"curl[^|]*?(?:-s|--silent)[^|]*?[\"']?(https?://[^\s\"'|]*wttr\.in[^\"'|]*?)[\"']?\s*\|", _clima),
    (r"^\s*rm -rf '([^']+)';\s*mkdir -p '([^']+)'\s*$", _varias(lambda m: [["rm", "-rf", m[1]], ["mkdir", "-p", m[2]]])),
    (r"\[ -f (?P<f>.+?) \] \|\| curl [^']*'(?P<u>[^']+)' -o '(?P<d>[^']+)'(?:.*User-Agent: (?P<a>[^']+))?",
     lambda m, s, x: _baja(m["u"], m["d"], m["a"])),
    (r"^\s*(?:systemctl|loginctl) (?P<q>suspend|hibernate|poweroff)|^\s*(?P<r>reboot)|^\s*systemctl reboot (?P<fw>--firmware-setup)",
     lambda m, s, x: _energia([m["fw"]] if m["fw"] else [], s, x, m["q"] or "reboot")),
    (r"^\s*hyprctl hyprsunset (\w+)\s*(\S*)\s*$", lambda m, s, x: _hyprctl(["hyprsunset", m[1]] + ([m[2]] if m[2] else []), s, x)),
    (r"^\s*pidof hyprsunset", _varias(lambda m: [["true"]])),
    (r"^\s*pidof hyprlock", lambda m, s, x: _energia([], s, x, "lock-session")),
    (r"brightnessctl g\).*brightnessctl m", lambda m, s, x: (b := PUENTE.brillo()) is None or s(f"a b c {b} 100\n") or 0),
    (r"XDG_CURRENT_DESKTOP", lambda m, s, x: s("Windows,windows\n") or 0),
    (r"lscpu", lambda m, s, x: s(f"{PUENTE.mhz()}\n") or 0),
    (r"switchwall\.sh(.*)$", lambda m, s, x: _switchwall(shlex.split(m[1]), s, x)),
    (r"^\s*echo '(?P<t>.*)' > '(?P<f>.+)'\s*$", lambda m, s, x: Path(ruta(m["f"])).write_text(m["t"] + "\n", encoding="utf-8") and 0),
    (r"nmcli (-t -f TYPE,STATE d status|-t -f NAME c show --active|-f IN-USE)", lambda m, s, x: _nmcli(["sh", m[1]], s, x)),
    (r"lalo-luna\.sock|checkupdates|easyeffects|warp-cli|yt-dlp|pacman|fprintd|kded6|thermal_zone|hyprconfigurator|keyring", lambda m, s, x: 1),
    (r"^\s*\[ -f '?(?P<c>[^']+?)'? \] && rm -f '(?P<f>[^']+)'", _varias(lambda m: [["rm", "-f", m["f"]]])),
    (r"(?:\[ -f (?P<f>\S+) \] \|\| )?(?:echo|printf) '(?P<e>.*)' \| \S*cliphist (?P<q>decode|delete)(?P<r>.*)",
     lambda m, s, x: PUENTE.clip_guion(m, s)),
    (r"cliphist decode (?P<n>\d+)(?P<r>.*)", lambda m, s, x: PUENTE.clip_numero(m)),
    (r"grim (?:-o '(?P<p>[^']*)' '(?P<f>[^']+)'|- \| wl-copy)", lambda m, s, x: PUENTE.captura(m["p"], ruta(m["f"]) if m["f"] else None)),
]


def _bash(guion, resto):
    g = limpia(guion)
    if "/cuadro-*.png" in g:                               # app de fondos: los colores salen de un cuadro del video
        d = Path(ruta(resto[1]))
        for v in sorted(d.glob("cuadro-*.png"), key=lambda p: p.stat().st_mtime)[:-3]:
            v.unlink(missing_ok=True)
        return lambda sale, alto: _switchwall(["--image", resto[3]], sale, alto)
    for patron, f in BASH:
        m = re.search(patron, g, re.S)
        if m:
            return lambda sale, alto: f(m, sale, alto) or 0
    # Una sola orden simple («sh -c 'programa args'»): se prueba tal cual
    if not re.search(r"[|&;<>$`(){}\n]", g):
        try:
            partes = shlex.split(g)
        except ValueError:
            partes = []
        if partes:
            return ("simple", partes)
    return None


def _hijo(cmd, sale, alto):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=None if not WIN else subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                         env={**os.environ, **ENTORNO}, **SIN_VENTANA)
    threading.Thread(target=lambda: (alto.wait(), p.poll() is None and p.kill()), daemon=True).start()
    for linea in p.stdout:
        sale(linea.decode("utf-8", "replace"))
    c = p.wait()
    alto.set()
    return c


APPS = {"kitty": "wt", "foot": "wt", "konsole": "wt", "dolphin": "explorer", "nm-connection-editor": "ms-settings:network",
        "systemsettings": "ms-settings:", "pavucontrol": "ms-settings:sound", "pavucontrol-qt": "ms-settings:sound",
        "blueman-manager": "ms-settings:bluetooth", "plasma-systemmonitor": "taskmgr", "missioncenter": "taskmgr", "btop": "taskmgr"}
AJUSTES = [(r"kcm_bluetooth|blueman", "ms-settings:bluetooth"), (r"kcm_networkmanagement|nm-connection|nmtui", "ms-settings:network"),
           (r"pavucontrol|kcm_pulseaudio", "ms-settings:sound"), (r"kcm_users|passwd", "ms-settings:signinoptions"),
           (r"systemmonitor|missioncenter|btop|htop", "taskmgr"), (r"systemsettings|kcmshell", "ms-settings:")]


def resolver(cmd, env=None):
    """("interna", f(sale, alto) → código) o ("externa", [programa, args…])."""
    cmd = [str(x) for x in cmd]
    if not cmd or not cmd[0]:
        return "interna", lambda sale, alto: 127
    nombre = re.split(r"[\\/]", ruta(cmd[0]))[-1]
    if nombre in ("bash", "sh", "fish") and len(cmd) > 2 and cmd[1] in ("-c", "-lc"):
        if "ILLOGICAL_IMPULSE_VIRTUAL_ENV/bin/python" in cmd[2]:
            return resolver(["python3", *cmd[4:]])
        varias = [l.strip() for l in cmd[2].split(";") if l.strip()]
        if varias and all(re.match(r'^python3 "[^"]+" [\w\-]+$', l) for l in varias):          # varios pasos de un guion nuestro
            pasos = [shlex.split(l) for l in varias]
            return "interna", lambda sale, alto: [_corre_py(p[1:], sale, alto) for p in pasos][-1]
        ajuste = next((d for p, d in AJUSTES if re.search(p, cmd[2])), None)
        if ajuste and WIN:
            return "interna", lambda sale, alto: _lanza_app([ajuste]) or 0
        f = _bash(cmd[2], cmd[3:])
        if callable(f):
            return "interna", f
        if isinstance(f, tuple):
            return resolver(f[1], env)
        return _falta(cmd)
    if nombre in ("bash", "sh") and len(cmd) > 1:
        cmd, nombre = cmd[1:], re.split(r"[\\/]", ruta(cmd[1]))[-1]
    if nombre == "switchwall.sh":
        return "interna", lambda sale, alto: _switchwall(cmd[1:], sale, alto)
    if nombre in ("python3", "python", "python.exe"):
        return "externa", [PYTHON, *_guion(cmd[1:])]
    if nombre in ("ventanas.sh", "ventana.sh", "atajos.sh"):
        return "interna", lambda sale, alto: PUENTE.ventanas(nombre, cmd[1:]) or 0
    if nombre in ("abrir-musica.sh", "abrir-fondos.sh") or nombre == "abrir.sh" and "lalo-fondos" in cmd[0]:
        return "interna", lambda sale, alto: _app(nombre == "abrir-musica.sh", cmd[1:])
    if nombre == "least-busy-region-venv.sh":
        return "externa", [PYTHON, str(GUIONES / "zona_libre.py"), *[ruta(x) for x in cmd[1:]]]
    if nombre in INTERNAS:
        return "interna", lambda sale, alto: INTERNAS[nombre](cmd[1:], sale, alto)
    if nombre.endswith(".sh"):
        return _falta(cmd)
    if WIN:
        if nombre in APPS or shutil.which(cmd[0]) or os.path.exists(ruta(cmd[0])):
            return "externa", [shutil.which(APPS.get(nombre, cmd[0])) or ruta(cmd[0]), *cmd[1:]]
        return _falta(cmd)
    return _falta(cmd) if not shutil.which(cmd[0]) else ("externa", cmd)


def _app(musica, a):
    """Las dos apps de la colección (Música y Fondos) viven en la misma interfaz: se cargan la primera vez que se abren."""
    destino, f, *resto = ("musica", *a[:2]) if musica and a[:1] == ["buscar"] else ("musica", "abrir") if musica else \
        ("fondos", "toggle" if a[:1] == ["alternar"] else "open")
    if PUENTE.ipc(destino, f, resto) is None:
        PUENTE.abrir_qml.emit(f"{ENTORNO['XDG_CONFIG_HOME']}/quickshell/lalo-{destino}/shell.qml")
        if resto:
            PUENTE.ipc(destino, f, resto)
    return 0


def _guion(a):
    """Guion de Python: si hay versión para Windows en guiones/, esa; si no, el mismo de Linux."""
    r = ruta(a[0])
    propio = GUIONES / Path(r).name
    return [str(propio) if propio.exists() else r, *map(lambda x: ruta(x) if re.match(r"file://|/[A-Za-z]:/", x) else x, a[1:])]


def _corre_py(a, sale, alto):
    p = subprocess.run([PYTHON, *_guion(a)], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, env={**os.environ, **ENTORNO}, **SIN_VENTANA)
    sale(p.stdout.decode("utf-8", "replace"))
    return p.returncode


def _lanza_app(a):
    os.startfile(a[0]) if ":" in a[0] and not os.path.exists(a[0]) else subprocess.Popen(a)


def _falta(cmd):
    clave = " ".join(cmd)[:110].replace("\n", " ")
    if clave not in _dichas:
        _dichas.add(clave)
        print("[sin equivalente]", clave, file=sys.stderr)
    return "interna", lambda sale, alto: 127


def correr(f, sale, acaba):
    """Corre una orden interna en otro hilo. Devuelve el Event que la detiene."""
    alto = threading.Event()

    def hilo():
        try:
            c = f(lambda t: None if alto.is_set() else sale(t), alto)
        except Exception as e:                             # noqa: BLE001  una orden fallida no tumba la interfaz
            print("[orden]", type(e).__name__, e, file=sys.stderr)
            c = 1
        if not (alto.is_set() and c is None):
            try:
                acaba(int(c or 0))
            except RuntimeError:                           # el objeto ya no existe
                pass
    threading.Thread(target=hilo, daemon=True).start()
    return alto


def suelta(cmd, env=None):
    if not cmd:
        return
    tipo, que = resolver(cmd, env)
    if tipo == "interna":
        correr(que, lambda t: None, lambda c: None)
        return
    try:
        subprocess.Popen(que, env={**os.environ, **ENTORNO, **(env or {})}, stdin=subprocess.DEVNULL,
                         **({"creationflags": 0x08000200} if WIN else {"start_new_session": True}))
    except OSError as e:
        print("[orden]", que[0], e, file=sys.stderr)


def sin_ventana(p):
    """Qt ya crea los procesos sin consola cuando la interfaz corre con pythonw."""
