"""Corre la interfaz de verdad en Windows, la maneja y guarda capturas. prueba.py CARPETA_INSTALADA SALIDA"""
import ctypes
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

AQUI = Path(sys.argv[1]).resolve() / "programa"
sys.path.insert(0, str(AQUI))
INTERFAZ, SALIDA = AQUI / "interfaz", Path(sys.argv[2]).resolve()
SALIDA.mkdir(parents=True, exist_ok=True)
CASA = AQUI.parent / "datos"
ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
from PIL import ImageGrab  # noqa: E402

from nucleo import win  # noqa: E402

u32 = win.u32
TUBO = "lalo-widgets-" + "".join(c for c in os.environ["USERNAME"] if c.isalnum() or c == "_")
bien = mal = 0


def di(ok, que, extra=""):
    global bien, mal
    bien, mal = bien + bool(ok), mal + (not ok)
    print("BIEN" if ok else "MAL ", que, extra, flush=True)


def pide(**d):
    for _ in range(20):
        try:
            with open(rf"\\.\pipe\{TUBO}", "r+b", buffering=0) as f:
                f.write((json.dumps(d) + "\n").encode())
                return json.loads(f.readline() or b'""')
        except OSError:
            time.sleep(0.1)
    return None


def ipc(d, f, *a):
    return pide(destino=d, funcion=f, args=list(a))


def foto(n, espera=1.2):
    time.sleep(espera)
    ImageGrab.grab(all_screens=False).save(SALIDA / f"{n}.png")


def teclas(*vk):
    for v in vk:
        u32.keybd_event(v, u32.MapVirtualKeyW(v, 0), 1 if 0x21 <= v <= 0x2E or v in (0x5B,) else 0, 0)
        time.sleep(0.03)
    for v in reversed(vk):
        u32.keybd_event(v, u32.MapVirtualKeyW(v, 0), 2 | (1 if 0x21 <= v <= 0x2E or v in (0x5B,) else 0), 0)
        time.sleep(0.03)


def marcos():
    return {v["h"]: v["marco"] for v in win.ventanas(ui.pid) if v["aqui"] and v["h"] in mias}


def barra():
    return any(u32.IsWindowVisible(h) for h in win.barras())


def area():
    r = (ctypes.c_long * 4)()
    u32.SystemParametersInfoW(0x30, 0, r, 0)
    return list(r)


SEG = CASA / "config/lalo-widgets/seguridad.json"
SEG.parent.mkdir(parents=True, exist_ok=True)
SEG.write_text('{"ofrecido": true}')           # que la oferta de seguridad no tape las capturas; se prueba al final
antes = {"barra": barra(), "area": area(), "fondo": win.fondo_actual()}
print("antes", antes)
reg = open(SALIDA / "interfaz.log", "w", encoding="utf-8", errors="replace")
ui = subprocess.Popen([sys.executable, "-X", "faulthandler", "-m", "nucleo.principal", str(INTERFAZ), "--config", str(CASA)], cwd=AQUI, stdout=reg,
                      stderr=subprocess.STDOUT, env={**os.environ, "LALO_PRUEBA": "1", "LALO_SIN_REINTENTO": "1", "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"})
for _ in range(90):
    time.sleep(0.5)
    if "LISTA" in (SALIDA / "interfaz.log").read_text(encoding="utf-8", errors="replace") or ui.poll() is not None:
        break
di(ui.poll() is None, "arranca")
mias = []
try:
    foto("01-inicio", 8)
    texto = lambda: (SALIDA / "interfaz.log").read_text(encoding="utf-8", errors="replace")  # noqa: E731
    for _ in range(80):
        if "[barra] se ve" in texto():
            break
        time.sleep(0.5)
    print(*[x for x in texto().splitlines() if x.startswith(("[barra]", "Equipo", "Creating QRhi")) or "Adapter" in x or "adapter" in x][:8], sep="\n")
    di("[barra] se ve" in texto(), "nuestra barra se ve en la pantalla")
    foto("01-inicio", 1.5)
    di(not barra(), "barra de Windows oculta")
    di(area()[1] > 20 and area()[3] < u32.GetSystemMetrics(1) - 40, "área de trabajo, con lugar para la barra y el dock", area())
    previas = {v["h"] for v in win.ventanas(ui.pid)}
    for i in range(3):
        subprocess.Popen(["charmap.exe"] if i == 9 else ["mspaint.exe"] if i == 1 else ["notepad.exe"] if i == 0 else ["explorer.exe", "C:\\"])
        time.sleep(2)
    mias = [v["h"] for v in win.ventanas(ui.pid) if v["h"] not in previas]
    print("ventanas", [(v["clase"], v["titulo"], v["marco"]) for v in win.ventanas(ui.pid)])
    di(len(mias) >= 2, "ventanas de prueba", len(mias))
    originales = marcos()
    foto("02-ventanas")
    # dock de abajo: se ve, y su icono del Explorador trae la ventana minimizada
    fijas = json.loads((CASA / "config/illogical-impulse/config.json").read_text(encoding="utf-8"))["dock"]
    print("dock", fijas)
    di(fijas["enable"] and "explorer" in fijas["pinnedApps"], "dock encendido con apps de Windows")
    # lectura de accesos directos: igual que lo que dice Windows
    acc = SALIDA / "prueba ñ.lnk"
    subprocess.run(["powershell", "-NoProfile", "-Command", f"$l=(New-Object -ComObject WScript.Shell).CreateShortcut('{acc}'); $l.TargetPath='C:\\Windows\\System32\\notepad.exe'; $l.Save()"])
    x = subprocess.run([sys.executable, "-c", "import sys, pathlib; from nucleo.principal import destino, ancladas; print(destino(pathlib.Path(sys.argv[1]).read_bytes())); print(ancladas())", str(acc)],
                       cwd=AQUI, capture_output=True, text=True)
    di(x.stdout.lower().startswith("c:\\windows\\system32\\notepad.exe"), "lee los accesos anclados", x.stdout.split("\n")[:2] + [x.stderr[-300:]])
    n = len(set(fijas["pinnedApps"]) | {v["clase"] for v in win.ventanas(ui.pid)})
    explorador = next((v["h"] for v in win.ventanas(ui.pid) if v["clase"] == "explorer"), 0)
    win.minimizar(explorador)
    time.sleep(1.5)
    x = round(960 - (108 + 53 * n) / 2 + 72)
    u32.SetCursorPos(x, 1044)
    time.sleep(1.5)
    foto("02-dock", 0.5)
    u32.mouse_event(2, 0, 0, 0, 0)
    time.sleep(0.12)
    u32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(1.5)
    di(explorador and not u32.IsIconic(explorador) and u32.GetForegroundWindow() == explorador, "el icono del dock trae su ventana", (n, x))
    win.minimizar(explorador, False)
    u32.SetCursorPos(1000, 700)
    for _ in range(40):                                 # el Explorador tarda en restaurarse mientras carga
        time.sleep(0.5)
        if marcos().get(explorador) == originales.get(explorador):
            break
    di(marcos() == originales, "y la deja donde estaba", (marcos(), originales))
    # tipo de ventanas
    d = CASA / "config/lalo-widgets"
    pide(op="orden", cmd=["sh", "ventanas.sh", "mosaico"])
    foto("03-mosaico", 2)
    for _ in range(26):                                 # una ventana que sigue cargando (el Explorador) se acomoda en cuanto responde
        m = marcos()
        cajas = list(m.values())
        pisan = any(a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3] for i, a in enumerate(cajas) for b in cajas[i + 1:])
        if m != originales and not pisan:
            break
        time.sleep(0.5)
    print("mosaico", m)
    di(m != originales and not pisan, "mosaico sin encimarse")
    pide(op="orden", cmd=["sh", "ventanas.sh", "desplazables"])
    foto("04-desplazables", 2)
    m = marcos()
    print("desplazables", m)
    di(len({c[1] for c in m.values()}) == 1 and len({c[0] for c in m.values()}) == len(m), "desplazables en columnas")
    u32.SetCursorPos(1000, 900)
    # atajos de Linux
    pide(op="orden", cmd=["sh", "atajos.sh", "linux"])
    time.sleep(1)
    f0 = u32.GetForegroundWindow()
    teclas(0x5B, 0x27)
    time.sleep(0.8)
    f1 = u32.GetForegroundWindow()
    teclas(0x5B, 0x27)
    time.sleep(0.8)
    di(f0 != f1 or u32.GetForegroundWindow() != f1, "Win+→ cambia de ventana", (f0, f1, u32.GetForegroundWindow()))
    teclas(0x5B, 0x44)
    time.sleep(1)
    di(u32.IsZoomed(u32.GetForegroundWindow()), "Win+D maximiza")
    foto("05-maximizada")
    teclas(0x5B, 0x44)
    time.sleep(0.5)
    teclas(0x5B, 0x46)
    foto("06-completa")
    teclas(0x5B, 0x46)
    time.sleep(0.5)
    teclas(0x5B)
    foto("07-buscar", 2)
    teclas(0x1B)
    teclas(0x5B, 0x5A)
    foto("08-menu", 2)
    teclas(0x5B, 0x5A)
    pide(op="orden", cmd=["sh", "ventanas.sh", "clasicas"])
    time.sleep(2)
    m = marcos()
    print("clásicas", m, "originales", originales)
    di(all(abs(a - b) <= 2 for h in m for a, b in zip(m[h], originales[h])), "las ventanas vuelven a su lugar")
    pide(op="orden", cmd=["sh", "atajos.sh", "windows"])
    # maximizar a pantalla completa tapa la barra; los servicios responden
    entorno = {**os.environ, "XDG_CONFIG_HOME": str(CASA / "config"), "XDG_CACHE_HOME": str(CASA / "cache"), "PYTHONUTF8": "1", "LALO_TUBO": TUBO, "PYTHONPATH": str(AQUI / "guiones/apoyo"), "LALO_PID": str(os.getpid())}

    def guion(n, *a, seg=6, manda=""):
        p = subprocess.Popen([sys.executable, str(AQUI / "guiones" / n), *a], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=entorno)
        if manda:
            p.stdin.write(manda.encode())
            p.stdin.flush()
        junto = []
        threading.Thread(target=lambda: junto.extend(iter(p.stdout.readline, b"")), daemon=True).start()     # si nadie lee, al cerrarlo se pierde
        time.sleep(seg)
        p.kill()
        time.sleep(0.3)
        return b"".join(junto).decode("utf-8", "replace")
    x = guion("sistema.py")
    di('"cpu"' in x and '"drives"' in x, "sistema.py", x[:700])
    x = guion("tareas.py", "procesos", seg=9)
    di('"procesos"' in x, "tareas.py procesos", x[:200])
    x = guion("tareas.py", "inicio", seg=3)
    di('"inicio"' in x, "tareas.py inicio", x[:300])
    x = guion("term.py", seg=9, manda='{"op":"resize","cols":80,"rows":10}\n{"op":"text","data":"echo lalo$(40+2)\\r"}\n')
    di("lalo42" in x, "term.py", x[-400:])
    r = subprocess.run([sys.executable, "-c", """
import importlib.util, sys, pathlib
sys.path.insert(0, sys.argv[1])
for p in sorted(pathlib.Path(sys.argv[1]).glob('*.py')):
    if (pathlib.Path(sys.argv[2]) / p.name).exists(): continue
    try:
        e = importlib.util.spec_from_file_location(p.stem, p); m = importlib.util.module_from_spec(e); e.loader.exec_module(m)
    except BaseException as x: print(p.name, type(x).__name__, x)
""", str(CASA / "config/lalo-widgets"), str(AQUI / "guiones")], capture_output=True, text=True, env={**entorno, "PYTHONPATH": str(AQUI / "guiones/apoyo")})
    di(not r.stdout, "los demás guiones cargan en Windows", r.stdout + r.stderr[-300:])
    # paneles
    for n, at in (("09-izquierda", "sidebarLeftToggle"), ("10-derecha", "sidebarRightToggle"), ("11-escritorios", "overviewWorkspacesToggle"),
                  ("12-atajos", "cheatsheetToggle"), ("13-multimedia", "mediaControlsToggle"), ("14-sesion", "sessionToggle"),
                  ("15-fondos", "wallpaperSelectorToggle")):
        print(at, pide(op="atajo", nombre=at))
        foto(n, 2)
        pide(op="atajo", nombre=at)
        time.sleep(0.5)
    # panel de Ajustes con el ratón: atajos y tipo de ventanas; no debe cerrarse al pulsar dentro
    def raton(x, y, clic=True, rueda=0):
        u32.SetCursorPos(x, y)
        time.sleep(0.6)
        for _ in range(rueda):
            u32.mouse_event(0x800, 0, 0, -120 & 0xFFFFFFFF, 0)
            time.sleep(0.05)
        if clic:
            u32.mouse_event(2, 0, 0, 0, 0)
            time.sleep(0.12)
            u32.mouse_event(4, 0, 0, 0, 0)
            time.sleep(1.5)
    raton(1840, 20)
    raton(1700, 900, clic=False, rueda=25)
    time.sleep(1)
    raton(1770, 623)
    raton(1715, 558)
    foto("22-ajustes", 1)
    d = CASA / "config/lalo-widgets"
    v = [(d / n).read_text().strip() if (d / n).exists() else "" for n in ("atajos", "ventanas")]
    di(v == ["linux", "mosaico"], "botones de atajos y ventanas", v)
    raton(1600, 623)
    raton(1605, 558)
    v = [(d / n).read_text().strip() if (d / n).exists() else "" for n in ("atajos", "ventanas")]
    di(v[0] == "windows" and v[1] in ("normales", "clasicas"), "y regresan sin cerrarse el panel", v)
    # dock de abajo: ocultarlo suelta su franja y queda guardado; luego se vuelve a fijar
    def en_disco():
        x = json.loads((CASA / "config/illogical-impulse/config.json").read_text(encoding="utf-8"))["dock"]
        return x["enable"], x["pinnedOnStartup"], area()[3] < u32.GetSystemMetrics(1) - 40
    raton(1600, 713)
    raton(1825, 757)
    v = en_disco()
    foto("23-dock-oculto", 0.5)
    raton(1605, 757)
    v2 = en_disco()
    di(not v[0] and not v[2] and v2 == (True, True, True), "dock: ocultar y fijar, y queda guardado", (v, v2))
    raton(1600, 713)
    raton(1000, 700)
    pide(op="orden", cmd=["qs", "-p", str(INTERFAZ / "qs/settings.qml")])
    foto("16-ajustes-end4", 4)
    (CASA / "config/lalo-widgets/fondo-animado.json").write_text('{"tipo":"shader","ruta":"aurora","titulo":"Aurora"}')
    for h in mias:
        win.minimizar(h)
    pide(op="orden", cmd=["sh", "abrir-fondos.sh"])
    foto("18-fondos-app", 7)
    pide(op="orden", cmd=["sh", "abrir-fondos.sh", "alternar"])
    foto("19-fondo-animado", 2)
    pt = win.w.POINT()
    u32.GetCursorPos(win.ctypes.byref(pt))
    print("puntero", pt.x, pt.y)
    arr = win.u32.FindWindowW("Progman", None)
    hijos, c = [], u32.GetWindow(arr, 5)
    while c:
        hijos.append(win.clase(c))
        c = u32.GetWindow(c, 2)
    qt = next((i for i, x in enumerate(hijos) if x.startswith("Qt")), -1)
    di(qt > hijos.index("SHELLDLL_DefView") if "SHELLDLL_DefView" in hijos else True, "fondo animado bajo los iconos", hijos)
    u32.ShowWindow(u32.FindWindowW("CASCADIA_HOSTING_WINDOW_CLASS", None), 6)
    foto("19-fondo-animado", 1)
    pide(op="orden", cmd=["sh", "abrir-musica.sh", "buscar", "Natalia Lafourcade"])
    foto("20-musica", 9)
    print("reproducir", guion("musica.py", "reproducir", "yt:dQw4w9WgXcQ", '{"titulo":"Prueba"}', seg=12)[:400])
    foto("21-musica-suena", 8)
    pide(destino="fondos", funcion="quitar")
    SEG.unlink()
    for _ in range(2):
        pide(op="orden", cmd=["python3", str(SEG.with_name("seguridad.py")).replace("\\", "/"), "ofrecer"])
        time.sleep(4)
    import psutil
    k = [p for p in psutil.process_iter(["name", "cmdline"]) if "_instalar" in (p.info["cmdline"] or []) and any("seguridad.py" in x for x in p.info["cmdline"])]
    di(len(k) == 1, "Seguridad: después de actualizar se ofrece una sola vez, en su consola", [p.info["name"] for p in k])
    foto("22-seguridad", 1)
    for p in k:
        p.kill()
    di(ui.poll() is None, "sigue viva")
finally:
    for h in mias:
        win.cerrar(h)
    if ui.poll() is None:
        print("salir", pide(op="salir"))
        try:
            ui.wait(12)
        except subprocess.TimeoutExpired:
            di(False, "no cerró sola")
            ui.kill()
    time.sleep(3)
    reg.close()
    print("después", {"barra": barra(), "area": area()})
    di(barra() == antes["barra"] and area() == antes["area"], "Windows quedó como estaba")
    foto("17-despues")
    subprocess.run([sys.executable, "-m", "nucleo.escritorio", "restaurar", str(CASA)], cwd=AQUI)
    di(win.fondo_actual() == antes["fondo"], "fondo original", win.fondo_actual())
print(f"{bien} bien, {mal} mal")
t = (SALIDA / "interfaz.log").read_text(encoding="utf-8", errors="replace").splitlines()
print("---- registro ----")
for x in dict.fromkeys(t):
    print(x[:260])
sys.exit(bool(mal))
