#!/usr/bin/env python3
"""Las herramientas de seguridad que trae Kali, instaladas directo en tu sistema: sin Kali, contenedor ni máquina virtual.

  seguridad.py estado              un JSON con las categorías, qué hay instalado y de dónde sale cada una
  seguridad.py ofrecer             abre el menú una sola vez (después de actualizar); si ya se ofreció, nada
  seguridad.py instalar [a,b,c]    abre una terminal e instala esas (sin lista, muestra el menú)
  seguridad.py quitar              quita las que se instalaron desde aquí (pregunta antes)
  seguridad.py quitar-kali         quita el Kali aparte de la versión 2026-12-29 (pregunta antes)

Linux: pacman; las que no están en CachyOS/Arch salen de BlackArch (se pregunta antes de agregarlo). Windows: winget y Scoop.
En Android son comandos para Termux (Seguridad.kt). Cada orden con sudo se muestra y se pregunta. Datos: ~/.config/lalo-widgets/seguridad.json."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

WIN = sys.platform == "win32"
AQUI = Path(__file__).resolve().parent
LW = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lalo-widgets"
ESTADO = LW / "seguridad.json"
KALI = LW / "kali.json"
# Instalador oficial de BlackArch (comprueba la firma de su llavero), fijado a una versión revisada
STRAP = "https://raw.githubusercontent.com/BlackArch/blackarch-site/63ccc72bf9bb63f17a015d3a1117dabc85bdbdce/strap.sh"
STRAP_SHA = "dc0737cc75d64d03e9ec2212f989f17cdcf0162c2db5980e256093e293abfb8b"
ENT = os.environ | {"LC_ALL": "C", "WSL_UTF8": "1"}


def catalogo():
    d = json.loads(next(p for p in (AQUI / "seguridad-catalogo.json", AQUI / "catalogo.json") if p.exists()).read_text(encoding="utf-8"))
    sirve = (lambda h: "winget" in h or "scoop" in h) if WIN else (lambda h: "linux" in h)
    return [c | {"h": [h for h in c["h"] if sirve(h)]} for c in d["categorias"]]


def lee():
    try:
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def pon(**k):
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    tmp = ESTADO.with_name(f".seguridad.{os.getpid()}")
    tmp.write_text(json.dumps(lee() | k, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, ESTADO)


def calla(*cmd, seg=180):
    """(código, texto) sin mostrar nada."""
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=seg, stdin=subprocess.DEVNULL, env=ENT,
                           **({"creationflags": 0x08000000} if WIN else {}))
        return r.returncode, r.stdout.decode("utf-8", "replace").replace("\0", "")
    except (OSError, subprocess.TimeoutExpired):
        return 127, ""


def corre(*cmd):
    print("\n  $ " + " ".join(cmd if len(cmd) < 14 else [*cmd[:12], f"… ({len(cmd) - 12} más)"]), flush=True)
    try:
        return subprocess.run(cmd).returncode
    except OSError as e:
        print(f"  No se pudo ejecutar {cmd[0]}: {e}")
        return 127


def pregunta(t):
    return input(f"  {t} [s/N] ").strip().lower() in ("s", "si", "sí")


def paquete(h):
    return (h.get("winget") or h["scoop"]) if WIN else h["linux"]


def scoop(*a):
    return ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", "scoop " + " ".join(a)]


def carpeta_scoop():
    return Path(os.environ.get("SCOOP") or Path.home() / "scoop")


def ruta_scoop():                              # recién instalado, Scoop aún no está en el PATH de este programa
    os.environ["PATH"] = str(carpeta_scoop() / "shims") + os.pathsep + os.environ["PATH"]


def ve_winget():
    """Lo instalado según winget. Tarda: se guarda y «estado» lee la copia."""
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "x.json"
        calla("winget.exe", "export", "-o", str(f), "--accept-source-agreements", "--disable-interactivity")
        try:
            l = [p["PackageIdentifier"] for s in json.loads(f.read_text(encoding="utf-8-sig"))["Sources"] for p in s["Packages"]]
        except (OSError, ValueError, KeyError):
            return lee().get("winget", [])
    pon(winget=l)
    return l


def instaladas(fresco=False):
    if not WIN:
        return set(calla("pacman", "-Qq")[1].split())
    hay = set(ve_winget() if fresco else lee().get("winget", []))
    d = carpeta_scoop() / "apps"
    return hay | {h["scoop"] for c in catalogo() for h in c["h"] if "scoop" in h and (d / h["scoop"].split("/")[1] / "current").exists()}


def blackarch():
    return bool(calla("pacman", "-Slq", "blackarch")[1])


def kali_viejo():
    try:
        return json.loads(KALI.read_text(encoding="utf-8")).get("propio") is True
    except (OSError, ValueError):
        return False


def estado():
    hay = instaladas()
    return {"categorias": [{"id": c["id"], "nombre": c["nombre"], "simbolo": c["simbolo"],
                            "h": [{"n": h["n"], "hay": paquete(h) in hay} for h in c["h"]]} for c in catalogo()],
            "propias": len(set(lee().get("propias", [])) & hay), "blackarch": WIN or blackarch(), "kali_viejo": kali_viejo()}


def terminal(*que):
    yo = [sys.executable, str(Path(__file__).resolve()), *que]
    if WIN:
        yo[0] = str(Path(sys.executable).with_name("python.exe"))
        subprocess.Popen(yo, creationflags=0x10)                 # consola propia
        return True
    for t, args in (("kitty", []), ("foot", []), ("konsole", ["-e"]), ("alacritty", ["-e"]), ("ghostty", ["-e"]), ("wezterm", ["start", "--"]),
                    ("gnome-terminal", ["--"]), ("xterm", ["-e"])):
        if shutil.which(t):
            subprocess.Popen([t, *args, *yo], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    print("No encontré una terminal. Ejecuta: python3 ~/.config/lalo-widgets/seguridad.py _instalar", file=sys.stderr)
    return False


# ---------- instalar ----------

def elegir():
    cs = catalogo()
    print(f"\n  HERRAMIENTAS DE SEGURIDAD (las que trae Kali)\n\n  Se instalan directo en {'Windows' if WIN else 'tu sistema, con pacman'}. Úsalas solo en equipos y redes tuyos o con permiso.\n")
    print(f"  1  Todas ({sum(len(c['h']) for c in cs)})")
    for i, c in enumerate(cs, 2):
        print(f"  {i:<2} {c['nombre']} ({len(c['h'])})")
    print("  0  Ahora no\n\n  Una por una: Ajustes → Seguridad.\n")
    r = input("  Opciones (varias con coma, por ejemplo 3,5): ").replace(" ", "").split(",")
    if "1" in r:
        return [h for c in cs for h in c["h"]]
    return [h for i, c in enumerate(cs, 2) if str(i) in r for h in c["h"]]


def por_partes(l, f):
    """Aplica f a la lista; si falla, la parte en dos hasta dar con las que estorban. Devuelve (bien, mal)."""
    if not l or f(l):
        return l, []
    if len(l) == 1:
        return [], l
    m = len(l) // 2
    a, b = por_partes(l[:m], f), por_partes(l[m:], f)
    return a[0] + b[0], a[1] + b[1]


def agregar_blackarch():
    print("\n  Las demás salen de BlackArch, un repositorio de seguridad para Arch hecho por su comunidad (no es de CachyOS ni de Arch).\n"
          "  Su instalador oficial agrega su llave y dos líneas al final de /etc/pacman.conf: tus paquetes de siempre siguen saliendo de CachyOS.")
    if not pregunta("¿Agregar BlackArch? (sudo te pedirá tu contraseña)"):
        return False
    try:
        b = urllib.request.urlopen(STRAP, timeout=40).read()
    except OSError as e:
        print(f"  No se pudo bajar: {e}")
        return False
    if hashlib.sha256(b).hexdigest() != STRAP_SHA:
        print("  El archivo bajado no es el esperado. No se ejecuta.")
        return False
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "strap.sh"
        f.write_bytes(b)
        corre("sudo", "sh", str(f))
    if not blackarch():
        print("  BlackArch no quedó agregado (mira el mensaje de arriba).")
        return False
    return True


def tamano(l):
    """(bytes por bajar, bytes que ocupa) contando dependencias."""
    baja = sum(int(x) for x in calla("pacman", "-Sp", "--needed", "--print-format", "%s", *l)[1].split() if x.isdigit())
    nombres = calla("pacman", "-Sp", "--needed", "--print-format", "%r/%n", *l)[1].split()
    ocupa, U = 0, {"B": 1, "KiB": 2**10, "MiB": 2**20, "GiB": 2**30}
    for x in calla("pacman", "-Si", *nombres)[1].splitlines() if nombres else []:
        if x.startswith("Installed Size"):
            n, u = x.split(":")[1].split()
            ocupa += float(n) * U.get(u, 1)
    return baja, int(ocupa), len(nombres)


def instalar_linux(hs):
    if any(h.get("ba") for h in hs) and not blackarch() and not agregar_blackarch():
        hs = [h for h in hs if not h.get("ba")]
        print(f"  Sin BlackArch quedan {len(hs)}.")
    if not hs:
        return [], []
    print("\n  Arch y CachyOS piden tener el sistema al día antes de instalar programas nuevos.")
    if not pregunta("¿Actualizar el sistema ahora? (sin esto no se instala nada)") or corre("sudo", "pacman", "-Syu"):
        print("  No se instaló ninguna herramienta.")
        return [], []
    hay = set(calla("pacman", "-Slq")[1].split())
    l = sorted({h["linux"] for h in hs})
    no = [p for p in l if p not in hay]
    print("\n  Revisando dependencias…", flush=True)
    l, rotas = por_partes([p for p in l if p in hay], lambda x: calla("pacman", "-Sp", *x)[0] == 0)
    if not l:
        return [], no + rotas
    baja, ocupa, n = tamano(l)
    libre = min(shutil.disk_usage(p).free for p in ("/usr", "/var"))
    print(f"\n  {len(l)} herramientas ({n} paquetes con lo que necesitan): baja {baja / 1e9:.1f} GB y ocupa {ocupa / 1e9:.1f} GB. Libres: {libre / 1e9:.0f} GB.")
    if libre < baja + ocupa + 5e9:
        print("  No cabe dejando 5 GB libres. Elige menos en Ajustes → Seguridad. No se instaló ninguna.")
        return [], []
    if not pregunta("¿Instalar? (sudo te pedirá tu contraseña)"):
        return [], []
    bien, mal = [], []
    for i in range(0, len(l), 60):           # por tandas: si se corta, lo ya instalado se queda
        if corre("sudo", "-v"):
            print("  Sin la contraseña no se puede seguir.")
            break
        # --noconfirm: ya se confirmó arriba; ante un conflicto con algo tuyo, pacman responde «no» y esa se deja fuera
        a, b = por_partes(l[i:i + 60], lambda x: corre("sudo", "pacman", "-S", "--needed", "--noconfirm", *x) == 0)
        bien, mal = bien + a, mal + b
    return bien, no + rotas + mal


def preparar_scoop():
    ps = lambda c: corre("powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", c) == 0
    if not (carpeta_scoop() / "shims").exists():
        print("\n  Algunas no están en winget y salen de Scoop, un instalador que las pone en tu carpeta, sin administrador.")
        if not pregunta("¿Instalar Scoop?") or not ps("$f = Join-Path $env:TEMP 'scoop.ps1'; irm get.scoop.sh -OutFile $f; & $f" + (" -RunAsAdmin" if __import__("ctypes").windll.shell32.IsUserAnAdmin() else "")):
            return False
    ruta_scoop()
    if not (carpeta_scoop() / "buckets/extras").exists():
        ps("if (-not (Get-Command git -ErrorAction SilentlyContinue)) { scoop install git }; scoop bucket add extras")
    return (carpeta_scoop() / "buckets/extras").exists()


def instalar_windows(hs):
    w, s = [h["winget"] for h in hs if "winget" in h], [h["scoop"] for h in hs if "scoop" in h]
    print(f"\n  {len(w) + len(s)} herramientas. Libres: {shutil.disk_usage(Path.home()).free / 1e9:.0f} GB. Algunas piden permiso de administrador.\n"
          "  Defender puede marcar varias como «herramienta de ataque» y borrarlas: no se desactiva ni se le ponen excepciones.")
    if not pregunta("¿Instalar y aceptar sus licencias?"):
        return [], []
    bien, mal = [], []
    if w and calla("winget.exe", "--version")[0]:
        print("  Falta winget: instala «Instalador de aplicación» desde Microsoft Store.")
        mal, w = mal + w, []
    for x in w:
        corre("winget.exe", "install", "--id", x, "-e", "--source", "winget", "--accept-source-agreements", "--accept-package-agreements", "--disable-interactivity")
    if s and preparar_scoop():
        for x in s:
            corre(*scoop("install", x))
    hay = instaladas(fresco=True)
    for x in w + s:
        (bien if x in hay else mal).append(x)
    return bien, mal


def instalar(pedido=""):
    antes = instaladas(fresco=WIN)
    if pedido:
        ns = set(pedido.split(","))
        hs = [h for c in catalogo() for h in c["h"] if h["n"] in ns]
    else:
        hs = elegir()
    hs = [h for h in hs if paquete(h) not in antes]
    if not hs:
        print("  Nada que instalar: no se cambió nada.")
        return 0
    bien, mal = [], []
    try:
        bien, mal = (instalar_windows if WIN else instalar_linux)(hs)
    finally:                                   # también si se cierra a la mitad
        nuevas = {paquete(h) for h in hs} & (instaladas(fresco=WIN) - antes)
        pon(propias=sorted(set(lee().get("propias", [])) | nuevas))
    print(f"\n  Instaladas: {len(bien)}." + (f"\n  No se pudieron ({len(mal)}): {', '.join(mal)}" if mal else ""))
    if bien:
        print("  Se abren desde una terminal con su nombre (o desde el menú de apps las que tienen ventana).")
    return 1 if mal and not bien else 0


def quitar():
    l = sorted(set(lee().get("propias", [])) & instaladas(fresco=WIN))
    if not l:
        print("  No hay herramientas instaladas desde aquí.")
        return 0
    print(f"\n  {', '.join(l)}\n")
    if not pregunta(f"¿Quitar estas {len(l)}? (las que ya tenías antes no se tocan)"):
        print("  No se cambió nada.")
        return 0
    if WIN:
        ruta_scoop()
        for x in l:
            if "/" in x:
                corre(*scoop("uninstall", x.split("/")[1]))
            else:
                corre("winget.exe", "uninstall", "--id", x, "-e", "--silent", "--disable-interactivity")
    else:
        corre("sudo", "pacman", "-Rs", *l)
    quedan = set(l) & instaladas(fresco=WIN)
    if WIN and quedan:                         # algunos (Nmap) abren su propia ventana y winget no la espera
        input("\n  Si se abrió la ventana de un desinstalador, termínala y presiona Enter ")
        quedan &= instaladas(fresco=True)
    pon(propias=sorted(quedan))
    print(f"\n  Quitadas: {len(l) - len(quedan)}." + (f" Siguen: {', '.join(sorted(quedan))}" if quedan else ""))
    return 0


def quitar_kali():
    if not kali_viejo() or not pregunta("¿Quitar el Kali aparte (contenedor o WSL) con todo lo que hayas guardado dentro?"):
        print("  No se cambió nada.")
        return 0
    corre(*(["wsl.exe", "--unregister", "kali-linux"] if WIN else ["distrobox", "rm", "--force", "lalo-kali"]))
    sigue = "kali-linux" in calla("wsl.exe", "-l", "-q")[1].split() if WIN else calla("podman", "container", "exists", "lalo-kali")[0] == 0
    if sigue:
        print("  No se pudo quitar.")
        return 1
    KALI.unlink()
    print("  Quitado." + ("" if WIN else " Tu carpeta sigue en ~/.local/share/lalo-widgets/kali"))
    return 0


def main(a):
    que, resto = (a[0] if a else ""), a[1:]
    if que == "estado":
        print(json.dumps(estado(), ensure_ascii=False))
        return 0
    if que == "ofrecer":
        if lee().get("ofrecido"):
            return 0
        pon(ofrecido=True)
        return 0 if terminal("_instalar") else 1
    if que in ("instalar", "quitar", "quitar-kali"):
        return 0 if terminal("_" + que, *resto) else 1
    if que in ("_instalar", "_quitar", "_quitar-kali"):
        r = 1
        try:
            r = {"_instalar": instalar, "_quitar": quitar, "_quitar-kali": quitar_kali}[que](*resto)
        except (KeyboardInterrupt, EOFError):
            print("\n  Detenido.")
        try:
            input("\n  Enter para cerrar ")
        except (KeyboardInterrupt, EOFError):
            pass
        return r
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
