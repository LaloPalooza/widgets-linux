"""Tipos de Quickshell (Quickshell y Quickshell.Io) hechos en Python. Se registran en el módulo LaloNucleo, que reexportan los qmldir."""
import json
import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import (ClassInfo, Property, QAbstractListModel, QByteArray, QEnum, QFileSystemWatcher, QModelIndex, QObject, QProcess,
                            QProcessEnvironment, Qt, QTimer, QUrl, SIGNAL, Signal, Slot)
from PySide6.QtGui import QColor, QImage, QImageReader
from PySide6.QtQml import QJSValue, QmlAttached
from enum import IntEnum
from shiboken6 import getCppPointer

from . import ordenes

URI = "LaloNucleo"


def local(ruta):
    """Ruta de archivo a partir de una ruta o una URL file://."""
    r = str(ruta or "")
    if r.startswith("file:"):
        return QUrl(r).toLocalFile() or r[7:]
    if sys.platform == "win32" and len(r) > 2 and r[0] == "/" and r[2] == ":":     # /C:/… : lo que queda al quitar «file://» en QML
        return r[1:]
    return r


def _cpu():
    import psutil
    t = psutil.cpu_times()
    return f"cpu  {t.user * 100:.0f} 0 {t.system * 100:.0f} {t.idle * 100:.0f} 0 0 0 0 0 0\n"


def _memoria():
    import psutil
    m, s = psutil.virtual_memory(), psutil.swap_memory()
    return "".join(f"{k}: {v // 1024} kB\n" for k, v in (("MemTotal", m.total), ("MemFree", m.free), ("MemAvailable", m.available),
                                                          ("SwapTotal", s.total), ("SwapFree", s.free)))


def _red():
    import psutil
    r = psutil.net_io_counters()
    return f"\n\n  eth0: {r.bytes_recv} 0 0 0 0 0 0 0 {r.bytes_sent} 0 0 0 0 0 0 0\n"


def _encendido():
    import time

    import psutil
    return f"{time.time() - psutil.boot_time():.2f} 0\n"


# Lo que end-4 lee de /proc y no existe en Windows
VIRTUALES = {"/proc/stat": _cpu, "/proc/meminfo": _memoria, "/proc/net/dev": _red, "/proc/uptime": _encendido,
             "/etc/os-release": lambda: 'ID=windows\nNAME="Windows"\nPRETTY_NAME="Windows"\nLOGO=microsoft\n'}


def puntero(o):
    return getCppPointer(o)[0]


def a_python(v):
    return v.toVariant() if isinstance(v, QJSValue) else v


# ---------- enumeraciones ----------
class ExclusionMode(QObject):
    @QEnum
    class E(IntEnum):
        Normal = 0
        Ignore = 1
        Auto = 2


class WlrLayer(QObject):
    @QEnum
    class E(IntEnum):
        Background = 0
        Bottom = 1
        Top = 2
        Overlay = 3


class WlrKeyboardFocus(QObject):
    E = QEnum(IntEnum("E", {"None": 0, "Exclusive": 1, "OnDemand": 2}))


class Edges(QObject):
    E = QEnum(IntEnum("E", {"None": 0, "Top": 1, "Left": 2, "Right": 4, "Bottom": 8}))


class FileViewError(QObject):
    @QEnum
    class E(IntEnum):
        Success = 0
        Unknown = 1
        FileNotFound = 2
        PermissionDenied = 3
        NotAFile = 4


class PopupAdjustment(QObject):
    E = QEnum(IntEnum("E", {"None": 0, "SlideX": 1, "SlideY": 2, "Slide": 3, "FlipX": 4, "FlipY": 8, "Flip": 12, "All": 15}))


class Intersection(QObject):
    @QEnum
    class E(IntEnum):
        Combine = 0
        Subtract = 1
        Intersect = 2
        Xor = 3


# ---------- listas ----------
class ObjectModel(QAbstractListModel):
    """ScriptModel y ObjectModel: una lista con la propiedad «values» que avisa solo de lo que cambió."""
    valuesChanged = Signal()
    objectPropChanged = Signal()
    ROL = Qt.ItemDataRole.UserRole + 1

    def __init__(self, parent=None):
        super().__init__(parent)
        self._v, self._clave = [], ""

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._v)

    def data(self, i, rol=ROL):
        return self._v[i.row()] if i.isValid() and i.row() < len(self._v) else None

    def roleNames(self):
        return {self.ROL: QByteArray(b"modelData")}

    def _llave(self, x):
        x = a_python(x)
        if isinstance(x, QObject):
            return id(x)
        if self._clave and isinstance(x, dict):
            return repr(x.get(self._clave))
        return repr(x)

    def poner(self, nuevos):
        nuevos = list(a_python(nuevos) or [])
        a, b = [self._llave(x) for x in self._v], [self._llave(x) for x in nuevos]
        if a == b:
            self._v = nuevos
            if self._clave and nuevos:
                self.dataChanged.emit(self.index(0), self.index(len(nuevos) - 1))
            self.valuesChanged.emit()
            return
        ini = 0
        while ini < min(len(a), len(b)) and a[ini] == b[ini]:
            ini += 1
        fin = 0
        while fin < min(len(a), len(b)) - ini and a[-1 - fin] == b[-1 - fin]:
            fin += 1
        if len(a) - fin > ini:
            self.beginRemoveRows(QModelIndex(), ini, len(a) - fin - 1)
            self._v = self._v[:ini] + self._v[len(a) - fin:]
            self.endRemoveRows()
        if len(b) - fin > ini:
            self.beginInsertRows(QModelIndex(), ini, len(b) - fin - 1)
            self._v = nuevos
            self.endInsertRows()
        self._v = nuevos
        self.valuesChanged.emit()

    values = Property("QVariantList", lambda s: s._v, poner, notify=valuesChanged)

    def _pon_clave(self, v):
        self._clave = v
        self.objectPropChanged.emit()
    objectProp = Property(str, lambda s: s._clave, _pon_clave, notify=objectPropChanged)

    @Slot("QVariant", result=int)
    def indexOf(self, x):
        k = self._llave(x)
        return next((i for i, y in enumerate(self._v) if self._llave(y) == k), -1)


class ScriptModel(ObjectModel):
    pass


# ---------- procesos ----------
class DataStreamParser(QObject):
    def recibe(self, texto):
        pass

    def fin(self):
        pass


class SplitParser(DataStreamParser):
    read = Signal(str, arguments=["data"])
    splitMarkerChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._m, self._b = "\n", ""

    def _pon(self, v):
        self._m = v
        self.splitMarkerChanged.emit()
    splitMarker = Property(str, lambda s: s._m, _pon, notify=splitMarkerChanged)

    def recibe(self, t):
        if not self._m:
            self.read.emit(t)
            return
        *lineas, self._b = (self._b + t).split(self._m)
        for x in lineas:
            self.read.emit(x[:-1] if self._m == "\n" and x.endswith("\r") else x)

    def fin(self):
        b, self._b = self._b, ""
        if b:
            self.read.emit(b.rstrip("\r"))


class StdioCollector(DataStreamParser):
    streamFinished = Signal()
    dataChanged = Signal()
    waitForEndChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._t, self._b, self._w = "", "", True

    def _pon(self, v):
        self._w = v
        self.waitForEndChanged.emit()
    waitForEnd = Property(bool, lambda s: s._w, _pon, notify=waitForEndChanged)
    text = Property(str, lambda s: s._t, notify=dataChanged)
    data = Property(str, lambda s: s._t, notify=dataChanged)

    def recibe(self, t):
        self._b += t
        if not self._w:
            self._t = self._b
            self.dataChanged.emit()

    def fin(self):
        self._t, self._b = self._b, ""
        self.dataChanged.emit()
        self.streamFinished.emit()


class Process(QObject):
    """Igual que Process de Quickshell. Las órdenes de Linux las atiende ordenes.py; python3 usa el Python incluido."""
    started = Signal()
    exited = Signal(int, int, arguments=["exitCode", "exitStatus"])
    runningChanged = Signal()
    commandChanged = Signal()
    cambio = Signal()
    _sale = Signal(str)
    _acaba = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cmd, self._env, self._dir, self._corre, self._quiere = [], {}, "", False, False
        self._out = self._err = None
        self._stdin = self._limpia = False
        self._p = self._tarea = None
        self._listo = False
        self._sale.connect(self._linea)
        self._acaba.connect(lambda c: self._termina(c, 0))
        QTimer.singleShot(0, self._arranque)           # como en Quickshell: «running: true» espera a que esté completo

    def _arranque(self):
        self._listo = True
        if self._quiere and not self._corre:
            self._lanza()

    def _pon_cmd(self, v):
        self._cmd = [str(x) for x in (a_python(v) or [])]
        self.commandChanged.emit()
        if self._quiere and self._listo and not self._corre:
            self._lanza()
    command = Property("QVariantList", lambda s: s._cmd, _pon_cmd, notify=commandChanged)

    def _pon_corre(self, v):
        self._quiere = v
        if not self._listo:
            return
        if v and not self._corre:
            self._lanza()
        elif not v and self._corre:
            self._mata()
    running = Property(bool, lambda s: s._corre, _pon_corre, notify=runningChanged)

    environment = Property("QVariant", lambda s: s._env, lambda s, v: (setattr(s, "_env", a_python(v) or {}), s.cambio.emit())[0], notify=cambio)
    workingDirectory = Property(str, lambda s: s._dir, lambda s, v: (setattr(s, "_dir", v), s.cambio.emit())[0], notify=cambio)
    clearEnvironment = Property(bool, lambda s: s._limpia, lambda s, v: (setattr(s, "_limpia", v), s.cambio.emit())[0], notify=cambio)
    stdinEnabled = Property(bool, lambda s: s._stdin, lambda s, v: s._pon_stdin(v), notify=cambio)
    stdout = Property(DataStreamParser, lambda s: s._out, lambda s, v: (setattr(s, "_out", v), s.cambio.emit())[0], notify=cambio)
    stderr = Property(DataStreamParser, lambda s: s._err, lambda s, v: (setattr(s, "_err", v), s.cambio.emit())[0], notify=cambio)

    def _pon_stdin(self, v):
        self._stdin = v
        if not v and self._p is not None:
            self._p.closeWriteChannel()
        self.cambio.emit()

    processId = Property("QVariant", lambda s: s._p.processId() if s._p is not None else None, notify=runningChanged)

    def _lanza(self):
        if not self._cmd or self._corre:
            return
        self._corre = True
        plan = ordenes.resolver(self._cmd, self._env)
        self.runningChanged.emit()
        if plan[0] == "interna":
            self.started.emit()
            self._tarea = ordenes.correr(plan[1], self._sale.emit, self._acaba.emit)
            return
        p = QProcess(self)
        e = QProcessEnvironment() if self._limpia else QProcessEnvironment.systemEnvironment()
        for k, v in {**ordenes.ENTORNO, **self._env}.items():
            if v is None:
                e.remove(k)
            else:
                e.insert(k, str(v))
        p.setProcessEnvironment(e)
        if self._dir:
            p.setWorkingDirectory(local(self._dir))
        ordenes.sin_ventana(p)
        p.readyReadStandardOutput.connect(lambda: self._lee(p.readAllStandardOutput(), "_dec", self._out))
        p.readyReadStandardError.connect(lambda: self._lee(p.readAllStandardError(), "_dec2", self._err))
        p.started.connect(self.started)
        p.finished.connect(lambda c, s: self._termina(c, s.value))
        p.errorOccurred.connect(lambda err: err == QProcess.ProcessError.FailedToStart and self._termina(127, 1))
        import codecs
        self._dec, self._dec2 = (codecs.getincrementaldecoder("utf-8")("replace") for _ in "ab")
        self._p = p
        p.start(plan[1][0], plan[1][1:])
        if not self._stdin:
            p.closeWriteChannel()

    def _lee(self, datos, dec, a):
        t = getattr(self, dec).decode(bytes(datos))
        if a is not None and t:
            a.recibe(t)

    @Slot(str)
    def _linea(self, t):
        if self._corre and self._out is not None:
            self._out.recibe(t)

    def _termina(self, codigo, estado):
        if not self._corre:
            return
        self._corre = self._quiere = False
        for x in (self._out, self._err):
            if x is not None:
                x.fin()
        p, self._p, self._tarea = self._p, None, None
        if p is not None:
            p.deleteLater()
        self.runningChanged.emit()
        self.exited.emit(codigo, estado)

    def _mata(self):
        if self._tarea is not None:
            self._tarea.set()
            self._termina(15, 1)
        elif self._p is not None:
            (self._p.kill if sys.platform == "win32" else self._p.terminate)()

    @Slot("QVariant")
    def exec(self, ctx):
        ctx = a_python(ctx)
        if isinstance(ctx, dict):
            self._env = ctx.get("environment", self._env) or {}
            self._dir = ctx.get("workingDirectory", self._dir)
            ctx = ctx.get("command", [])
        if self._corre:
            p = self._p
            self._mata()
            if p is not None and self._corre:
                p.waitForFinished(500)
        self._quiere = False
        self.command = ctx
        self._listo = True
        self.running = True

    @Slot(str)
    def write(self, t):
        if self._p is not None:
            self._p.write(t.encode())

    @Slot(int)
    def signal(self, n):
        self._mata()

    @Slot()
    def startDetached(self):
        ordenes.suelta(self._cmd, self._env)


# ---------- archivos ----------
class JsonObject(QObject):
    """Objeto cuyas propiedades QML se guardan como JSON. Avisa hacia arriba cuando cambia cualquiera."""
    cambio = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._nombres = None
        self._mudo = False

    def nombres(self):
        if self._nombres is None:
            m, js = self.metaObject(), FileView.MOTOR.toScriptValue(self)
            fuera = {"objectName"}
            self._nombres = []
            avisa = lambda *_: self._avisa()  # noqa: E731  con el método a secas, PySide no entrega la señal en objetos hechos en QML
            for i in range(QObject.staticMetaObject.propertyCount(), m.propertyCount()):
                p = m.property(i)
                if p.name() in fuera:
                    continue
                v = js.property(p.name())
                v = v.toQObject() if v.isQObject() else None
                hijo = v if isinstance(v, JsonObject) else None
                self._nombres.append((p.name(), hijo))
                if hijo is not None:
                    hijo.nombres()
                    hijo.cambio.connect(avisa)
                elif p.hasNotifySignal():
                    QObject.connect(self, SIGNAL(bytes(p.notifySignal().methodSignature()).decode()), avisa)
        return self._nombres

    def _avisa(self, *_):
        if not self._mudo:
            self.cambio.emit()


class JsonAdapter(JsonObject):
    adapterUpdated = Signal()


_JS = {}


def _js(motor, nombre):
    if (id(motor), nombre) not in _JS:
        _JS[id(motor), nombre] = motor.evaluate({
            "lee": "(function(o, k) { const s = JSON.stringify(o[k]); return s === undefined ? 'null' : s })",
            "pon": "(function(o, k, s) { try { o[k] = JSON.parse(s) } catch (e) { return String(e) } return '' })"}[nombre])
    return _JS[id(motor), nombre]


@ClassInfo(DefaultProperty="adapter")
class FileView(QObject):
    loaded = Signal()
    loadedChanged = Signal()
    loadFailed = Signal(int, arguments=["error"])
    saved = Signal()
    saveFailed = Signal(int, arguments=["error"])
    fileChanged = Signal()
    adapterUpdated = Signal()
    textChanged = Signal()
    pathChanged = Signal()
    cambio = Signal()
    MOTOR = None

    def __init__(self, parent=None):
        super().__init__(parent)
        self._ruta, self._t, self._ok = "", b"", False
        self._mira = self._mudo = False
        self._pre = True
        self._bloquea = False
        self._avisa_err = True
        self._ad = None
        self._w = None
        self._firma = None
        self._nacido = False
        QTimer.singleShot(0, self._nace)

    def _nace(self):
        self._nacido = True
        if self._pre and self._ruta:
            self.reload()

    def _pon_ruta(self, v):
        v = local(v)
        if v == self._ruta:
            return
        self._ruta = v
        self.pathChanged.emit()
        if self._nacido:
            self.reload()
    path = Property(str, lambda s: s._ruta, _pon_ruta, notify=pathChanged)

    def _p(nombre):          # noqa: N805
        return lambda s: getattr(s, nombre), lambda s, v: (setattr(s, nombre, v), s.cambio.emit(), s._vigila())[0]
    watchChanges = Property(bool, *_p("_mira"), notify=cambio)
    preload = Property(bool, *_p("_pre"), notify=cambio)
    blockLoading = Property(bool, *_p("_bl"), notify=cambio)
    blockAllReads = Property(bool, *_p("_ba"), notify=cambio)
    blockWrites = Property(bool, *_p("_bloquea"), notify=cambio)
    atomicWrites = Property(bool, *_p("_at"), notify=cambio)
    printErrors = Property(bool, *_p("_avisa_err"), notify=cambio)
    _bl = _ba = False
    _at = True

    def _pon_ad(self, v):
        self._ad = v
        self.cambio.emit()
        if v is not None:
            QTimer.singleShot(0, self._engancha)

    def _engancha(self):
        if self._ad is not None and not getattr(self._ad, "_atado", False):
            self._ad._atado = True
            self._ad.nombres()
            self._ad.cambio.connect(lambda: self._cambio_ad())

    def _cambio_ad(self):
        self.adapterUpdated.emit()
        self._ad.adapterUpdated.emit()
    adapter = Property(JsonAdapter, lambda s: s._ad, _pon_ad, notify=cambio)
    isLoaded = Property(bool, lambda s: s._ok, notify=textChanged)
    # «loaded» es señal y propiedad en Quickshell; aquí la propiedad la dan text() y onLoaded

    def _vigila(self):
        if not self._mira or not self._ruta:
            return
        if self._w is None:
            self._w = QFileSystemWatcher(self)
            self._w.fileChanged.connect(self._movio)
            self._w.directoryChanged.connect(self._movio)
        carpeta = os.path.dirname(self._ruta)
        quiere = {x for x in (self._ruta, carpeta) if os.path.exists(x)}
        ya = set(self._w.files() + self._w.directories())
        if ya - quiere:
            self._w.removePaths(list(ya - quiere))
        if quiere - ya:
            self._w.addPaths(list(quiere - ya))

    def _huella(self):
        try:
            s = os.stat(self._ruta)
            return s.st_mtime_ns, s.st_size
        except OSError:
            return None

    def _movio(self, *_):
        self._vigila()
        h = self._huella()
        if h != self._firma:
            self._firma = h
            if h is not None:
                self.fileChanged.emit()

    @Slot()
    def reload(self):
        if not self._ruta:
            return
        self._vigila()
        self._firma = self._huella()
        try:
            v = VIRTUALES.get(self._ruta) if sys.platform == "win32" else None
            self._t = v().encode() if v else Path(self._ruta).read_bytes()
        except OSError as e:
            self._ok = False
            if self._avisa_err:
                print(f"FileView: no se pudo leer {self._ruta}: {e.strerror}", file=sys.stderr)
            self.textChanged.emit()
            err = (FileViewError.E.FileNotFound if isinstance(e, FileNotFoundError) else
                   FileViewError.E.NotAFile if os.path.isdir(self._ruta) else FileViewError.E.PermissionDenied)
            self._engancha()
            self.loadFailed.emit(int(err))
            return
        self._ok = True
        if self._ad is not None:
            self._engancha()
            self._a_adaptador()
        self.textChanged.emit()
        self.loadedChanged.emit()
        self.loaded.emit()

    def _a_adaptador(self):
        try:
            d = json.loads(self._t or b"{}")
        except ValueError as e:
            print(f"FileView: JSON inválido en {self._ruta}: {e}", file=sys.stderr)
            return
        m = FileView.MOTOR
        lee, pon = _js(m, "lee"), _js(m, "pon")

        def baja(o, datos):
            o._mudo = True
            try:
                for n, hijo in o.nombres():
                    if n not in datos:
                        continue
                    if hijo is not None:
                        if isinstance(datos[n], dict):
                            baja(hijo, datos[n])
                    else:
                        js = m.toScriptValue(o)
                        if json.loads(lee.call([js, n]).toString()) != datos[n]:
                            pon.call([js, n, json.dumps(datos[n])])
            finally:
                o._mudo = False
        if isinstance(d, dict):
            baja(self._ad, d)

    def _de_adaptador(self):
        m = FileView.MOTOR
        lee = _js(m, "lee")

        def sube(o):
            js = m.toScriptValue(o)
            return {n: sube(h) if h is not None else json.loads(lee.call([js, n]).toString()) for n, h in o.nombres()}
        return sube(self._ad)

    @Slot()
    def writeAdapter(self):
        if self._ad is not None:
            self._engancha()
            self._escribe(json.dumps(self._de_adaptador(), ensure_ascii=False, indent=4).encode())

    @Slot(result=str)
    def text(self):
        if not self._nacido and self._ruta and not self._ok:
            self._nacido = True
            self.reload()
        return self._t.decode("utf-8", "replace") if self._ok else ""

    @Slot(result="QByteArray")
    def data(self):
        return QByteArray(self._t)

    @Slot(result=bool)
    def waitForJob(self):
        return True

    @Slot(str)
    def setText(self, t):
        self._escribe(t.encode())

    @Slot("QByteArray")
    def setData(self, b):
        self._escribe(bytes(b))

    def _escribe(self, b):
        try:
            p = Path(self._ruta)
            p.parent.mkdir(parents=True, exist_ok=True)
            t = p.with_name(p.name + ".tmp-lalo")
            t.write_bytes(b)
            for i in range(5):                       # en Windows otro proceso puede tenerlo abierto un instante
                try:
                    os.replace(t, p)
                    break
                except PermissionError:
                    if i == 4:
                        raise
                    time.sleep(0.03)
        except OSError as e:
            print(f"FileView: no se pudo escribir {self._ruta}: {e}", file=sys.stderr)
            self.saveFailed.emit(int(FileViewError.E.PermissionDenied))
            return
        self._t, self._ok = b, True
        self._firma = self._huella()
        self._vigila()
        self.textChanged.emit()
        self.saved.emit()


# ---------- colores de una imagen ----------
class ColorQuantizer(QObject):
    colorsChanged = Signal()
    cambio = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._f, self._d, self._r, self._c = "", 1, 64, []

    def _pon(nombre):          # noqa: N805
        def f(s, v):
            setattr(s, nombre, v.toString() if isinstance(v, QUrl) else v)
            s.cambio.emit()
            QTimer.singleShot(0, s._calcula)
        return f
    source = Property(QUrl, lambda s: QUrl(s._f), _pon("_f"), notify=cambio)
    depth = Property(float, lambda s: s._d, _pon("_d"), notify=cambio)
    rescaleSize = Property(float, lambda s: s._r, _pon("_r"), notify=cambio)
    colors = Property("QVariantList", lambda s: s._c, notify=colorsChanged)

    def _calcula(self):
        r = QImageReader(local(self._f))
        img = r.read() if self._f else QImage()
        if img.isNull():
            return
        n = int(self._r) or 64
        img = img.scaled(n, n, Qt.AspectRatioMode.KeepAspectRatio).convertToFormat(QImage.Format.Format_RGB888)
        px = [tuple(img.pixelColor(x, y).getRgb()[:3]) for y in range(img.height()) for x in range(img.width())]

        def parte(ps, d):                              # corte por la mediana
            if d <= 0 or len(ps) < 2:
                k = max(1, len(ps))
                return [QColor(*(sum(p[i] for p in ps) // k for i in range(3)))]
            c = max(range(3), key=lambda i: max(p[i] for p in ps) - min(p[i] for p in ps))
            ps = sorted(ps, key=lambda p: p[c])
            return parte(ps[:len(ps) // 2], d - 1) + parte(ps[len(ps) // 2:], d - 1)
        self._c = parte(px, int(self._d))
        self.colorsChanged.emit()


# ---------- IPC y atajos ----------
class IpcHandler(QObject):
    cambio = Signal()
    TODOS = []

    def __init__(self, parent=None):
        super().__init__(parent)
        self._o, self._e = "", True
        IpcHandler.TODOS.append(self)
        self.destroyed.connect(lambda *_, yo=self: yo in IpcHandler.TODOS and IpcHandler.TODOS.remove(yo))
    target = Property(str, lambda s: s._o, lambda s, v: (setattr(s, "_o", v), s.cambio.emit())[0], notify=cambio)
    enabled = Property(bool, lambda s: s._e, lambda s, v: (setattr(s, "_e", v), s.cambio.emit())[0], notify=cambio)

    @staticmethod
    def llamar(motor, objetivo, funcion, args):
        """Llama la función QML del destino; los argumentos llegan como texto y JS los convierte."""
        for h in reversed(IpcHandler.TODOS):
            if h._o == objetivo and h._e:
                m = h.metaObject()
                for i in range(QObject.staticMetaObject.methodCount(), m.methodCount()):
                    f = m.method(i)
                    if bytes(f.name()).decode() == funcion and f.parameterCount() == len(args):
                        tipos = [bytes(t).decode() for t in f.parameterTypes()]
                        js = motor.evaluate("(function(o,f,a,t){a=a.map((x,i)=>t[i]==='bool'?x==='true':/int|double|float|real/.test(t[i])?Number(x):x);return o[f](...a)})")
                        r = js.call([motor.toScriptValue(h), funcion, motor.toScriptValue(list(args)), motor.toScriptValue(tipos)])
                        return "" if r.isUndefined() else r.toString()
        return None


class GlobalShortcut(QObject):
    pressed = Signal()
    released = Signal()
    cambio = Signal()
    TODOS = {}

    def __init__(self, parent=None):
        super().__init__(parent)
        self._n = self._d = self._t = ""
        self._a = "quickshell"
        self.destroyed.connect(lambda *_, yo=self: GlobalShortcut.TODOS.get(yo._n) is yo and GlobalShortcut.TODOS.pop(yo._n))

    def _pon(self, v):
        self._n = v
        GlobalShortcut.TODOS[v] = self
        self.cambio.emit()
    name = Property(str, lambda s: s._n, _pon, notify=cambio)
    appid = Property(str, lambda s: s._a, lambda s, v: setattr(s, "_a", v), notify=cambio)
    description = Property(str, lambda s: s._d, lambda s, v: setattr(s, "_d", v), notify=cambio)
    triggerDescription = Property(str, lambda s: s._t, lambda s, v: setattr(s, "_t", v), notify=cambio)


# ---------- adjuntos ----------
class CapaAdjunta(QObject):
    cambio = Signal()
    DE = {}

    def __init__(self, dueño=None):
        super().__init__(dueño)
        self._ns, self._capa, self._tecla = "quickshell", int(WlrLayer.E.Top), 0
        k = puntero(dueño)
        CapaAdjunta.DE[k] = self
        self.destroyed.connect(lambda *_: CapaAdjunta.DE.pop(k, None))
    namespace = Property(str, lambda s: s._ns, lambda s, v: (setattr(s, "_ns", v), s.cambio.emit())[0], notify=cambio)
    layer = Property(int, lambda s: s._capa, lambda s, v: (setattr(s, "_capa", v), s.cambio.emit())[0], notify=cambio)
    keyboardFocus = Property(int, lambda s: s._tecla, lambda s, v: (setattr(s, "_tecla", v), s.cambio.emit())[0], notify=cambio)


@QmlAttached(CapaAdjunta)
class WlrLayershell(QObject):
    @staticmethod
    def qmlAttachedProperties(_, o):
        return CapaAdjunta(o)


class VentanaAdjunta(QObject):
    """QsWindow.window de cualquier Item."""
    windowChanged = Signal()

    def __init__(self, dueño=None):
        super().__init__(dueño)
        self._i = dueño
        if hasattr(dueño, "windowChanged"):
            dueño.windowChanged.connect(lambda *_: self.windowChanged.emit())

    def _v(self):
        i = self._i
        return i.window() if hasattr(i, "windowChanged") else (i if i.inherits("QQuickWindow") else None)
    window = Property(QObject, _v, notify=windowChanged)
    contentItem = Property(QObject, lambda s: s._v().contentItem() if s._v() else None, notify=windowChanged)

    @Slot("QVariant", float, float, result="QVariant")
    def mapFromItem(self, item, x, y):
        from PySide6.QtCore import QPointF
        return item.mapToScene(QPointF(x, y)) if item is not None else QPointF()

    @Slot("QVariant", result="QVariant")
    def itemRect(self, item):
        from PySide6.QtCore import QRectF
        return item.mapRectToScene(QRectF(0, 0, item.width(), item.height()))


@QmlAttached(VentanaAdjunta)
class QsWindow(QObject):
    @staticmethod
    def qmlAttachedProperties(_, o):
        return VentanaAdjunta(o)
