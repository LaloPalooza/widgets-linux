"""Apps recién instaladas en la pantalla de inicio, en un Android de verdad:  inicio.py CAPTURAS   (la Capa ya instalada y como inicio, adb root)
Usa una app del sistema: la quita y la vuelve a poner para el usuario, que para Android es desinstalar e instalar."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

SAL = Path(sys.argv[1])
SAL.mkdir(exist_ok=True)
P = "mx.lalo.capa"
D = f"/data/data/{P}"
mal = 0


def sh(x):
    return subprocess.run(["adb", "shell", x], capture_output=True, timeout=120).stdout.decode("utf-8", "replace").strip()


def di(ok, que, extra=""):
    global mal
    mal += not ok
    print("BIEN" if ok else "MAL ", que, extra, flush=True)


def espera(f, seg=30):
    t = time.time()
    while time.time() - t < seg:
        if f():
            return True
        time.sleep(1.5)
    return bool(f())


def foto(n):
    (SAL / f"inicio-{n}.png").write_bytes(subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True).stdout)


def escritorio():
    try:
        return json.loads(sh(f"cat {D}/files/escritorio.json"))
    except ValueError:
        return {"paginas": [], "dock": []}


def cosas():
    e = escritorio()
    return [c for p in e["paginas"] for c in p] + e["dock"]


def veces(paq, solo_suelta=False):
    return sum((c["clave"].startswith(paq + "/")) + (0 if solo_suelta else sum(a.startswith(paq + "/") for a in c["apps"])) for c in cosas())


def conocidas():
    m = re.search(r'inicio\.conocidas">([^<]*)', sh(f"cat {D}/shared_prefs/ajustes.xml"))
    return m[1].split("|") if m else []


def quitar(a):
    sh(f"pm uninstall --user 0 {a}")
    ok = espera(lambda: veces(a) == 0 and a not in conocidas())
    if not ok:                  # ¿quién estaba al frente, y Android ya había mandado el aviso?
        print("   diagnóstico:", veces(a), a in conocidas(), sh("dumpsys activity activities | grep -m2 ResumedActivity"), "\n", sh("dumpsys activity broadcasts | grep -A6 'BROADCAST QUEUE' | head -40"), "\n", sh("logcat -d -t 60 | grep -i 'capa\\|anr\\|PACKAGE_REMOVED'"))
    return ok


def instalar(a):
    sh(f"cmd package install-existing --user 0 {a}")


sh("input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; input keyevent KEYCODE_HOME")
lanzables = set(re.findall(r"^\s*([\w.]+)/", sh("cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER"), re.M))
app = next(a for a in ("com.google.android.deskclock", "com.android.deskclock", "com.android.calculator2", "com.google.android.calculator", "com.google.android.calendar", "com.android.calendar",
                       "com.google.android.contacts", "com.android.contacts", "com.google.android.apps.maps", "com.google.android.youtube", "com.android.gallery3d") if a in lanzables)
di(espera(lambda: app in conocidas()), "toma nota de las apps que ya había", f"{len(conocidas())} apps; prueba con {app}")
di(espera(lambda: len(cosas()) > 3), "el inicio de fábrica queda guardado")     # se escribe un poco después de tomar nota: en un equipo lento, antes no hay nada
antes = [c["clave"] or c["nombre"] for c in cosas()]
time.sleep(5)
ahora = [c["clave"] or c["nombre"] for c in cosas()]
di(ahora == antes, "y no las agrega al inicio", [x for x in ahora if x not in antes])
di(quitar(app), "al desinstalar sale del inicio")
instalar(app)
di(espera(lambda: veces(app, True) == 1), "recién instalada: se pone sola en el inicio")
time.sleep(1)
foto("nueva")
sh("input keyevent KEYCODE_HOME")
time.sleep(4)
di(veces(app) == 1, "una sola vez")
# con la Capa cerrada mientras se instala
quitar(app)
sh(f"am force-stop {P}")
instalar(app)
time.sleep(2)
sh("input keyevent KEYCODE_HOME")
di(espera(lambda: veces(app, True) == 1), "instalada con la Capa cerrada: aparece al volver")
# apagada la opción
quitar(app)
sh(f"am force-stop {P}")
u = sh(f"stat -c %u:%g {D}/shared_prefs")
sh(f"sed -i 's#</map>#<boolean name=\"inicio.nuevas\" value=\"false\" /></map>#' {D}/shared_prefs/ajustes.xml; chown {u} {D}/shared_prefs/ajustes.xml; restorecon {D}/shared_prefs/ajustes.xml; input keyevent KEYCODE_HOME")
time.sleep(5)
instalar(app)
di(espera(lambda: app in conocidas()) and veces(app) == 0, "con la opción apagada no se agrega")
sh(f"am force-stop {P}; sed -i 's#<boolean name=\"inicio.nuevas\" value=\"false\" />##' {D}/shared_prefs/ajustes.xml; chown {u} {D}/shared_prefs/ajustes.xml; restorecon {D}/shared_prefs/ajustes.xml; input keyevent KEYCODE_HOME")
time.sleep(5)
di(veces(app) == 0, "al volver a prenderla no mete las que ya estaban")
# tiempos de arranque recién instalada (sin precompilar), sin y con lo guardado
def arranque(que, antes="true"):
    # al cerrarla, Android la reabre solo (es el inicio): el registro se limpia antes; lo guardado se borra con ella cerrada
    sh(f"cmd package compile --reset {P}; {antes}; logcat -c; am force-stop {P}; input keyevent KEYCODE_HOME")
    time.sleep(12)
    t = sh("logcat -d -s Capa:I ActivityTaskManager:I")
    v = {k: int(n) for k, n in re.findall(r"Capa\s*: (iconos [^:]+): (\d+) ms", t)}
    d = re.search(r"Displayed %s\S*.*?: \+(?:(\d+)s)?(\d+)ms" % re.escape(P), t)
    print("tiempos", que, v, "pantalla", d and int(d[1] or 0) * 1000 + int(d[2]), "ms", flush=True)
    return v


a = arranque("sin nada guardado", f"rm -f {D}/files/apps.bin {D}/files/vidrio.*")
b = arranque("con lo guardado")
di("iconos completos" in a and "iconos del inicio (sin guardar)" in a, "sin nada guardado salen primero los del inicio")
di("iconos guardados" in b and "iconos completos" not in b, "con lo guardado no los vuelve a dibujar")
foto("arranque")
di(veces(app) == 0 and len(cosas()) > 0 and not sh("logcat -d -b crash | grep -c mx.lalo.capa").strip("0"), "sin cierres y con el escritorio intacto")
print(mal, "mal")
sys.exit(bool(mal))
