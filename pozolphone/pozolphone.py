#!/usr/bin/env python3
"""PozolPhone: el celular (Honor 400) en la laptop, sobre KDE Connect.

Servicio de usuario (lalo-pozolphone.service). Habla con kdeconnectd por D-Bus usando `busctl` (sin dependencias de
Python extra) y ofrece:
- Socket Unix $XDG_RUNTIME_DIR/pozolphone.sock, JSON por línea, para la barra, la app y Luna.
- Historial del portapapeles propio (laptop y celular) en ~/.local/share/lalo-widgets/pozolphone/.
- Página «Panel» para el celular (monitor táctil y portapapeles), solo en la red local y con código QR.
- Pantalla del celular (scrcpy) y segunda pantalla de Hyprland (salida virtual + wayvnc).

Uso: pozolphone.py servicio | pozolphone.py enviar '{"t": "sonar"}' | pozolphone.py consulta '{"t": "luna_estado"}'
"""
import hashlib
import hmac
import http.server
import ipaddress
import json
import os
import re
import secrets
import shutil
import signal
import socket
import socketserver
import subprocess
import sys
import threading
import time
import urllib.parse
from pathlib import Path

AQUI = Path(__file__).resolve().parent
for p in (AQUI.parent, AQUI.parent / "sistema"):       # instalado: ~/.config/lalo-widgets/sistema.py; repo: ../sistema/
    if (p / "sistema.py").exists():
        sys.path.insert(0, str(p))
        break
try:
    import sistema as _sis
except ImportError:                 # sin el módulo «sistema», el monitor del Panel queda sin datos
    _sis = None

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lalo-widgets"
DATOS = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "lalo-widgets/pozolphone"
# Caché de imágenes (miniaturas y fotos para el visor): se borra sola, ver limpiar_cache()
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lalo-widgets/pozolphone"
LIMITES_CACHE = {"miniaturas": (14, 150), "vistas": (2, 300)}    # carpeta: (días sin usar, MB máximos)
IMAGENES = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif", ".gif", ".bmp")
SOCKET = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "pozolphone.sock"
LUNA_SOCKET = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "lalo-luna.sock"
AJUSTES = CONFIG / "pozolphone.json"
_MODO = CONFIG / "modo"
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

SERVICIO = "org.kde.kdeconnect"
RAIZ = "/modules/kdeconnect"
IF = "org.kde.kdeconnect.device"

DEFECTO = {
    "dispositivo": "",          # id de KDE Connect; vacío = el primero emparejado
    "clip_max": 200,            # elementos del historial (los fijados no cuentan)
    "clip_dias": 30,            # caducidad; 0 = nunca
    "clip_imagenes": True,
    "panel": True,              # página para el celular en la red local
    "puerto": 8766,
    "pausar_en_llamada": True,  # pausa la música de la laptop al sonar el celular
    "luna_llamadas": True,      # Luna dice quién llama
    "audio_pantalla": False,    # scrcpy con el audio del celular
    "fotos_ocultas": [],        # carpetas de fotos que no se muestran (ruta relativa al celular)
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


_ultima_limpieza = 0.0


def limpiar_cache(forzar=False):
    """Borra lo que lleva días sin usarse y, si una carpeta pasa de su límite, lo más viejo. Máximo una vez por hora.
    También vacía la carpeta de miniaturas de versiones anteriores (en ~/.local/share)."""
    global _ultima_limpieza
    if not forzar and time.time() - _ultima_limpieza < 3600:
        return
    _ultima_limpieza = time.time()
    carpetas = [(CACHE / n, d, mb) for n, (d, mb) in LIMITES_CACHE.items()] + [(DATOS / "miniaturas", 0, 0)]
    for carpeta, dias, mb in carpetas:
        try:
            archivos = sorted(((f.stat().st_mtime, f.stat().st_size, f) for f in carpeta.iterdir() if f.is_file()),
                              reverse=True)
        except OSError:
            continue
        total, limite = 0, mb * 1024 * 1024
        for mtime, tam, f in archivos:
            total += tam
            if time.time() - mtime > dias * 86400 or total > limite:
                try:
                    f.unlink()
                except OSError:
                    pass


def ajustes():
    a = dict(DEFECTO)
    try:
        a.update(json.loads(AJUSTES.read_text()))
    except (OSError, ValueError):
        pass
    return a


def correr(*cmd, timeout=10, entrada=None, binario=False):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, input=entrada, text=not binario,
                           **({} if binario else {"errors": "replace"}))
        return r.returncode, r.stdout, r.stderr if binario else r.stderr.strip()
    except FileNotFoundError:
        return 127, b"" if binario else "", f"Falta {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, b"" if binario else "", "Tardó demasiado"


def lanzar(*cmd):
    """Programa aparte que sigue aunque el servicio se reinicie."""
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return True
    except FileNotFoundError:
        return False


def ip_local(destino="198.51.100.1"):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((destino, 9))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


# ---------------------------------------------------------------- D-Bus (busctl)

def _valor(d):
    """busctl --json=short envuelve las variantes en {"type", "data"}: se quitan."""
    if isinstance(d, dict) and set(d) == {"type", "data"}:
        return _valor(d["data"])
    if isinstance(d, list):
        return [_valor(x) for x in d]
    return d


def llamar(ruta, interfaz, metodo, firma="", *args, timeout=10):
    cmd = ["busctl", "--user", "--json=short", "--timeout", str(timeout), "call", SERVICIO, ruta, interfaz, metodo]
    if firma:
        cmd += [firma, *[str(a) for a in args]]
    codigo, salida, error = correr(*cmd, timeout=timeout + 2)
    if codigo != 0:
        raise RuntimeError(error or f"busctl {metodo}: {codigo}")
    salida = salida.strip()
    if not salida:
        return None
    datos = _valor(json.loads(salida)["data"])       # lista de valores de salida
    return datos[0] if len(datos) == 1 else datos


def propiedades(ruta, interfaz, *nombres):
    codigo, salida, _ = correr("busctl", "--user", "--json=short", "get-property", SERVICIO, ruta, interfaz, *nombres)
    if codigo != 0:
        return {}
    valores = [_valor(json.loads(l)) for l in salida.splitlines() if l.strip()]
    return dict(zip(nombres, valores)) if len(valores) == len(nombres) else {}


def poner_propiedad(ruta, interfaz, nombre, firma, valor):
    return correr("busctl", "--user", "set-property", SERVICIO, ruta, interfaz, nombre, firma, str(valor))[0] == 0


def sms_desde(d):
    """Estructura (isa(s)xiixixa(xsss)) de KDE Connect → dict."""
    evento, cuerpo, direcciones, fecha, tipo, leido, hilo, uid, sub, adjuntos = (d + [None] * 10)[:10]
    return {"hilo": hilo, "uid": uid, "texto": cuerpo or "", "numeros": [a[0] if isinstance(a, list) else a
                                                                        for a in (direcciones or [])],
            "fecha": fecha or 0, "enviado": tipo == 2, "leido": bool(leido),
            "adjuntos": [{"parte": a[0], "tipo": a[1], "nombre": a[3]} for a in (adjuntos or []) if len(a) >= 4]}


def numero_clave(n):
    digitos = re.sub(r"\D", "", n or "")
    return digitos[-10:]


# ---------------------------------------------------------------- portapapeles

class Portapapeles:
    """Historial propio, con origen. Lo copiado en la laptop lo manda KDE Connect solo al celular; lo que llega del
    celular lo pone kdeconnectd en el portapapeles y aquí se reconoce por sus tipos (solo text/plain) y por la actividad
    de red de kdeconnectd en ese momento."""

    TIPOS_KDE = {"text/plain", "text/plain;charset=utf-8"}

    def __init__(self, servicio):
        self.srv = servicio
        self.dir = DATOS / "portapapeles"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.archivo = DATOS / "portapapeles.json"
        self.candado = threading.Lock()
        try:
            self.items = json.loads(self.archivo.read_text())
        except (OSError, ValueError):
            self.items = []
        self.propio = None              # lo último que copiamos nosotros (no se duplica al volver por --watch)
        self.io = []                    # (hora, bytes leídos por kdeconnectd)
        self.podar()

    # -- lectura del portapapeles de Wayland
    def vigilar(self):
        threading.Thread(target=self._muestrear_io, daemon=True).start()
        while True:
            try:
                p = subprocess.Popen(["wl-paste", "--watch", "echo", "x"], stdout=subprocess.PIPE, text=True,
                                     stderr=subprocess.DEVNULL)
            except FileNotFoundError:
                log("falta wl-clipboard: sin historial del portapapeles")
                return
            primero = True
            for _ in p.stdout:
                if primero:              # --watch avisa una vez al arrancar con lo que ya había
                    primero = False
                    continue
                try:
                    self._nuevo()
                except Exception as e:          # noqa: BLE001 (un elemento raro no debe tumbar el servicio)
                    log("portapapeles:", e)
            p.wait()
            time.sleep(3)                # Wayland se reinició o el compositor aún no existe

    def _kdeconnectd_io(self):
        for d in Path("/proc").iterdir():
            if d.name.isdigit():
                try:
                    if (d / "comm").read_text().strip() == "kdeconnectd":
                        for l in (d / "io").read_text().splitlines():
                            if l.startswith("rchar:"):
                                return int(l.split()[1])
                except OSError:
                    continue
        return None

    def _muestrear_io(self):
        while True:
            v = self._kdeconnectd_io()
            if v is not None:
                self.io = (self.io + [(time.time(), v)])[-8:]
            time.sleep(0.5)

    def _del_celular(self, tipos):
        if set(tipos) != self.TIPOS_KDE:
            return False
        ahora, actual = time.time(), self._kdeconnectd_io()
        antes = [v for t, v in self.io if ahora - t <= 3]
        return actual is None or not antes or actual > min(antes)

    def _nuevo(self):
        codigo, salida, _ = correr("wl-paste", "--list-types", timeout=3)
        tipos = [t.strip() for t in salida.splitlines() if t.strip()]
        if codigo != 0 or not tipos:
            return
        if any("passwordManagerHint" in t or t == "x-kde-passwordManagerHint" for t in tipos):
            return                       # gestores de contraseñas (KeePassXC, Bitwarden): nunca se guarda
        origen = "celular" if self._del_celular(tipos) else "laptop"
        imagen = next((t for t in ("image/png", "image/jpeg", "image/webp") if t in tipos), None)
        if imagen and not any(t.startswith("text/") for t in tipos):
            if not ajustes()["clip_imagenes"]:
                return
            codigo, datos, _ = correr("wl-paste", "-t", imagen, timeout=5, binario=True)
            if codigo == 0 and datos and len(datos) < 25_000_000:
                self.agregar_imagen(datos, imagen.split("/")[1], origen)
            return
        texto_t = "text/plain;charset=utf-8" if "text/plain;charset=utf-8" in tipos else \
            "text/plain" if "text/plain" in tipos else "UTF8_STRING" if "UTF8_STRING" in tipos else None
        if not texto_t:
            return
        codigo, texto, _ = correr("wl-paste", "-n", "-t", texto_t, timeout=3)
        if codigo == 0 and texto.strip():
            self.agregar_texto(texto[:100_000], origen)

    # -- historial
    def _guardar(self):
        tmp = self.archivo.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.items, ensure_ascii=False))
        tmp.replace(self.archivo)

    def _arriba(self, item):
        self.items = [item] + [i for i in self.items if i["id"] != item["id"]]

    def agregar_texto(self, texto, origen):
        with self.candado:
            if self.propio and texto == self.propio:
                self.propio = None
                return
            igual = next((i for i in self.items if i["tipo"] == "texto" and i["texto"] == texto), None)
            item = igual or {"id": secrets.token_hex(6), "tipo": "texto", "texto": texto, "fijo": False}
            item.update(origen=origen, fecha=int(time.time()))
            self._arriba(item)
            self.podar(bloqueado=True)
            self._guardar()
        self.srv.emitir_portapapeles()
        if origen == "celular":
            self.srv.emitir({"t": "aviso", "texto": "Copiado desde el celular", "simbolo": "smartphone"})

    def agregar_imagen(self, datos, ext, origen):
        suma = hashlib.sha1(datos).hexdigest()[:16]
        with self.candado:
            igual = next((i for i in self.items if i.get("suma") == suma), None)
            if igual is None:
                ruta = self.dir / f"{suma}.{ext}"
                ruta.write_bytes(datos)
                igual = {"id": secrets.token_hex(6), "tipo": "imagen", "ruta": str(ruta), "suma": suma,
                         "texto": "", "fijo": False}
            igual.update(origen=origen, fecha=int(time.time()))
            self._arriba(igual)
            self.podar(bloqueado=True)
            self._guardar()
        self.srv.emitir_portapapeles()

    def podar(self, bloqueado=False):
        a = ajustes()
        limite = time.time() - a["clip_dias"] * 86400 if a["clip_dias"] else 0
        quedan, sueltos = [], 0
        for i in self.items:
            if i["fijo"] or (i["fecha"] >= limite and sueltos < a["clip_max"]):
                quedan.append(i)
                sueltos += not i["fijo"]
        usados = {i.get("ruta") for i in quedan}
        for f in self.dir.glob("*"):
            if str(f) not in usados:
                f.unlink(missing_ok=True)
        self.items = quedan

    def buscar(self, ident):
        return next((i for i in self.items if i["id"] == ident), None)

    def copiar(self, ident, al_celular=False):
        """Lo pone en el portapapeles de la laptop (KDE Connect lo pasa solo al celular si el envío automático está
        activo; con al_celular se manda además a mano)."""
        item = self.buscar(ident)
        if not item:
            return False
        if item["tipo"] == "texto":
            self.propio = item["texto"]
            ok = correr("wl-copy", "--", item["texto"], timeout=3)[0] == 0
        else:
            self.propio = None
            with open(item["ruta"], "rb") as f:
                ok = correr("wl-copy", "-t", "image/" + item["ruta"].rsplit(".", 1)[1], timeout=3,
                            entrada=f.read(), binario=True)[0] == 0
        with self.candado:
            item["fecha"] = int(time.time())
            self._arriba(item)
            self._guardar()
        self.srv.emitir_portapapeles()
        if ok and al_celular and item["tipo"] == "texto":
            time.sleep(0.3)
            self.srv.dispositivo_llamar("/clipboard", ".clipboard", "sendClipboard")
        return ok

    def fijar(self, ident, valor):
        with self.candado:
            item = self.buscar(ident)
            if item:
                item["fijo"] = bool(valor)
                self._guardar()
        self.srv.emitir_portapapeles()

    def borrar(self, ident):
        with self.candado:
            self.items = [i for i in self.items if i["id"] != ident]
            self.podar(bloqueado=True)
            self._guardar()
        self.srv.emitir_portapapeles()

    def limpiar(self):
        with self.candado:
            self.items = [i for i in self.items if i["fijo"]]
            self.podar(bloqueado=True)
            self._guardar()
        self.srv.emitir_portapapeles()

    def lista(self, limite=None):
        with self.candado:
            items = self.items[:limite] if limite else list(self.items)
        return [dict(i, texto=i["texto"][:2000]) for i in items]


# ---------------------------------------------------------------- monitor de la laptop (página Panel)

class Monitor:
    """Muestras del sistema mientras la página del celular está abierta (si nadie la ve, no mide nada)."""
    LARGO = 120

    def __init__(self):
        self.candado = threading.Lock()
        self.visto = 0
        self.ultima = {}
        self.historia = {"cpu": [], "ram": [], "temp": [], "gpu": [], "rx": [], "tx": []}
        self.cpu = _sis.Cpu() if _sis else None
        self.proc = _sis.Procesos() if _sis else None
        self.info = _sis.cpu_info() if _sis else {}
        self.red_antes = None
        self.gpu_cuando, self.gpu = 0, None
        threading.Thread(target=self._bucle, daemon=True).start()

    def pedir(self):
        self.visto = time.time()
        with self.candado:
            return dict(self.ultima, historia=self.historia, modelo=self.info.get("model", ""))

    @staticmethod
    def _red():
        rx = tx = 0
        try:
            for l in Path("/proc/net/dev").read_text().splitlines()[2:]:
                nombre, _, datos = l.partition(":")
                if nombre.strip() == "lo" or not datos.split():
                    continue
                c = datos.split()
                rx, tx = rx + int(c[0]), tx + int(c[8])
        except OSError:
            pass
        return time.time(), rx, tx

    def _nvidia(self):
        """Uso y temperatura de la Quadro solo si ya está despierta (no la despierta)."""
        for d in Path("/sys/bus/pci/devices").glob("*"):
            try:
                if (d / "vendor").read_text().strip() != "0x10de" or not (d / "class").read_text().startswith("0x03"):
                    continue
                if (d / "power/runtime_status").read_text().strip() == "suspended":
                    return {"estado": "reposo"}
            except OSError:
                continue
            if time.time() - self.gpu_cuando > 4:
                self.gpu_cuando = time.time()
                c, s, _ = correr("nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total,"
                                 "power.draw", "--format=csv,noheader,nounits", timeout=4)
                v = [x.strip() for x in s.split(",")] if c == 0 else []
                num = lambda x: float(x) if re.match(r"^[\d.]+$", x or "") else None  # noqa: E731
                self.gpu = {"estado": "activa", "uso": num(v[0]), "temp": num(v[1]), "vram": num(v[2]),
                            "vram_total": num(v[3]), "watts": num(v[4])} if len(v) >= 5 else None
            return self.gpu
        return None

    @staticmethod
    def _ventiladores():
        r = []
        for h in Path("/sys/class/hwmon").glob("hwmon*"):
            for f in sorted(h.glob("fan*_input")):
                try:
                    rpm = int(f.read_text())
                    etiqueta = (h / f.name.replace("_input", "_label"))
                    r.append({"nombre": etiqueta.read_text().strip() if etiqueta.exists() else f.name.split("_")[0],
                              "rpm": rpm})
                except (OSError, ValueError):
                    pass
        return r

    def _medir(self):
        cpu = self.cpu.usage()
        mem = _sis.memory()
        temps = _sis.temperatures()
        tcpu = max((t["c"] for t in temps if t["group"] == "CPU"), default=None)
        gpu = self._nvidia()
        t, rx, tx = self._red()
        vrx = vtx = 0
        if self.red_antes:
            dt = max(0.1, t - self.red_antes[0])
            vrx, vtx = (rx - self.red_antes[1]) / dt, (tx - self.red_antes[2]) / dt
        self.red_antes = (t, rx, tx)
        bat = (_sis.batteries() or [None])[0]
        procs = self.proc.read(len(cpu["threads"]) or 1)["top"]
        datos = {"cpu": cpu, "ram": mem, "temps": temps, "tcpu": tcpu, "gpu": gpu, "red": {"rx": vrx, "tx": vtx},
                 "bateria": bat, "ventiladores": self._ventiladores(), "procesos": procs, "carga": _sis.load(),
                 "hora": time.strftime("%H:%M")}
        with self.candado:
            self.ultima = datos
            h = self.historia
            for k, v in (("cpu", cpu["total"]), ("ram", round(100 * mem["used"] / mem["total"], 1) if mem["total"] else 0),
                         ("temp", tcpu), ("gpu", (gpu or {}).get("uso")), ("rx", vrx), ("tx", vtx)):
                h[k] = (h[k] + [v])[-self.LARGO:]

    def _bucle(self):
        while True:
            if _sis and time.time() - self.visto < 15:
                try:
                    self._medir()
                except Exception as e:        # noqa: BLE001
                    log("monitor:", e)
                time.sleep(3 if optimizado() else 1.5)
            else:
                time.sleep(1)


# Botones del Panel: solo estas acciones, sin shell
def _acciones():
    lw = str(CONFIG)
    return {
        "musica_pp": ["playerctl", "--ignore-player=kdeconnect", "play-pause"],
        "musica_sig": ["playerctl", "--ignore-player=kdeconnect", "next"],
        "musica_ant": ["playerctl", "--ignore-player=kdeconnect", "previous"],
        "vol_mas": ["wpctl", "set-volume", "-l", "1", "@DEFAULT_AUDIO_SINK@", "5%+"],
        "vol_menos": ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "5%-"],
        "silencio": ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"],
        "brillo_mas": ["brightnessctl", "set", "10%+"], "brillo_menos": ["brightnessctl", "set", "10%-"],
        "bloquear": ["loginctl", "lock-session"],
        "ventanas": ["sh", lw + "/ventanas.sh", "alternar"],
        "luna_apagar": ["sh", lw + "/asistente/energia.sh", "apagar"],
        "luna_encender": ["sh", lw + "/asistente/energia.sh", "encender"],
        "fondos": ["sh", str(Path.home() / ".config/quickshell/lalo-fondos/abrir.sh")],
    }


# ---------------------------------------------------------------- página «Panel» (HTTP en la red local)

class Panel(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class PanelManejador(http.server.BaseHTTPRequestHandler):
    server_version = "PozolPhone"

    def log_message(self, *a):
        pass

    @property
    def srv(self):
        return self.server.pozol

    def _permitido(self):
        try:
            ip = ipaddress.ip_address(self.client_address[0])
        except ValueError:
            return False
        return ip.is_private or ip.is_loopback or ip.is_link_local

    def _con_token(self):
        galleta = self.headers.get("Cookie", "")
        m = re.search(r"(?:^|;\s*)pozol=([\w-]+)", galleta)
        return bool(m) and hmac.compare_digest(m.group(1), self.srv.token)

    def _responder(self, codigo, cuerpo=b"", tipo="application/json", extra=None):
        if isinstance(cuerpo, (dict, list)):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode()
        elif isinstance(cuerpo, str):
            cuerpo = cuerpo.encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if not self._permitido():
            return self._responder(403, {"error": "solo red local"})
        url = urllib.parse.urlsplit(self.path)
        q = urllib.parse.parse_qs(url.query)
        if url.path == "/" and "k" in q:            # el QR trae el código: se guarda en una cookie y se quita de la URL
            if hmac.compare_digest(q["k"][0], self.srv.token):
                return self._responder(303, b"", "text/plain", {
                    "Location": "/", "Set-Cookie": f"pozol={self.srv.token}; Max-Age=31536000; Path=/; HttpOnly; "
                                                   "SameSite=Strict"})
            return self._responder(403, "Código incorrecto: escanea el QR de nuevo.", "text/plain; charset=utf-8")
        if url.path in ("/manifest.json", "/icono.svg"):
            archivo = AQUI / ("panel-manifest.json" if url.path == "/manifest.json" else "panel-icono.svg")
            return self._responder(200, archivo.read_bytes(),
                                   "application/manifest+json" if archivo.suffix == ".json" else "image/svg+xml")
        if not self._con_token():
            return self._responder(403, "Escanea el código QR de PozolPhone en la laptop.", "text/plain; charset=utf-8")
        if url.path == "/":
            return self._responder(200, (AQUI / "panel.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/api/estado":
            return self._responder(200, dict(self.srv.monitor.pedir(), colores=colores_tema()))
        if url.path == "/api/portapapeles":
            return self._responder(200, {"items": [i for i in self.srv.clip.lista(80)]})
        m = re.fullmatch(r"/api/imagen/([0-9a-f]{12})", url.path)
        if m:
            item = self.srv.clip.buscar(m.group(1))
            if item and item["tipo"] == "imagen":
                return self._responder(200, Path(item["ruta"]).read_bytes(), "image/" + item["ruta"].rsplit(".", 1)[1])
        return self._responder(404, {"error": "no existe"})

    def do_POST(self):
        if not self._permitido() or not self._con_token():
            return self._responder(403, {"error": "sin permiso"})
        # Solo peticiones de la propia página (evita que otra pestaña del celular mande acciones)
        origen = self.headers.get("Origin")
        if origen and urllib.parse.urlsplit(origen).netloc != self.headers.get("Host"):
            return self._responder(403, {"error": "origen"})
        largo = int(self.headers.get("Content-Length") or 0)
        if largo > 200_000:
            return self._responder(413, {"error": "muy grande"})
        try:
            datos = json.loads(self.rfile.read(largo) or b"{}")
        except ValueError:
            return self._responder(400, {"error": "json"})
        ruta = urllib.parse.urlsplit(self.path).path
        if ruta == "/api/accion":
            cmd = _acciones().get(datos.get("a"))
            if not cmd:
                return self._responder(400, {"error": "acción desconocida"})
            codigo, salida, error = correr(*cmd, timeout=8)
            return self._responder(200, {"ok": codigo == 0, "error": error[-200:] if codigo else ""})
        if ruta == "/api/portapapeles":
            texto = str(datos.get("texto", ""))[:100_000]
            if texto.strip():
                self.srv.clip.agregar_texto(texto, "celular")
                self.srv.clip.copiar(self.srv.clip.items[0]["id"])
            return self._responder(200, {"ok": True})
        if ruta == "/api/copiar":                        # el celular copió un elemento: también queda arriba en la laptop
            ok = self.srv.clip.copiar(str(datos.get("id", "")))
            return self._responder(200, {"ok": ok})
        return self._responder(404, {"error": "no existe"})


# ---------------------------------------------------------------- servicio

class Pozol:
    def __init__(self):
        DATOS.mkdir(parents=True, exist_ok=True)
        self.clientes = set()
        self.candado = threading.Lock()
        self.id = None
        self.estado = {"kdeconnect": False}
        self.contactos = {}              # últimos 10 dígitos → nombre
        self.hilos = []
        self.hilo_abierto = None
        self.mensajes = {}               # hilo → {uid: sms}
        self.fotos_cache = []
        self.llamada = None
        self.pendiente = threading.Event()
        self.pendiente_sms = threading.Event()
        token = DATOS / "token"
        if not token.exists():
            token.write_text(secrets.token_urlsafe(24))
            token.chmod(0o600)
        self.token = token.read_text().strip()
        self.clip = Portapapeles(self)
        self.monitor = Monitor()
        self.panel = None
        self.panel_url = ""
        self.scrcpy = None
        self.segunda = None              # {"salida", "proceso", "puerto", "usuario", "clave"}

    # -- clientes del socket
    def emitir(self, m, solo=None):
        linea = (json.dumps(m, ensure_ascii=False) + "\n").encode()
        with self.candado:
            destinos = [solo] if solo else list(self.clientes)
        for c in destinos:
            try:
                c.sendall(linea)
            except OSError:
                with self.candado:
                    self.clientes.discard(c)

    def emitir_portapapeles(self, solo=None):
        self.emitir({"t": "portapapeles", "items": self.clip.lista()}, solo)

    def saludo(self, conexion):
        self.emitir(dict(self.estado, t="estado"), conexion)
        self.emitir_portapapeles(conexion)
        self.emitir({"t": "sms_hilos", "hilos": self.hilos}, conexion)

    # -- KDE Connect
    @property
    def ruta(self):
        return f"{RAIZ}/devices/{self.id}"

    def dispositivo_llamar(self, sub, interfaz, metodo, firma="", *args, timeout=10):
        if not self.id:
            raise RuntimeError("No hay celular emparejado")
        return llamar(self.ruta + sub, IF + interfaz, metodo, firma, *args, timeout=timeout)

    def _elegir(self):
        try:
            ids = llamar(RAIZ, "org.kde.kdeconnect.daemon", "devices", "bb", "false", "true")
        except (RuntimeError, ValueError):
            return None, False
        preferido = ajustes()["dispositivo"]
        if preferido and preferido in ids:
            return preferido, True
        return (ids[0] if ids else None), True

    def actualizar(self):
        nuevo, vivo = self._elegir()
        e = {"kdeconnect": vivo, "panel": {"activo": bool(self.panel), "url": self.panel_url,
                                           "qr": str(DATOS / "panel-qr.png") if self.panel else ""},
             "pantalla": {"corriendo": bool(self.scrcpy and self.scrcpy.poll() is None)},
             "segunda": self._segunda_estado(), "llamada": self.llamada}
        if nuevo != self.id:
            self.id = nuevo
            self.mensajes, self.hilos = {}, []
            if nuevo:
                threading.Thread(target=self._al_conectar, daemon=True).start()
        if not self.id:
            self.estado = dict(e, dispositivo=None)
            return self.emitir(dict(self.estado, t="estado"))
        d = propiedades(self.ruta, IF, "name", "isReachable", "isPaired", "reachableAddresses", "type")
        e["dispositivo"] = {"id": self.id, "nombre": d.get("name", "Celular"), "conectado": bool(d.get("isReachable")),
                            "emparejado": bool(d.get("isPaired")), "ip": (d.get("reachableAddresses") or [""])[0]}
        b = propiedades(self.ruta + "/battery", IF + ".battery", "charge", "isCharging")
        e["bateria"] = {"carga": b.get("charge", -1), "cargando": bool(b.get("isCharging"))} if b else None
        c = propiedades(self.ruta + "/connectivity_report", IF + ".connectivity_report", "cellularNetworkType",
                        "cellularNetworkStrength")
        e["senal"] = {"tipo": c.get("cellularNetworkType", ""), "fuerza": c.get("cellularNetworkStrength", -1)} if c else None
        m = propiedades(self.ruta + "/mprisremote", IF + ".mprisremote", "title", "artist", "isPlaying", "player",
                        "playerList", "length", "position", "localAlbumArtUrl")
        e["musica"] = {"titulo": m.get("title", ""), "artista": m.get("artist", ""), "sonando": bool(m.get("isPlaying")),
                       "reproductor": m.get("player", ""), "reproductores": m.get("playerList", []),
                       "duracion": m.get("length", 0), "posicion": m.get("position", 0),
                       "portada": m.get("localAlbumArtUrl", "")} if m else None
        e["notificaciones"] = self._notificaciones()
        self.estado = e
        self.emitir(dict(e, t="estado"))

    def _notificaciones(self):
        try:
            ids = self.dispositivo_llamar("/notifications", ".notifications", "activeNotifications")
        except (RuntimeError, ValueError):
            return []
        r = []
        for n in ids[-20:]:
            p = propiedades(f"{self.ruta}/notifications/{n}", IF + ".notifications.notification", "appName", "title",
                            "text", "replyId", "dismissable", "iconPath", "silent")
            if p:
                r.append({"id": n, "app": p["appName"], "titulo": p["title"], "texto": p["text"],
                          "responder": bool(p["replyId"]), "descartable": bool(p["dismissable"]),
                          "icono": p["iconPath"] if p["iconPath"] and os.path.exists(p["iconPath"]) else ""})
        return list(reversed(r))

    def _al_conectar(self):
        try:
            self.dispositivo_llamar("/contacts", ".contacts", "synchronizeRemoteWithLocal")
        except (RuntimeError, ValueError):
            pass
        time.sleep(1)
        self.cargar_contactos()
        self.pedir_hilos()

    def cargar_contactos(self):
        r = {}
        carpeta = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / f"kpeoplevcard/kdeconnect-{self.id}"
        for f in carpeta.glob("*.vcf"):
            nombre, tels = "", []
            for l in f.read_text(errors="replace").splitlines():
                if l.startswith("FN"):
                    nombre = l.split(":", 1)[1].strip()
                elif l.startswith("TEL"):
                    tels.append(l.split(":", 1)[1].strip())
            for t in tels:
                if nombre and numero_clave(t):
                    r[numero_clave(t)] = nombre
        self.contactos = r

    def nombre_de(self, numero):
        return self.contactos.get(numero_clave(numero), numero)

    # -- SMS
    def pedir_hilos(self):
        try:
            self.dispositivo_llamar("", ".conversations", "requestAllConversationThreads")
        except (RuntimeError, ValueError) as e:
            log("sms:", e)
        self.pendiente_sms.set()
        self.pendiente.set()

    def leer_hilos(self):
        try:
            datos = self.dispositivo_llamar("", ".conversations", "activeConversations")
        except (RuntimeError, ValueError):
            return
        hilos = []
        for d in datos or []:
            s = sms_desde(d)
            hilos.append(dict(s, nombre=", ".join(self.nombre_de(n) for n in s["numeros"]) or "Sin número"))
        hilos.sort(key=lambda h: -h["fecha"])
        self.hilos = hilos
        self.emitir({"t": "sms_hilos", "hilos": hilos})

    def abrir_hilo(self, hilo):
        self.hilo_abierto = int(hilo)
        self.mensajes.setdefault(self.hilo_abierto, {})
        self._emitir_hilo()
        try:
            self.dispositivo_llamar("", ".conversations", "requestConversation", "xii", self.hilo_abierto, 0, 60)
        except (RuntimeError, ValueError) as e:
            log("sms:", e)

    def _emitir_hilo(self):
        if self.hilo_abierto is None:
            return
        ms = sorted(self.mensajes.get(self.hilo_abierto, {}).values(), key=lambda m: m["fecha"])
        self.emitir({"t": "sms_hilo", "hilo": self.hilo_abierto, "mensajes": ms[-200:]})

    def _sms_llego(self, d):
        s = sms_desde(d)
        self.mensajes.setdefault(s["hilo"], {})[s["uid"]] = s
        if s["hilo"] == self.hilo_abierto:
            self._emitir_hilo()
        self.pendiente_sms.set()
        self.pendiente.set()

    def responder_hilo(self, hilo, texto):
        self.dispositivo_llamar("", ".conversations", "replyToConversation", "xsav", int(hilo), texto, 0)

    def sms_nuevo(self, numero, texto):
        numero = re.sub(r"[^\d+]", "", numero)
        if not numero:
            raise RuntimeError("Número vacío")
        self.dispositivo_llamar("", ".conversations", "sendWithoutConversation", "avsav", 1, "(s)", numero, texto, 0)

    # -- señales de KDE Connect
    def escuchar(self):
        while True:
            try:
                p = subprocess.Popen(["busctl", "--user", "monitor", "--json=short", "--match",
                                      f"type=signal,sender={SERVICIO}"], stdout=subprocess.PIPE, text=True,
                                     stderr=subprocess.DEVNULL)
            except FileNotFoundError:
                log("falta busctl (systemd)")
                return
            for linea in p.stdout:
                try:
                    m = json.loads(linea)
                except ValueError:
                    continue
                if m.get("type") == "signal":
                    try:
                        self._senal(m)
                    except Exception as e:     # noqa: BLE001
                        log("señal:", m.get("member"), e)
            p.wait()
            time.sleep(3)

    def _senal(self, m):
        miembro, carga = m.get("member", ""), _valor(m.get("payload", {}))
        if miembro in ("conversationCreated", "conversationUpdated"):
            if carga and isinstance(carga[0], list):
                self._sms_llego(carga[0])
            return
        if miembro == "conversationRemoved":
            self.pendiente_sms.set()
            self.pendiente.set()
            return
        if miembro == "callReceived":
            self._llamada(*(carga + ["", "", ""])[:3])
            return
        if miembro == "shareReceived":
            self.emitir({"t": "aviso", "texto": "Recibido del celular: " + os.path.basename(carga[0] if carga else ""),
                         "simbolo": "download", "ruta": carga[0] if carga else ""})
        if miembro == "localCacheSynchronized":
            self.cargar_contactos()
            self.pendiente_sms.set()
        self.pendiente.set()                         # batería, música, notificaciones, dispositivos…

    def _llamada(self, evento, numero, nombre):
        a = ajustes()
        quien = nombre or self.nombre_de(numero) or "Número oculto"
        # El plugin de KDE Connect traduce «ringing» a «callReceived»; al colgar no avisa: la llamada caduca sola
        evento = {"callReceived": "ringing"}.get(evento, evento)
        if evento in ("ringing", "talking"):
            nueva = self.llamada is None
            self.llamada = {"evento": evento, "quien": quien, "numero": numero, "hora": time.time()}
            threading.Timer(45 if evento == "ringing" else 3600, self._llamada_caduca, args=(self.llamada,)).start()
            if nueva and evento == "ringing":
                if a["pausar_en_llamada"]:
                    correr("playerctl", "-a", "--ignore-player=kdeconnect", "pause", timeout=3)
                if a["luna_llamadas"]:
                    avisar_luna(f"Te está llamando {quien}.")
        else:                                        # missedCall, isCancel
            if evento == "missedCall":
                self.emitir({"t": "aviso", "texto": f"Llamada perdida de {quien}", "simbolo": "phone_missed"})
            self.llamada = None
        self.emitir({"t": "llamada", "llamada": self.llamada})
        self.pendiente.set()

    def _llamada_caduca(self, llamada):
        if self.llamada is llamada:
            self.llamada = None
            self.emitir({"t": "llamada", "llamada": None})
            self.pendiente.set()

    # -- fotos y archivos (SFTP de KDE Connect)
    def montar(self):
        if not shutil.which("sshfs"):
            raise RuntimeError("Falta sshfs en la laptop: sudo pacman -S --needed sshfs")
        try:
            con_plugin = self.dispositivo_llamar("", "", "hasPlugin", "s", "kdeconnect_sftp")
        except RuntimeError:
            con_plugin = True                   # versión de KDE Connect sin hasPlugin: se intenta igual
        if not con_plugin:
            raise RuntimeError("En el celular, abre KDE Connect → tu laptop → ⋮ → Ajustes de plugins y activa "
                               "«Exponer el sistema de archivos» (o «Navegar por archivos»); Android pedirá "
                               "«Acceso a todos los archivos»: permítelo.")
        if not self.dispositivo_llamar("/sftp", ".sftp", "mountAndWait", timeout=30):
            try:
                detalle = self.dispositivo_llamar("/sftp", ".sftp", "getMountError") or ""
            except RuntimeError:
                detalle = ""
            raise RuntimeError("El celular no dejó abrir sus archivos" + (f": {detalle}" if detalle else "") +
                               ". En el celular: KDE Connect → Ajustes de plugins → «Exponer el sistema de archivos» "
                               "activado, y en Android, permiso de «Acceso a todos los archivos» para KDE Connect.")
        return Path(self.dispositivo_llamar("/sftp", ".sftp", "mountPoint"))

    @staticmethod
    def raices(punto):
        """Carpetas del celular que contienen DCIM o Pictures. Según la versión, KDE Connect expone el almacenamiento
        directamente, como subcarpeta («Almacenamiento interno», «Tarjeta SD»…) o desde la raíz de Android
        (/storage/emulated/0). Android no deja listar /storage/emulated, así que esas rutas se prueban directo."""
        vistas, salida = set(), []
        def probar(c):
            try:
                clave = str(c.resolve())
                if clave in vistas or not c.is_dir():
                    return
                vistas.add(clave)
                if (c / "DCIM").is_dir() or (c / "Pictures").is_dir():
                    salida.append(c)
            except OSError:
                pass
        def hijas(c):
            try:
                return sorted(d for d in c.iterdir() if not d.name.startswith(".") and d.is_dir())
            except OSError:
                return []
        for rel in ("", "storage/emulated/0", "sdcard", "storage/self/primary"):
            probar(punto / rel if rel else punto)
        for d in hijas(punto):                       # almacenamientos como subcarpetas
            probar(d)
            probar(d / "emulated" / "0")
            for e in hijas(d)[:12]:                   # /storage/XXXX-XXXX (tarjeta SD)
                probar(e)
        return salida

    @staticmethod
    def carpetas_fotos(punto, raices):
        """DCIM, Pictures y sus subcarpetas (Camera, Screenshots, WhatsApp…): [(clave, nombre, ruta)]."""
        r = []
        for raiz in raices:
            for base in ("DCIM", "Pictures"):
                b = raiz / base
                if not b.is_dir():
                    continue
                try:
                    subs = sorted(d for d in b.iterdir() if not d.name.startswith(".") and d.is_dir())
                except OSError:
                    subs = []
                for c in [b] + subs:
                    clave = str(c.relative_to(punto))
                    nombre = str(c.relative_to(raiz)) if len(raices) == 1 else f"{raiz.name}/{c.relative_to(raiz)}"
                    r.append((clave, nombre, c))
        return r

    def fotos(self, cuantas=48):
        punto = self.montar()
        raices = self.raices(punto)
        if not raices:
            try:
                hay = ", ".join(sorted(d.name for d in punto.iterdir())[:8]) or "nada"
            except OSError as e:
                hay = f"no se pudo leer ({e.strerror})"
            raise RuntimeError(f"Se abrieron los archivos del celular, pero no encontré DCIM ni Pictures (hay: {hay}). "
                               "En KDE Connect del celular, en «Exponer el sistema de archivos», agrega el "
                               "almacenamiento interno.")
        ocultas = set(ajustes().get("fotos_ocultas") or [])
        archivos, carpetas = [], []
        for clave, nombre, c in self.carpetas_fotos(punto, raices):
            n = 0
            try:
                with os.scandir(c) as it:
                    for f in it:
                        if f.name.startswith(".") or os.path.splitext(f.name)[1].lower() not in IMAGENES:
                            continue
                        n += 1
                        if clave not in ocultas:
                            archivos.append((f.stat().st_mtime, Path(f.path),
                                             "captura" if "screenshot" in clave.lower() else "camara", clave))
            except OSError:
                continue
            if n:
                carpetas.append({"clave": clave, "nombre": nombre, "n": n, "visible": clave not in ocultas})
        limpiar_cache()
        vistas = CACHE / "miniaturas"
        vistas.mkdir(parents=True, exist_ok=True)
        archivos.sort(reverse=True)
        if not archivos:
            self.emitir({"t": "aviso", "simbolo": "photo_library", "texto":
                         "Todas las carpetas de fotos están ocultas." if carpetas else
                         "No encontré fotos en DCIM ni en Pictures del celular."})
        r = []
        for mtime, f, tipo, carpeta in archivos[:cuantas]:
            mini = vistas / (hashlib.sha1(f"{f}{mtime}".encode()).hexdigest()[:16] + ".jpg")
            if mini.exists():
                os.utime(mini)                       # en uso: no caduca
            else:
                if correr("magick", str(f) + "[0]", "-auto-orient", "-thumbnail", "320x320^", "-gravity", "center",
                          "-extent", "320x320", "-quality", "80", str(mini), timeout=30)[0] != 0:
                    mini = f
            r.append({"ruta": str(f), "mini": str(mini), "fecha": int(mtime), "tipo": tipo, "nombre": f.name,
                      "carpeta": carpeta})
        nueva = r and self.fotos_cache and r[0]["ruta"] != self.fotos_cache[0]["ruta"] and r[0]["tipo"] == "captura"
        self.fotos_cache = r
        self.emitir({"t": "fotos", "fotos": r, "carpetas": carpetas})
        if nueva:
            self.emitir({"t": "aviso", "texto": "Nueva captura del celular", "simbolo": "screenshot", "ruta": r[0]["ruta"]})

    def archivos(self, ruta=""):
        raiz = self.montar()
        destino = (raiz / ruta).resolve()
        if raiz.resolve() not in (destino, *destino.parents):
            raise RuntimeError("Fuera del celular")
        entradas = []
        for f in destino.iterdir():
            if f.name.startswith("."):
                continue
            try:
                st = f.stat()
                entradas.append({"nombre": f.name, "carpeta": f.is_dir(), "tam": st.st_size, "fecha": int(st.st_mtime),
                                 "ruta": str(f.relative_to(raiz.resolve()) if f.is_absolute() else f)})
            except OSError:
                continue
        entradas.sort(key=lambda x: (not x["carpeta"], x["nombre"].lower()))
        self.emitir({"t": "archivos", "ruta": str(destino.relative_to(raiz.resolve())) if destino != raiz.resolve() else "",
                     "raiz": str(raiz), "entradas": entradas})

    def ver(self, ruta):
        """Prepara una foto del celular para el visor de la app: copia ajustada a 2560 px en la caché (rápida de
        abrir, con la orientación corregida y también para HEIC). Se reutiliza mientras la foto no cambie."""
        limpiar_cache()
        raiz = self.montar().resolve()
        origen = (raiz / ruta).resolve() if not ruta.startswith("/") else Path(ruta).resolve()
        if raiz not in origen.parents:
            raise RuntimeError("Fuera del celular")
        carpeta = CACHE / "vistas"
        carpeta.mkdir(parents=True, exist_ok=True)
        st = origen.stat()
        destino = carpeta / (hashlib.sha1(f"{origen}{st.st_mtime}{st.st_size}".encode()).hexdigest()[:16] + ".jpg")
        if destino.exists():
            os.utime(destino)                        # usada: no caduca todavía
        elif correr("magick", str(origen) + "[0]", "-auto-orient", "-resize", "2560x2560>", "-quality", "90",
                    str(destino), timeout=60)[0] != 0:
            shutil.copy2(origen, destino.with_suffix(origen.suffix.lower()))   # sin ImageMagick: copia tal cual
            destino = destino.with_suffix(origen.suffix.lower())
        self.emitir({"t": "ver", "ruta": str(origen), "imagen": str(destino), "nombre": origen.name,
                     "fecha": int(st.st_mtime), "peso": st.st_size})

    def traer(self, ruta):
        """Copia un archivo del celular a ~/Descargas."""
        raiz = self.montar().resolve()
        origen = (raiz / ruta).resolve()
        if raiz not in origen.parents:
            raise RuntimeError("Fuera del celular")
        descargas = Path(correr("xdg-user-dir", "DOWNLOAD")[1].strip() or Path.home() / "Descargas")
        descargas.mkdir(exist_ok=True)
        destino = descargas / origen.name
        n = 1
        while destino.exists():
            destino = descargas / f"{origen.stem} ({n}){origen.suffix}"
            n += 1
        shutil.copy2(origen, destino)
        self.emitir({"t": "aviso", "texto": f"Guardado en {destino.parent.name}: {destino.name}", "simbolo": "download",
                     "ruta": str(destino)})

    def enviar_archivos(self, rutas):
        urls = []
        for r in rutas:
            r = r[7:] if r.startswith("file://") else r
            r = urllib.parse.unquote(r)
            if os.path.isfile(r):
                urls.append(Path(r).as_uri())
        if not urls:
            raise RuntimeError("Nada que enviar")
        self.dispositivo_llamar("/share", ".share", "shareUrls", "as", len(urls), *urls)
        self.emitir({"t": "aviso", "texto": f"Enviando {len(urls)} archivo(s) al celular", "simbolo": "upload"})

    # -- pantalla del celular (scrcpy por Wi-Fi)
    def adb(self, *args, timeout=20):
        return correr("adb", *args, timeout=timeout)

    def adb_emparejar(self, direccion, codigo):
        c, s, e = self.adb("pair", direccion, codigo)
        ok = c == 0 and "Successfully" in s
        self.emitir({"t": "aviso", "texto": "Emparejado para la pantalla" if ok else f"No se emparejó: {(s + e)[-160:]}",
                     "simbolo": "link" if ok else "error"})

    def adb_conectar(self, direccion):
        c, s, e = self.adb("connect", direccion)
        ok = c == 0 and "connected" in s and "cannot" not in s
        if ok:
            a = ajustes()
            a["adb"] = direccion
            guardar_ajustes(a)
        self.emitir({"t": "aviso", "texto": "Conectado" if ok else f"No se conectó: {(s + e)[-160:]}",
                     "simbolo": "link" if ok else "error"})
        return ok

    def pantalla(self):
        if self.scrcpy and self.scrcpy.poll() is None:
            return
        a = ajustes()
        _, lista, _ = self.adb("devices")
        serie = next((l.split()[0] for l in lista.splitlines()[1:] if l.endswith("device")), None)
        if not serie and a.get("adb"):
            self.adb_conectar(a["adb"])
            _, lista, _ = self.adb("devices")
            serie = next((l.split()[0] for l in lista.splitlines()[1:] if l.endswith("device")), None)
        if not serie:
            raise RuntimeError("El celular no está conectado por depuración inalámbrica (ver Ajustes → PozolPhone)")
        cmd = ["scrcpy", "-s", serie, "--window-title", "PozolPhone · pantalla", "--stay-awake",
               "--max-size", "1600" if not optimizado() else "1200", "--video-bit-rate", "8M" if not optimizado() else "4M"]
        if not a["audio_pantalla"]:
            cmd.append("--no-audio")
        try:
            self.scrcpy = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                           stderr=subprocess.DEVNULL, start_new_session=True)
        except FileNotFoundError:
            raise RuntimeError("Falta scrcpy (ver comandos sudo del instalador)") from None
        threading.Thread(target=lambda: (self.scrcpy.wait(), self.pendiente.set()), daemon=True).start()
        self.pendiente.set()

    # -- segunda pantalla real (Hyprland headless + wayvnc con usuario y contraseña, cifrado TLS)
    def _segunda_estado(self):
        s = self.segunda
        if not s or s["proceso"].poll() is not None:
            return {"activa": False}
        return {"activa": True, "salida": s["salida"], "direccion": f"{ip_local()}:{s['puerto']}",
                "usuario": s["usuario"], "clave": s["clave"]}

    def segunda_pantalla(self, encender):
        if not encender:
            if self.segunda:
                self.segunda["proceso"].terminate()
                correr("hyprctl", "output", "remove", self.segunda["salida"])
                self.segunda = None
            self.pendiente.set()
            return
        if self.segunda and self.segunda["proceso"].poll() is None:
            return
        if not shutil.which("wayvnc"):
            raise RuntimeError("Falta wayvnc (ver comandos sudo del instalador)")
        antes = {m["name"] for m in json.loads(correr("hyprctl", "-j", "monitors", "all")[1] or "[]")}
        correr("hyprctl", "output", "create", "headless", "POZOL")
        time.sleep(0.5)
        nuevas = [m for m in json.loads(correr("hyprctl", "-j", "monitors", "all")[1] or "[]") if m["name"] not in antes]
        if not nuevas:
            raise RuntimeError("Hyprland no creó la pantalla virtual")
        salida = nuevas[0]["name"]
        # Tamaño del Honor 400 en horizontal (2376×1080) a escala 2; si la config Lua no admite «keyword», queda la de Hyprland
        correr("hyprctl", "keyword", "monitor", f"{salida},2376x1080@60,auto,2")
        carpeta = DATOS / "vnc"
        carpeta.mkdir(exist_ok=True, mode=0o700)
        llave, cert = carpeta / "llave.pem", carpeta / "cert.pem"
        if not llave.exists():
            correr("openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
                   "-keyout", str(llave), "-out", str(cert), "-days", "3650", "-subj", "/CN=PozolPhone")
        clave = secrets.token_urlsafe(9)
        conf = carpeta / "config"
        conf.write_text(f"enable_auth=true\nusername=pozol\npassword={clave}\nprivate_key_file={llave}\n"
                        f"certificate_file={cert}\n")
        conf.chmod(0o600)
        puerto = 5901
        p = subprocess.Popen(["wayvnc", "-C", str(conf), "-o", salida, "0.0.0.0", str(puerto)],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.segunda = {"salida": salida, "proceso": p, "puerto": puerto, "usuario": "pozol", "clave": clave}
        self.pendiente.set()

    # -- página Panel
    def iniciar_panel(self):
        a = ajustes()
        if self.panel:
            self.panel.shutdown()
            self.panel.server_close()
            self.panel = None
        if not a["panel"]:
            self.panel_url = ""
            return
        try:
            self.panel = Panel(("0.0.0.0", int(a["puerto"])), PanelManejador)
        except OSError as e:
            log("panel:", e)
            return
        self.panel.pozol = self
        threading.Thread(target=self.panel.serve_forever, daemon=True).start()
        destino = (self.estado.get("dispositivo") or {}).get("ip") or "198.51.100.1"
        self.panel_url = f"http://{ip_local(destino)}:{a['puerto']}/?k={self.token}"
        correr("qrencode", "-o", str(DATOS / "panel-qr.png"), "-s", "8", "-m", "2", self.panel_url)
        log("panel en", self.panel_url.split("?")[0])

    def nuevo_token(self):
        self.token = secrets.token_urlsafe(24)
        (DATOS / "token").write_text(self.token)
        self.iniciar_panel()
        self.pendiente.set()

    # -- bucle de estado
    def bucle(self):
        ultimo_sms = ultimo = 0
        while True:
            hubo = self.pendiente.wait(30)
            self.pendiente.clear()
            time.sleep(0.25)                         # junta ráfagas de señales
            try:
                self.actualizar()
                if self.panel and self.panel_url and (self.estado.get("dispositivo") or {}).get("ip"):
                    ip = ip_local(self.estado["dispositivo"]["ip"])
                    if f"//{ip}:" not in self.panel_url:          # cambió de red
                        self.iniciar_panel()
            except Exception as e:                   # noqa: BLE001
                log("estado:", e)
            if self.pendiente_sms.is_set() and time.time() - ultimo_sms > 1:
                self.pendiente_sms.clear()
                ultimo_sms = time.time()
                self.leer_hilos()
            if not hubo and time.time() - ultimo > 300 and self.id:       # cada 5 min: hilos al día
                ultimo = time.time()
                self.pedir_hilos()

    # -- comandos (barra, app y Luna)
    def comando(self, m, conexion):
        t = m.get("t")
        r = None
        if t == "estado":
            self.saludo(conexion)
        elif t == "notif_responder":
            self.dispositivo_llamar(f"/notifications/{m['id']}", ".notifications.notification", "sendReply", "s",
                                    m["texto"])
        elif t == "notif_descartar":
            self.dispositivo_llamar(f"/notifications/{m['id']}", ".notifications.notification", "dismiss")
        elif t == "musica":
            accion = {"pp": "PlayPause", "sig": "Next", "ant": "Previous"}.get(m.get("accion"))
            if accion:
                self.dispositivo_llamar("/mprisremote", ".mprisremote", "sendAction", "s", accion)
        elif t == "sonar":
            self.dispositivo_llamar("/findmyphone", ".findmyphone", "ring")
        elif t == "ping":
            self.dispositivo_llamar("/ping", ".ping", "sendPing")
        elif t == "enviar_archivos":
            self.enviar_archivos(m.get("rutas", []))
        elif t == "enviar_texto":
            self.dispositivo_llamar("/share", ".share", "shareText", "s", m["texto"])
        elif t == "clip_copiar":
            self.clip.copiar(m["id"], bool(m.get("al_celular")))
        elif t == "clip_fijar":
            self.clip.fijar(m["id"], m.get("fijo", True))
        elif t == "clip_borrar":
            self.clip.borrar(m["id"])
        elif t == "clip_limpiar":
            self.clip.limpiar()
        elif t == "clip_pedir":            # «trae el portapapeles del celular»: Android no deja leerlo, solo se avisa
            self.emitir({"t": "aviso", "simbolo": "smartphone",
                         "texto": "En el celular: toca «Enviar portapapeles» en la notificación de KDE Connect"})
        elif t == "sms_hilos":
            self.pedir_hilos()
        elif t == "sms_abrir":
            self.abrir_hilo(m["hilo"])
        elif t == "sms_cerrar":
            self.hilo_abierto = None
        elif t == "sms_responder":
            self.responder_hilo(m["hilo"], m["texto"])
        elif t == "sms_nuevo":
            self.sms_nuevo(m["numero"], m["texto"])
        elif t == "fotos":
            threading.Thread(target=self._seguro, args=(self.fotos,), daemon=True).start()
        elif t == "fotos_carpeta":                    # mostrar u ocultar una carpeta de fotos
            a = ajustes()
            ocultas = [c for c in a.get("fotos_ocultas") or [] if c != m["clave"]]
            if not m.get("visible", True):
                ocultas.append(m["clave"])
            a["fotos_ocultas"] = ocultas
            guardar_ajustes(a)
            threading.Thread(target=self._seguro, args=(self.fotos,), daemon=True).start()
        elif t == "archivos":
            threading.Thread(target=self._seguro, args=(self.archivos, m.get("ruta", "")), daemon=True).start()
        elif t == "ver":
            threading.Thread(target=self._seguro, args=(self.ver, m["ruta"]), daemon=True).start()
        elif t == "traer":
            threading.Thread(target=self._seguro, args=(self.traer, m["ruta"]), daemon=True).start()
        elif t == "pantalla":
            self.pantalla()
        elif t == "adb_emparejar":
            threading.Thread(target=self._seguro, args=(self.adb_emparejar, m["direccion"], m["codigo"]),
                             daemon=True).start()
        elif t == "adb_conectar":
            threading.Thread(target=self._seguro, args=(self.adb_conectar, m["direccion"]), daemon=True).start()
        elif t == "segunda":
            self.segunda_pantalla(bool(m.get("activa")))
        elif t == "panel_token":
            self.nuevo_token()
        elif t == "ajustes":
            self.clip.podar()
            self.iniciar_panel()
            self.pendiente.set()
        elif t == "emparejar":
            if self.id:
                self.dispositivo_llamar("", "", "acceptPairing")
        elif t.startswith("luna_"):
            r = self.luna(t, m)
        self.pendiente.set()
        return r

    def _seguro(self, fn, *args):
        try:
            fn(*args)
        except Exception as e:           # noqa: BLE001
            self.emitir({"t": "aviso", "texto": str(e), "simbolo": "error"})

    # -- Luna (respuestas en texto para el modelo)
    def _hilo_de(self, contacto):
        c = (contacto or "").strip().lower()
        if not c:
            return None
        for h in self.hilos:
            if c in h["nombre"].lower() or any(numero_clave(c) and numero_clave(c) == numero_clave(n)
                                               for n in h["numeros"]):
                return h
        return None

    def luna(self, t, m):
        e = self.estado
        if not e.get("dispositivo"):
            return "No hay ningún celular emparejado con KDE Connect."
        if not e["dispositivo"]["conectado"]:
            return f"El celular {e['dispositivo']['nombre']} no está conectado ahora (¿misma Wi-Fi?)."
        if t == "luna_estado":
            b, s, mu = e.get("bateria") or {}, e.get("senal") or {}, e.get("musica") or {}
            notifs = [f"{n['app']}: {n['titulo']} — {n['texto'][:80]}" for n in e.get("notificaciones", [])[:6]]
            return {"celular": e["dispositivo"]["nombre"],
                    "bateria": f"{b.get('carga')}%{' (cargando)' if b.get('cargando') else ''}" if b else "desconocida",
                    "senal": f"{s.get('tipo')} {s.get('fuerza')}/4" if s else "desconocida",
                    "musica": f"{mu.get('titulo')} – {mu.get('artista')}" if mu and mu.get("titulo") else "nada",
                    "notificaciones": notifs or "ninguna"}
        if t == "luna_mensajes":
            h = self._hilo_de(m.get("contacto"))
            if not h:
                return [{"de": h["nombre"], "ultimo": h["texto"][:120], "enviado_por_mi": h["enviado"]}
                        for h in self.hilos[:8]] or "No hay mensajes SMS."
            self.mensajes.setdefault(h["hilo"], {})
            try:
                self.dispositivo_llamar("", ".conversations", "requestConversation", "xii", h["hilo"], 0, 10)
            except (RuntimeError, ValueError):
                pass
            time.sleep(1.5)
            ms = sorted(self.mensajes.get(h["hilo"], {}).values(), key=lambda x: x["fecha"])[-8:] or [h]
            r = [{"de": "yo" if x["enviado"] else h["nombre"], "texto": x["texto"],
                  "hora": time.strftime("%d/%m %H:%M", time.localtime(x["fecha"] / 1000))} for x in ms]
            # WhatsApp y otras apps solo llegan como notificación
            r += [{"de": n["titulo"], "texto": n["texto"], "app": n["app"]} for n in e.get("notificaciones", [])
                  if (m.get("contacto") or "").lower() in n["titulo"].lower()]
            return r
        if t == "luna_responder":         # Luna ya pidió permiso antes de llamar
            contacto, texto = m.get("contacto", ""), m.get("texto", "")
            n = next((n for n in e.get("notificaciones", []) if n["responder"]
                      and contacto.lower() in n["titulo"].lower()), None)
            h = self._hilo_de(contacto)
            if n:                         # lo pendiente (p. ej. su WhatsApp sin contestar) va primero
                self.dispositivo_llamar(f"/notifications/{n['id']}", ".notifications.notification", "sendReply", "s",
                                        texto)
                return f"Respondido a {n['titulo']} por {n['app']}."
            if h:
                self.responder_hilo(h["hilo"], texto)
                return f"SMS enviado a {h['nombre']}."
            if re.fullmatch(r"[\d +()-]{7,}", contacto):
                self.sms_nuevo(contacto, texto)
                return f"SMS enviado a {contacto}."
            return f"No encontré a «{contacto}» en los mensajes ni en las notificaciones."
        if t == "luna_sonar":
            self.dispositivo_llamar("/findmyphone", ".findmyphone", "ring")
            return "El celular está sonando."
        if t == "luna_enviar":
            self.enviar_archivos([os.path.expanduser(m.get("ruta", ""))])
            return "Enviado al celular."
        return "Comando desconocido."


def colores_tema():
    """Colores de end-4 (los mismos que la barra) para la página del celular."""
    ruta = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "quickshell/user/generated/colors.json"
    try:
        c = json.loads(ruta.read_text())
    except (OSError, ValueError):
        return {}
    return {k: c[k] for k in ("background", "surface_container_low", "surface_container", "surface_container_high",
                              "on_surface", "on_surface_variant", "primary", "on_primary", "primary_container",
                              "on_primary_container", "secondary_container", "on_secondary_container", "error",
                              "outline_variant") if k in c}


def guardar_ajustes(a):
    AJUSTES.parent.mkdir(parents=True, exist_ok=True)
    AJUSTES.write_text(json.dumps(a, ensure_ascii=False, indent=1))


def avisar_luna(texto):
    """Luna lo dice en voz alta (si está encendida)."""
    try:
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(1)
        s.connect(str(LUNA_SOCKET))
        s.sendall((json.dumps({"t": "decir", "texto": texto}, ensure_ascii=False) + "\n").encode())
        s.close()
    except OSError:
        pass


class Manejador(socketserver.StreamRequestHandler):
    def handle(self):
        pozol = self.server.pozol
        with pozol.candado:
            pozol.clientes.add(self.connection)
        try:
            pozol.saludo(self.connection)
            for linea in self.rfile:
                try:
                    m = json.loads(linea)
                except ValueError:
                    continue
                try:
                    r = pozol.comando(m, self.connection)
                    if "rid" in m:
                        pozol.emitir({"t": "respuesta", "rid": m["rid"], "ok": True, "datos": r}, self.connection)
                except Exception as e:          # noqa: BLE001
                    log("comando", m.get("t"), e)
                    if "rid" in m:
                        pozol.emitir({"t": "respuesta", "rid": m["rid"], "ok": False, "datos": str(e)}, self.connection)
                    else:
                        pozol.emitir({"t": "aviso", "texto": str(e), "simbolo": "error"}, self.connection)
        except (ConnectionResetError, BrokenPipeError):
            pass
        finally:
            with pozol.candado:
                pozol.clientes.discard(self.connection)


class Servidor(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True


def servicio():
    threading.Thread(target=limpiar_cache, args=(True,), daemon=True).start()
    SOCKET.unlink(missing_ok=True)
    pozol = Pozol()
    srv = Servidor(str(SOCKET), Manejador)
    srv.pozol = pozol
    os.chmod(SOCKET, 0o600)

    def salir(*_):
        if pozol.segunda:
            pozol.segunda_pantalla(False)
        SOCKET.unlink(missing_ok=True)
        os._exit(0)
    signal.signal(signal.SIGTERM, salir)
    signal.signal(signal.SIGINT, salir)
    pozol.actualizar()
    pozol.iniciar_panel()
    for f in (pozol.escuchar, pozol.bucle, pozol.clip.vigilar):
        threading.Thread(target=f, daemon=True).start()
    pozol.pendiente.set()
    log("PozolPhone listo en", SOCKET)
    srv.serve_forever()


def consulta(m, espera=20):
    """Manda un comando y devuelve su respuesta (lo usa Luna)."""
    rid = secrets.token_hex(4)
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(espera)
    s.connect(str(SOCKET))
    s.sendall((json.dumps(dict(m, rid=rid), ensure_ascii=False) + "\n").encode())
    resto = b""
    fin = time.time() + espera
    while time.time() < fin:
        datos = s.recv(65536)
        if not datos:
            break
        resto += datos
        *lineas, resto = resto.split(b"\n")
        for l in lineas:
            try:
                r = json.loads(l)
            except ValueError:
                continue
            if r.get("t") == "respuesta" and r.get("rid") == rid:
                s.close()
                return r
    s.close()
    return {"ok": False, "datos": "PozolPhone no respondió"}


if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "servicio":
        servicio()
    elif orden == "consulta" and len(sys.argv) > 2:
        print(json.dumps(consulta(json.loads(sys.argv[2])), ensure_ascii=False, indent=1))
    elif orden == "enviar" and len(sys.argv) > 2:
        s = socket.socket(socket.AF_UNIX)
        s.connect(str(SOCKET))
        s.sendall((sys.argv[2] + "\n").encode())
        time.sleep(0.5)
    else:
        print(__doc__)
