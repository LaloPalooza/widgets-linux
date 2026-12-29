"""Que nunca falten las dos barras: tamaños de pantalla, fallos y congelamientos. barras.py CARPETA_INSTALADA SALIDA"""
import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(sys.argv[1]).resolve() / "programa"
sys.path.insert(0, str(AQUI))
INTERFAZ, SALIDA, CASA = AQUI / "interfaz", Path(sys.argv[2]).resolve(), AQUI.parent / "datos"
SALIDA.mkdir(parents=True, exist_ok=True)
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
import psutil  # noqa: E402
from PIL import ImageGrab  # noqa: E402

from nucleo import win  # noqa: E402

u32, mal, n = win.u32, 0, 0
(CASA / "config/lalo-widgets").mkdir(parents=True, exist_ok=True)
(CASA / "config/lalo-widgets/seguridad.json").write_text('{"ofrecido": true}')      # que la oferta de seguridad no estorbe


def di(ok, que, extra=""):
    global mal
    mal += not ok
    print("BIEN" if ok else "MAL ", que, extra, flush=True)


def barra():
    return any(u32.IsWindowVisible(h) for h in win.barras())


def espera(f, seg):
    t = time.time()
    while time.time() - t < seg:
        if f():
            return True
        time.sleep(0.5)
    return False


def abre(**mas):
    global n
    n += 1
    f = SALIDA / f"{n}.log"
    p = subprocess.Popen([sys.executable, "-m", "nucleo.principal", str(INTERFAZ), "--config", str(CASA)], cwd=AQUI, stdout=open(f, "w", encoding="utf-8"),
                         stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1", **mas})
    return p, lambda: f.read_text(encoding="utf-8", errors="replace")


def resumen(t):
    v = [x[:200] for x in dict.fromkeys(t().splitlines()) if x.startswith(("[barra]", "Equipo", "Traceback", "No se pudo")) or "dapter" in x or "Creating" in x or "rror" in x]
    v.sort(key=lambda x: not x.startswith(("[", "Equipo", "Trace")))
    print("   ", "\n    ".join(v[:12]), flush=True)


def cierra(p=None):
    subprocess.run([sys.executable, "-m", "nucleo.principal", "--salir"], cwd=AQUI)
    if p:
        try:
            p.wait(15)
        except subprocess.TimeoutExpired:
            p.kill()
    time.sleep(3)


def escala(pasos):
    u32.SystemParametersInfoW(0x9F, pasos, None, 1)
    time.sleep(3)


for nombre, pasos in (("100 %", 0), ("150 %", 2)):
    if pasos:
        escala(pasos)
    p, t = abre(LALO_SIN_REINTENTO="1")
    di(espera(lambda: "[barra] se ve" in t(), 60), f"{nombre}: nuestra barra se ve")
    di(espera(lambda: not barra(), 5), f"{nombre}: y hasta entonces se oculta la de Windows")
    resumen(t)
    time.sleep(3)
    ImageGrab.grab().save(SALIDA / f"{n}-{nombre[:3]}.png")
    if not pasos:                                       # congelada: la barra de Windows debe volver sola, y quitarse al reaccionar
        x = psutil.Process(p.pid)
        x.suspend()
        di(espera(barra, 30), "congelada: vuelve la de Windows")
        # abrirla de nuevo cierra la trabada, en vez de decir «ya está abierta»
        p2, t2 = abre(LALO_SIN_REINTENTO="1")
        di(espera(lambda: "[barra] se ve" in t2(), 60) and p.poll() is not None, "abrir otra vez con la anterior trabada")
        p, t = p2, t2
        di(espera(lambda: not barra(), 10), "y se oculta la de Windows")
        p.kill()
        di(espera(barra, 10), "cerrada a la fuerza: vuelve la de Windows")
        time.sleep(2)
    else:
        cierra(p)
        di(barra(), "al salir vuelve la de Windows")
        escala(0)

tardan = []
for i in range(8):                                      # arranques seguidos: que ninguno se trabe
    p, t = abre(LALO_SIN_REINTENTO="1")
    t0 = time.time()
    if not espera(lambda: "[barra] se ve" in t(), 45):
        di(False, f"arranque {i + 1}", t()[-3000:])
    tardan.append(round(time.time() - t0, 1))
    p.kill()
    espera(barra, 10)
    time.sleep(1)
di(max(tardan) < 45, "ocho arranques seguidos", tardan)

p, t = abre(LALO_PRUEBA_SIN_BARRA="1")
nunca = not espera(lambda: not barra(), 25)
di(nunca, "si la nuestra no se ve, la de Windows no se quita")
di(espera(lambda: p.poll() is not None, 30), "y se reabre con dibujo por software")
time.sleep(12)
di(not (CASA / "dibujo").exists() and barra(), "sigue la de Windows")
for x in psutil.process_iter(["cmdline"]):               # la que se reabrió puede estar todavía arrancando
    if "nucleo.principal" in (x.info["cmdline"] or []):
        x.kill()
time.sleep(4)
(CASA / "dibujo").write_text("software")                # lo que queda guardado cuando esa forma sí sirvió
p, t = abre()
di(espera(lambda: "[barra] se ve" in t(), 60) and "dibujo: software" in t(), "por software se ve")
resumen(t)
cierra(p)
(CASA / "dibujo").unlink(missing_ok=True)

q = INTERFAZ / "qs/shell.qml"
limpio = q.read_bytes()
q.write_bytes(limpio + b"\nroto {")
p, t = abre()
di(espera(lambda: p.poll() is not None, 40) and barra(), "si no carga, termina y Windows conserva su barra", p.poll())
q.write_bytes(limpio)
print(mal, "mal")
sys.exit(bool(mal))
