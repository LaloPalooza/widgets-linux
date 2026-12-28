"""Arranque: registra los módulos de Quickshell hechos aquí y carga shell.qml de end-4 con la colección.

  python -m nucleo.principal INTERFAZ [--config CARPETA] [--fotos CARPETA GUION]
INTERFAZ es la carpeta que hizo armar.py (con qs/ dentro)."""
import json
import os
import re
import sys
import threading
from pathlib import Path

os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
os.environ.setdefault("QT_QUICK_FLICKABLE_WHEEL_DECELERATION", "10000")
os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
from PySide6.QtCore import Q_ARG, Q_RETURN_ARG, QLocale, QMetaObject, QObject, Qt, QTimer, QUrl, Slot, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QFontDatabase  # noqa: E402
from PySide6.QtNetwork import QLocalServer, QLocalSocket  # noqa: E402
from PySide6.QtQml import (QQmlComponent, QQmlEngine, qmlRegisterSingletonInstance,  # noqa: E402
                           qmlRegisterSingletonType, qmlRegisterType, qmlRegisterUncreatableType)
from PySide6.QtWidgets import QApplication  # noqa: E402

from . import ordenes, servicios as s, tipos as t  # noqa: E402
from .ventana import Capas  # noqa: E402

WIN = sys.platform == "win32"
AQUI = Path(__file__).resolve().parent.parent
TUBO = "lalo-widgets-" + re.sub(r"\W", "", os.environ.get("USERNAME") or os.environ.get("USER") or "x")


ABRIDOR = b"""import QtQml
QtObject {
    property var vivos: []                       // si nadie los guarda, QML los borra
    function abre(u) {
        const c = Qt.createComponent(u)
        const o = c.status === Component.Ready ? c.createObject(null) : null
        if (!o) console.error("No se pudo abrir", u, c.errorString())
        vivos.push(o)
        return o
    }
}"""


def registrar(q):
    base = AQUI / "qml" / "base"

    def de_qml(uri, *nombres, **otros):
        for n, f in [(n, n) for n in nombres] + list(otros.items()):
            qmlRegisterType(QUrl.fromLocalFile(str(base / f"{f}.qml")), uri, 1, 0, n)

    def tipo(uri, **k):
        for n, c in k.items():
            qmlRegisterType(c, uri, 1, 0, n)

    def enum(uri, *cs):
        for c in cs:
            qmlRegisterUncreatableType(c, uri, 1, 0, c.__name__, "Solo valores")

    def unico(uri, nombre, o):
        qmlRegisterSingletonInstance(type(o), uri, 1, 0, nombre, o)
    n = "LaloNucleo"
    unico(n, "Capas", q["capas"])
    unico(n, "Avisos", q["avisos"])
    u = "Quickshell"
    de_qml(u, "Scope", "Singleton", "ShellRoot", "LazyLoader", "Variants", "Region", "PanelWindow", "FloatingWindow", "PopupWindow",
           "SystemClock", "QsMenuOpener", "QsMenuEntry", QsMenuAnchor="Inerte", PersistentProperties="Scope", Retainable="Inerte", RetainableLock="Inerte",
           BoundComponent="Inerte", QsMenuHandle="Inerte", Lados="Lados", Orillas="Orillas", Ancla="Ancla")
    tipo(u, ScriptModel=t.ScriptModel, ColorQuantizer=t.ColorQuantizer, QsWindow=t.QsWindow, ObjectModel=t.ObjectModel)
    enum(u, t.ExclusionMode, t.Edges, t.PopupAdjustment, t.Intersection, QsMenuButtonType, s.ShellScreen, s.DesktopEntry)
    unico(u, "Quickshell", q["global"])
    unico(u, "DesktopEntries", q["apps"])
    u = "Quickshell.Io"
    tipo(u, Process=t.Process, SplitParser=t.SplitParser, StdioCollector=t.StdioCollector, FileView=t.FileView, JsonAdapter=t.JsonAdapter,
         JsonObject=t.JsonObject, IpcHandler=t.IpcHandler, DataStreamParser=t.DataStreamParser)
    de_qml(u, "Socket", SocketServer="Inerte")
    enum(u, t.FileViewError)
    u = "Quickshell.Wayland"
    tipo(u, WlrLayershell=t.WlrLayershell)
    enum(u, t.WlrLayer, t.WlrKeyboardFocus, s.Toplevel)
    de_qml(u, "ScreencopyView", "WlSessionLock", "WlSessionLockSurface", IdleInhibitor="Inerte", IdleMonitor="Inerte", BackgroundEffect="Inerte")
    unico(u, "ToplevelManager", q["tops"])
    u = "Quickshell.Hyprland"
    tipo(u, GlobalShortcut=t.GlobalShortcut, HyprlandToplevel=s.HyprlandToplevelQml)
    enum(u, s.HyprlandMonitor, s.HyprlandWorkspace, s.HyprlandEvent)
    de_qml(u, "HyprlandFocusGrab", HyprlandWindow="Inerte")
    unico(u, "Hyprland", q["hypr"])
    u = "Quickshell.Widgets"
    de_qml(u, "IconImage", "ClippingRectangle", "ClippingWrapperRectangle", "WrapperRectangle", "WrapperItem", "WrapperMouseArea")
    u = "Quickshell.Services.Mpris"
    enum(u, s.MprisPlayer, s.MprisPlaybackState, s.MprisLoopState)
    unico(u, "Mpris", q["medios"])
    u = "Quickshell.Services.Pipewire"
    enum(u, s.PwNode, s.PwAudio, PwNodeType)
    de_qml(u, PwObjectTracker="Inerte", PwNodeLinkTracker="Inerte", PwNodePeakMonitor="Inerte")
    unico(u, "Pipewire", q["pw"])
    u = "Quickshell.Services.UPower"
    enum(u, s.UPowerDevice, s.UPowerDeviceState, s.PowerProfile, PerformanceDegradationReason)
    unico(u, "UPower", q["upower"])
    unico(u, "PowerProfiles", q["perfiles"])
    u = "Quickshell.Services.Notifications"
    enum(u, s.Notification, s.NotificationUrgency)
    de_qml(u, "NotificationServer", NotificationAction="Inerte")
    u = "Quickshell.Services.SystemTray"
    unico(u, "SystemTray", q["bandeja"])
    enum(u, SystemTrayItem, SystemTrayStatus)
    u = "Quickshell.Bluetooth"
    enum(u, s.BluetoothDevice, s.BluetoothAdapter, BluetoothDeviceState)
    unico(u, "Bluetooth", q["bt"])
    de_qml("Quickshell.Services.Pam", "PamContext")
    enum("Quickshell.Services.Pam", PamResult)
    de_qml("Quickshell.Services.Polkit", "PolkitAgent")
    de_qml("org.kde.kirigami", "Icon")
    de_qml("org.kde.syntaxhighlighting", "SyntaxHighlighter")
    qmlRegisterSingletonType(QUrl.fromLocalFile(str(base / "Repositorio.qml")), "org.kde.syntaxhighlighting", 1, 0, "Repository")


from enum import IntEnum  # noqa: E402
from PySide6.QtCore import QEnum  # noqa: E402


def _enum(nombre, **v):
    return type(nombre, (QObject,), {"__module__": __name__, "E": QEnum(IntEnum("E", v))})


QsMenuButtonType = _enum("QsMenuButtonType", **{"None": 0, "CheckBox": 1, "RadioButton": 2})
PwNodeType = _enum("PwNodeType", Untracked=0, Audio=1, Video=2, Stream=4, Source=8, Sink=16, AudioSource=9, AudioSink=17, VideoSource=10,
                   AudioOutStream=5, AudioInStream=13)
PerformanceDegradationReason = _enum("PerformanceDegradationReason", **{"None": 0, "LapDetected": 1, "HighTemperature": 2})
SystemTrayStatus = _enum("SystemTrayStatus", Passive=0, Active=1, NeedsAttention=2)
BluetoothDeviceState = _enum("BluetoothDeviceState", Disconnected=0, Connected=1, Disconnecting=2, Connecting=3)
PamResult = _enum("PamResult", Success=0, Failed=1, Error=2, MaxTries=3)


class SystemTrayItem(QObject):
    pass


class Mando(QObject):
    """Tubo con nombre: «qs ipc call» desde fuera (atajos, pruebas). Un renglón JSON por pedido."""
    def __init__(self, puente, parent=None):
        super().__init__(parent)
        self.p = puente
        QLocalServer.removeServer(TUBO)
        self.sv = QLocalServer(self)
        self.sv.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.sv.newConnection.connect(self._nuevo)
        self.sv.listen(TUBO)

    def _nuevo(self):
        c = self.sv.nextPendingConnection()
        c.readyRead.connect(lambda: self._lee(c))
        c.disconnected.connect(c.deleteLater)

    def _lee(self, c):
        while c.canReadLine():
            try:
                d = json.loads(bytes(c.readLine()))
                if d.get("op") == "atajo":
                    g = t.GlobalShortcut.TODOS.get(d["nombre"])
                    r = "sin atajo" if g is None else ""
                    if g:
                        (g.pressed if d.get("abajo", True) else g.released).emit()
                elif d.get("op") == "orden":
                    ordenes.suelta([str(x) for x in d["cmd"]])
                    r = "ok"
                elif d.get("op") == "hypr":
                    self.p.e.despachar(d["texto"])
                    r = "ok"
                elif d.get("op") == "mpv":
                    from . import musica
                    r = (musica.Tocador.YO or musica.Tocador(s.Medios.YO)).orden(d["orden"])
                elif d.get("op") == "hyprctl":
                    r = self.p.hypr(d["que"])
                elif d.get("op") == "salir":
                    r = "ok"
                    QTimer.singleShot(50, QApplication.quit)
                else:
                    r = self.p.ipc(d["destino"], d["funcion"], d.get("args", []))
                    r = "sin función" if r is None else r
            except (ValueError, KeyError) as e:
                r = f"error: {e}"
            c.write((json.dumps(r) + "\n").encode())
            c.flush()


def mandar(d, espera=4000):
    c = QLocalSocket()
    c.connectToServer(TUBO)
    if not c.waitForConnected(1000):
        return None
    c.write((json.dumps(d) + "\n").encode())
    c.waitForBytesWritten(1000)
    c.waitForReadyRead(espera)
    r = bytes(c.readAll()).decode()
    return json.loads(r) if r else ""


def sincroniza(interfaz, casa):
    """Lo que en Linux va en ~/.config: los programas se actualizan siempre; los ajustes solo si faltan."""
    import shutil
    for o in (interfaz / "config").rglob("*"):
        d = casa / "config" / o.relative_to(interfaz / "config")
        if o.is_file() and (not d.exists() or (o.suffix == ".py" or "quickshell" in o.parts) and o.read_bytes() != d.read_bytes()):
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(o, d)


def registro(casa):
    """Sin consola (pythonw) no hay salida: va a registro.txt, que empieza de nuevo cada vez."""
    if sys.stdout is None or sys.stderr is None:
        casa.mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = open(casa / "registro.txt", "w", encoding="utf-8", errors="replace", buffering=1)


def primera(interfaz, casa):
    """Primera vez: configuración inicial, el fondo que ya tenía Windows y sus colores."""
    cfg = casa / "config" / "illogical-impulse" / "config.json"
    if cfg.exists():
        return
    fondo = ""
    if WIN:
        from . import win
        fondo = win.fondo_actual()
    if not fondo or not Path(fondo).is_file():
        fondo = str(interfaz / "qs/assets/images/default_wallpaper.png")
    copia = casa / "datos" / ("fondo-inicial" + (Path(fondo).suffix or ".jpg"))      # el de Windows puede cambiar o borrarse
    copia.write_bytes(Path(fondo).read_bytes())
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(json.dumps({"background": {"wallpaperPath": ("/" if WIN else "") + str(copia).replace("\\", "/"), "parallax": {"workspaceZoom": 1, "enableWorkspace": False, "enableSidebar": False}}, "sidebar": {"cornerOpen": {"bottom": False}},
                                "language": {"ui": "es_MX"}, "cheatsheet": {"superKey": "Win"}}))
    estado = casa / "estado/quickshell/user"
    estado.mkdir(parents=True, exist_ok=True)
    (estado / "first_run.txt").write_text("Windows\n")
    import subprocess
    subprocess.run([sys.executable, str(AQUI / "guiones/colores.py"), "--noswitch"], env={**os.environ, **ordenes.ENTORNO}, **ordenes.SIN_VENTANA)


def destino(b):
    """Programa al que apunta un acceso directo (.lnk), leído del archivo; "" si no lo dice."""
    import struct
    if len(b) < 78 or b[:4] != b"L\0\0\0":
        return ""
    banderas, i = struct.unpack_from("<I", b, 20)[0], 76
    if banderas & 1:                                       # lista de identificadores: se salta
        i += 2 + struct.unpack_from("<H", b, i)[0]
    if not banderas & 2 or len(b) < i + 28:
        return ""
    cabeza, tipo, _, local = struct.unpack_from("<4I", b, i + 4)
    if not tipo & 1:
        return ""
    if cabeza >= 36:
        t = b[i + struct.unpack_from("<I", b, i + 28)[0]:].decode("utf-16-le", "ignore")
        return t.split("\0")[0]
    return b[i + local:].split(b"\0")[0].decode("mbcs" if WIN else "cp1252", "replace")


def ancladas():
    """Apps ancladas en la barra de Windows, por el nombre de su .exe."""
    n = []
    for f in sorted((Path(os.environ["APPDATA"]) / "Microsoft/Internet Explorer/Quick Launch/User Pinned/TaskBar").glob("*.lnk"), key=lambda x: x.stat().st_mtime):
        try:
            x = destino(f.read_bytes()).replace("\\", "/").rsplit("/", 1)[-1].lower()
        except (OSError, ValueError, IndexError):
            continue
        if x.endswith(".exe") and not x.endswith("_proxy.exe") and x not in ("explorer.exe", "update.exe"):
            n.append(x[:-4])
    return n


def dock(casa):
    """Una sola vez, también a quien ya tenía la configuración: end-4 trae apagado el dock de abajo y con apps de Linux.
    Aquí hace de barra de tareas; después manda lo que se elija en Ajustes."""
    marca, cfg = casa / "config/lalo-widgets/dock-abajo", casa / "config/illogical-impulse/config.json"
    if marca.exists():
        return
    try:
        c = json.loads(cfg.read_text(encoding="utf-8"))
        d = c.setdefault("dock", {})
        d.update(enable=True, pinnedOnStartup=True)
        if set(d.get("pinnedApps", [])) <= {"org.kde.dolphin", "kitty"}:
            d["pinnedApps"] = list(dict.fromkeys(["explorer", *((ancladas() if WIN else []) or ["msedge"])]))[:9]
        nuevo = cfg.with_name("config.json.nuevo")
        nuevo.write_text(json.dumps(c, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(nuevo, cfg)
        marca.parent.mkdir(parents=True, exist_ok=True)
        marca.touch()
    except (OSError, ValueError, AttributeError, KeyError) as e:
        print("[dock]", type(e).__name__, e, file=sys.stderr)


def main():
    args = sys.argv[1:]
    if "--salir" in args:
        QApplication(sys.argv[:1])
        mandar({"op": "salir"})
        return 0
    if "--vive" in args:                                   # instalador.ps1: ¿abrió bien la versión nueva?
        QApplication(sys.argv[:1])
        r = mandar({"destino": "novedades", "funcion": "nacida"})
        return 0 if isinstance(r, str) and r.isdigit() else 1
    interfaz = Path(args[0]).resolve()
    casa = Path(args[args.index("--config") + 1] if "--config" in args else interfaz.parent / "datos").resolve()
    registro(casa)
    import faulthandler
    faulthandler.enable(sys.stderr)
    faulthandler.dump_traceback_later(90, file=sys.stderr)
    if "--espera" in args and WIN:                         # se reabre sola: que termine la anterior
        import ctypes
        k = ctypes.WinDLL("kernel32")
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x100000, False, int(args[args.index("--espera") + 1]))
        if h:
            k.WaitForSingleObject(ctypes.c_void_p(h), 20000)
        import time
        time.sleep(1)
    if "LALO_DIBUJO" not in os.environ and (casa / "dibujo").exists():      # la forma que sí mostró la barra en este equipo (escritorio.py)
        os.environ["LALO_DIBUJO"] = (casa / "dibujo").read_text().strip()
    dibujo = os.environ.get("LALO_DIBUJO", "")
    if dibujo == "software":
        os.environ["QSG_RHI_PREFER_SOFTWARE_RENDERER"] = "1"
    elif dibujo == "opengl":
        os.environ["QSG_RHI_BACKEND"] = "opengl"
    os.environ.setdefault("QSG_INFO", "1")                 # el registro dice con qué se dibuja
    limpia = lambda p: str(p).replace("\\", "/")  # noqa: E731
    env = {"HOME": limpia(Path.home()), "XDG_CONFIG_HOME": limpia(casa / "config"), "XDG_STATE_HOME": limpia(casa / "estado"),
           "XDG_CACHE_HOME": limpia(casa / "cache"), "XDG_DATA_HOME": limpia(casa / "datos"), "XDG_RUNTIME_DIR": limpia(casa / "tmp"),
           "LALO_TMP": limpia(casa / "tmp"), "PYTHONUTF8": "1", "HYPRLAND_INSTANCE_SIGNATURE": "windows", "PYTHONIOENCODING": "utf-8", "LALO_INTERFAZ": limpia(interfaz),
           "LALO_TUBO": TUBO, "LALO_PID": str(os.getpid()), "PYTHONPATH": os.pathsep.join([str(AQUI / "guiones" / "apoyo"), str(AQUI)] if WIN else [str(AQUI)])}
    for v in env.values():
        if v.startswith(limpia(casa)):
            Path(v).mkdir(parents=True, exist_ok=True)
    ordenes.ENTORNO.update(env)
    ordenes.TEMPORAL = env["LALO_TMP"]
    os.environ.update({k: v for k, v in env.items() if k != "PYTHONPATH"})
    sincroniza(interfaz, casa)
    primera(interfaz, casa)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("quickshell")
    app.setQuitOnLastWindowClosed(False)
    otra = None if "--otra" in args else mandar({"destino": "", "funcion": ""})
    if otra:
        print("Ya está abierta")
        return 0
    if otra == "" and WIN:                                 # está, pero trabada: se cierra y se abre esta
        from . import win
        try:
            viejo = int((casa / "tmp/latido").read_text())
        except (OSError, ValueError):
            viejo = 0
        if not viejo or os.path.dirname(win.exe(viejo)).lower() != os.path.dirname(sys.executable).lower():
            print("Ya está abierta")
            return 0
        print("La anterior estaba trabada: se cierra", flush=True)
        os.kill(viejo, 9)
        import time
        time.sleep(3)
    dock(casa)
    for f in sorted((interfaz / "fuentes").glob("*.[to]tf")):
        QFontDatabase.addApplicationFont(str(f))

    def mensaje(tipo, ctx, texto):
        print(texto, file=sys.stderr, flush=True)
    qInstallMessageHandler(mensaje)
    import platform
    print("Equipo:", platform.platform(), platform.machine(), "|", *[f"{x.name()} {x.geometry().width()}x{x.geometry().height()} a {x.devicePixelRatio():.2f}" for x in app.screens()],
          "| dibujo:", dibujo or "tarjeta", flush=True)

    q = {"global": s.QuickshellGlobal(interfaz / "qs")}
    q["escritorio"] = s.Escritorio(lambda: q["global"]._s)
    q["capas"] = Capas(lambda: q["global"]._s)
    q.update(hypr=s.Hyprland(q["escritorio"]), tops=s.ToplevelManager(q["escritorio"]), pw=s.Pipewire(), avisos=s.Avisos(),
             medios=s.Medios(casa / "cache" / "tapas"), upower=s.UPower(), perfiles=s.PowerProfiles(), bandeja=s.SystemTray(),
             bt=s.Bluetooth(), apps=s.DesktopEntries())
    p = ordenes.PUENTE = s.Puente(q["escritorio"], q["pw"])
    p.clip = s.Portapapeles(casa / "estado" / "portapapeles")
    p.avisar.connect(q["avisos"].avisar)
    registrar(q)
    # Después de registrar: un motor creado antes no reconoce bien los tipos hechos en Python
    QLocale.setDefault(QLocale(QLocale.Language.Spanish, QLocale.Country.Mexico))        # fechas y días como en Linux
    motor = QQmlEngine()
    motor.quit.connect(app.quit)
    t.FileView.MOTOR = motor
    p.motor = motor
    motor.addImageProvider("icono", s.Iconos(interfaz))
    motor.addImageProvider("foto", q["capas"].fotos)
    motor.addImportPath(str(interfaz))

    c = QQmlComponent(motor)
    c.setData(ABRIDOR, QUrl())
    q["abridor"] = abridor = c.create()

    # Desde QML y no con QQmlComponent.create(): esa llamada retiene a Python, y si el archivo carga otro (Loader) y el hilo
    # que lee QML también lo necesita, se quedan esperándose para siempre.
    def abrir(archivo):
        o = QMetaObject.invokeMethod(abridor, "abre", Qt.ConnectionType.DirectConnection, Q_RETURN_ARG("QVariant"),
                                     Q_ARG("QVariant", QUrl.fromLocalFile(archivo)))
        return o
    p.abrir_qml.connect(abrir)
    if WIN:
        from . import escritorio
        q["win"] = escritorio.Arreglos(q["capas"], q["global"], casa)
        app.aboutToQuit.connect(q["win"].deshacer)
    if abrir(str(interfaz / "qs" / "shell.qml")) is None:
        print("No se pudo cargar la interfaz", flush=True)
        if WIN:
            q["win"].deshacer()
        sys.stdout.flush()
        os._exit(1)                                        # con «return», los hilos de audio dejaban el proceso vivo y a Windows sin barra
    q["mando"] = Mando(p)
    if WIN:
        import subprocess
        (casa / "config/lalo-widgets/saliendo").unlink(missing_ok=True)
        q["escolta"] = subprocess.Popen([sys.executable, "-m", "nucleo.escolta", str(os.getpid()), str(casa), TUBO, str(interfaz)], cwd=str(AQUI), **ordenes.SIN_VENTANA)
    print("LISTA", flush=True)
    try:
        animado = json.loads((casa / "config/lalo-widgets/fondo-animado.json").read_text(encoding="utf-8")).get("tipo")
    except (OSError, ValueError):
        animado = ""
    if animado:                                            # como en Linux: el fondo animado vuelve al iniciar sesión
        ordenes.ENTORNO["LALO_FONDOS_OCULTO"] = "1"
        abrir(str(casa / "config/quickshell/lalo-fondos/shell.qml"))
        ordenes.ENTORNO.pop("LALO_FONDOS_OCULTO")
    r = app.exec()
    for v in app.topLevelWindows():
        v.hide()
    if "escolta" in q:
        (casa / "config/lalo-widgets/saliendo").touch()
        try:
            q["escolta"].wait(6)                           # devuelve las ventanas a su lugar antes de terminar
        except Exception:                                  # noqa: BLE001
            pass
    sys.stdout.flush()
    os._exit(r)                                            # los hilos de audio y medios no deben retener la salida


if __name__ == "__main__":
    sys.exit(main())
