"""Actualizaciones de la Capa en un Android de verdad (emulador):  novedades.py CARPETA_CON_APK CAPTURAS"""
import base64
import hashlib
import http.server
import json
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

D, SAL = Path(sys.argv[1]), Path(sys.argv[2])
SAL.mkdir(exist_ok=True)
W = D / "web"
W.mkdir(exist_ok=True)
P = "mx.lalo.capa"
malas = []


def adb(*a, bin=False):
    r = subprocess.run(["adb", *a], capture_output=True, timeout=120).stdout
    return r if bin else r.decode("utf-8", "replace").strip()


def sh(x):
    return adb("shell", x)


def di(bien, que, extra=""):
    print("BIEN" if bien else "MAL ", que, extra, flush=True)
    if not bien:
        malas.append(que)


def foto(n):
    (SAL / f"{n}.png").write_bytes(adb("exec-out", "screencap", "-p", bin=True))


def version():
    m = re.search(r"versionName=0\.(\d+)", sh(f"dumpsys package {P}"))
    return int(m[1]) if m else 0


def estado():
    try:
        return json.loads(sh(f"cat /data/data/{P}/files/novedades-estado.json"))
    except ValueError:
        return {}


def espera(f, seg=60):
    t = time.time()
    while time.time() - t < seg:
        r = f()
        if r:
            return r
        time.sleep(2)
    return f()


def publica(v, trampa=False, **mas):
    apk = (D / f"{v}.apk").read_bytes()
    (W / f"{v}.apk").write_bytes(apk)
    datos = json.dumps({"fecha": "hoy", "notas": [f"Prueba {v}"], "android": {"numero": v, "version": f"0.{v}", "url": f"http://10.0.2.2:8124/{v}.apk",
                                                                             "sha256": hashlib.sha256(apk).hexdigest(), "tam": len(apk)} | mas})
    firma = subprocess.run(["openssl", "dgst", "-sha256", "-sign", D / "k.pem"], input=datos.encode(), check=True, capture_output=True).stdout
    (W / "novedades.json").write_text(json.dumps({"datos": datos.replace("hoy", "ayer") if trampa else datos, "firma": base64.b64encode(firma).decode()}))


def ciclo():
    return sh(f"cmd jobscheduler run -f {P} 71")


def pantalla(si):
    sh("input keyevent " + ("KEYCODE_WAKEUP" if si else "KEYCODE_SLEEP"))
    if si:
        sh("wm dismiss-keyguard")
    time.sleep(2)


def toca(texto):
    """Toca lo que diga ese texto (o su descripción)."""
    sh("uiautomator dump /data/local/tmp/u.xml")
    for n in re.findall(r"<node [^>]*>", sh("cat /data/local/tmp/u.xml")):
        if f'text="{texto}"' in n or f'content-desc="{texto}"' in n:
            a, b, c, d = map(int, re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n).groups())
            sh(f"input tap {(a + c) // 2} {(b + d) // 2}")
            time.sleep(2)
            return True
    return False


class S(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a):
        super().__init__(*a, directory=str(W))

    def log_message(self, *a):
        pass


threading.Thread(target=http.server.ThreadingHTTPServer(("0.0.0.0", 8124), S).serve_forever, daemon=True).start()
adb("root")
time.sleep(4)
adb("wait-for-device")
print("Android", sh("getprop ro.build.version.release"))
print(adb("install", "-r", str(D / "900.apk")))
sh(f"appops set {P} REQUEST_INSTALL_PACKAGES allow; pm grant {P} android.permission.POST_NOTIFICATIONS; cmd package set-home-activity {P}/.Principal")
pantalla(True)
sh("input keyevent KEYCODE_HOME")
di(espera(lambda: sh(f"pidof {P}"), 40) and version() == 900, "abre la 900 como inicio")
time.sleep(12)
sh(f"echo mio > /data/data/{P}/files/marca")

pantalla(False)
publica(901, trampa=True)
ciclo()
di(espera(lambda: "firma" in estado().get("situacion", ""), 40) and version() == 900, "firma cambiada: rechazada", estado().get("situacion"))
publica(901, sha256="0" * 64)
ciclo()
di(espera(lambda: "no coincide" in estado().get("situacion", ""), 40) and version() == 900, "APK distinto: rechazado", estado().get("situacion"))
pantalla(True)
publica(901)
ciclo()
di(espera(lambda: "apagada" in estado().get("situacion", ""), 40) and version() == 900, "pantalla en uso: espera", estado().get("situacion"))
sh("input keyevent KEYCODE_HOME")
time.sleep(4)
foto("1-inicio-900")
pantalla(False)
ciclo()
di(espera(lambda: version() == 901, 60), "pantalla apagada: se instala sola, sin preguntar", f"0.{version()} {estado().get('situacion')}")
pantalla(True)
sh("input keyevent KEYCODE_HOME")
di(espera(lambda: sh(f"pidof {P}"), 30) and "mio" in sh(f"cat /data/data/{P}/files/marca"), "abre y conserva los datos")
time.sleep(8)
di("actualizada" in sh("dumpsys notification --noredact").lower(), "avisa que se actualizó")
foto("2-inicio-901")
print("ajustes:", [toca(x) for x in ("Ajustes", "Actualizaciones")])
foto("3-ajustes")

pantalla(False)
publica(902)
ciclo()
espera(lambda: version() == 902, 60)
sh("logcat -c")
pantalla(True)
sh("input keyevent KEYCODE_HOME")
time.sleep(8)
di(version() == 902 and "rota a prop" in sh("logcat -d -b crash"), "la 902 se cierra al abrir (a propósito)")
foto("4-rota")
pantalla(False)
publica(903)
print(ciclo())
di(espera(lambda: version() == 903, 90), "aun así recibe e instala la 903", f"0.{version()} {estado()}")
sh("logcat -c")
pantalla(True)
sh("input keyevent KEYCODE_HOME")
time.sleep(12)
di(sh(f"pidof {P}") and "FATAL" not in sh("logcat -d -b crash") and "mio" in sh(f"cat /data/data/{P}/files/marca"), "y el inicio vuelve a funcionar")
foto("5-arreglada")
print(len(malas), "mal")
sys.exit(bool(malas))
