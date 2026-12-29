#!/usr/bin/env python3
"""Kali Linux con sus herramientas de seguridad, aparte de tu sistema (Linux y Windows; en Android es la sección Kali de la Capa).

  kali.py estado      un JSON: instalado, espacio libre, qué falta
  kali.py ofrecer     abre el instalador una sola vez (después de actualizar); si ya se ofreció, nada
  kali.py instalar    abre el instalador en una terminal
  kali.py abrir       abre Kali en una terminal
  kali.py quitar      lo quita (pregunta antes)

Linux: un contenedor de Distrobox con Podman sin root (nombre lalo-kali). Windows: Kali en WSL 2. Las herramientas vienen de los
repositorios de Kali, nada se mezcla con pacman ni con Windows, y quitarlo borra todo junto. Nunca usa sudo por su cuenta: muestra el
comando y pregunta. El estado queda en ~/.config/lalo-widgets/kali.json."""
import base64
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WIN = sys.platform == "win32"
LW = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lalo-widgets"
ESTADO = LW / "kali.json"
DATOS = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "lalo-widgets"
CASA = DATOS / "kali"
IMAGEN = "docker.io/kalilinux/kali-rolling:latest"
NOMBRE = "kali-linux" if WIN else "lalo-kali"
# clave: (metapaquete de Kali, nombre, GB libres que se piden). tamaños que reporta apt el 29 dic 2026; se pide lo instalado + la descarga
TAMANOS = {"todo": ("kali-linux-everything", "Todas las herramientas de Kali (baja 14 GB, ocupa 42)", 60),
           "grande": ("kali-linux-large", "La selección grande (baja 6 GB, ocupa 22)", 32),
           "base": ("kali-linux-default", "Las que trae Kali de fábrica (baja 3 GB, ocupa 12)", 18)}
APT = ("export DEBIAN_FRONTEND=noninteractive; O='-y -o Dpkg::Options::=--force-confold -o Acquire::Retries=5'; "
       "apt-get update && { apt-get $O install PAQUETE || { dpkg --configure -a; apt-get $O -f install; apt-get $O install PAQUETE; }; }; r=$?; apt-get clean; exit $r")


def lee():
    try:
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def pon(**k):
    d = lee() | k
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    tmp = ESTADO.with_name(f".kali.{os.getpid()}")
    tmp.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, ESTADO)
    return d


def calla(*cmd):
    """(código, texto) sin mostrar nada."""
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=60, stdin=subprocess.DEVNULL, env=os.environ | {"WSL_UTF8": "1"},
                           **({"creationflags": 0x08000000} if WIN else {}))
        return r.returncode, r.stdout.decode("utf-8", "replace").replace("\0", "")
    except (OSError, subprocess.TimeoutExpired):
        return 127, ""


def corre(*cmd):
    try:
        return subprocess.run(cmd, env=os.environ | {"WSL_UTF8": "1"}).returncode
    except OSError as e:
        print(f"  No se pudo ejecutar {cmd[0]}: {e}")
        return 127


def existe():
    """¿Está el contenedor (o la distribución de WSL)?"""
    if WIN:
        return NOMBRE in calla("wsl.exe", "-l", "-q")[1].split()
    return calla("podman", "container", "exists", NOMBRE)[0] == 0


def libre():
    p = Path(os.environ.get("SystemDrive", "C:") + "\\") if WIN else DATOS
    while not p.exists():
        p = p.parent
    return shutil.disk_usage(p).free // 10**9


def faltan():
    return [] if WIN else [x for x in ("podman", "distrobox") if not shutil.which(x)]


def estado():
    d = lee()
    hay = existe()
    return {"instalado": hay and d.get("listo") is True, "a_medias": bool(d.get("propio") and d.get("tamano") and not d.get("listo")),
            "tamano": d.get("tamano", ""), "libre": libre(), "faltan": faltan()}


def encendido():
    """Hora (epoch) en que arrancó el equipo."""
    if WIN:
        import ctypes
        f = ctypes.windll.kernel32.GetTickCount64
        f.restype = ctypes.c_ulonglong
        return time.time() - f() / 1000
    return time.time() - float(Path("/proc/uptime").read_text().split()[0])


# ---------- terminal ----------

def terminal(que):
    yo = [sys.executable, str(Path(__file__).resolve()), que]
    if WIN:
        yo[0] = str(Path(sys.executable).with_name("python.exe"))
        subprocess.Popen(yo, creationflags=0x10)                 # consola propia
        return True
    for t, args in (("kitty", []), ("foot", []), ("konsole", ["-e"]), ("alacritty", ["-e"]), ("ghostty", ["-e"]), ("wezterm", ["start", "--"]),
                    ("gnome-terminal", ["--"]), ("xterm", ["-e"])):
        if shutil.which(t):
            subprocess.Popen([t, *args, *yo], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
    print("No encontré una terminal. Ejecuta: python3 ~/.config/lalo-widgets/kali.py _instalar", file=sys.stderr)
    return False


def pregunta(t):
    return input(f"  {t} [s/N] ").strip().lower() in ("s", "si", "sí")


# ---------- instalar ----------

def elegir():
    n = libre()
    print(f"\n  KALI LINUX · herramientas de seguridad\n\n  Se instala aparte: no cambia tu sistema y se quita completo cuando quieras.\n  Espacio libre: {n} GB\n")
    claves = list(TAMANOS)
    for i, k in enumerate(claves, 1):
        _, nombre, pide = TAMANOS[k]
        print(f"  {i}  {nombre}" + (f"   (necesita {pide} GB libres: no cabe)" if n < pide else ""))
    print("  0  Ahora no\n\n  Úsalas solo en equipos y redes tuyos o con permiso por escrito.\n")
    r = input("  Opción: ").strip()
    if r not in ("1", "2", "3"):
        return None
    k = claves[int(r) - 1]
    if n < TAMANOS[k][2]:
        print(f"  Faltan {TAMANOS[k][2] - n} GB libres. No se cambió nada.")
        return None
    return k


def preparar_linux():
    f = faltan()
    if f:
        cmd = ["sudo", "pacman", "-S", "--needed", *f]
        print(f"\n  Faltan programas:  {' '.join(cmd)}")
        if not pregunta("¿Ejecutarlo ahora? (sudo te pedirá tu contraseña)") or corre(*cmd) or faltan():
            print("  Sin ellos no se puede seguir.")
            return False
    usuario = os.environ.get("USER") or Path.home().name
    try:
        ok = all(any(x.split(":")[0] in (usuario, str(os.getuid())) for x in Path(p).read_text().splitlines()) for p in ("/etc/subuid", "/etc/subgid"))
    except OSError:
        ok = False
    if not ok:
        cmd = ["sudo", "usermod", "--add-subuids", "100000-165535", "--add-subgids", "100000-165535", usuario]
        print(f"\n  Podman sin root necesita esto una vez:  {' '.join(cmd)}")
        if not pregunta("¿Ejecutarlo ahora? (sudo te pedirá tu contraseña)") or corre(*cmd):
            return False
        corre("podman", "system", "migrate")
    if not existe():
        CASA.mkdir(parents=True, exist_ok=True)
        print("\n  Creando Kali…")
        if corre("distrobox", "create", "--yes", "--name", NOMBRE, "--image", IMAGEN, "--home", str(CASA)):
            return False
        pon(propio=True, listo=False)
    return True


def preparar_windows():
    if existe():
        if not lee().get("propio") and not pregunta("Ya tienes Kali en WSL. ¿Agregarle las herramientas a ese?"):
            return False
        return True
    pon(propio=True, listo=False)
    if calla("wsl.exe", "--version")[0]:                 # falta WSL: solo esto lleva administrador
        print("\n  Windows va a pedir permiso de administrador para activar WSL…")
        if corre("powershell.exe", "-NoProfile", "-Command",
                 "try { $p = Start-Process wsl.exe -ArgumentList '--install','--no-distribution' -Verb RunAs -Wait -PassThru; exit $p.ExitCode } catch { exit 1 }"):
            print("  WSL no se activó (¿dijiste que no al permiso?). No se instaló nada.")
            return False
    print("\n  Instalando Kali en WSL…")
    corre("wsl.exe", "--install", "-d", NOMBRE, "--no-launch")      # con tu usuario, no con el de administrador
    if existe():
        return True
    if lee().get("retomado"):
        print("  WSL sigue sin funcionar. Revisa que la virtualización (VT-x o SVM) esté encendida en el BIOS y mira el mensaje de arriba.")
        return False
    pon(reiniciar=int(time.time()))
    print("  Si arriba no hay otro error: reinicia Windows para terminar de activar WSL. Al volver, esta ventana se abre sola y continúa.")
    return False


def dentro(guion):
    # En base64: wsl.exe pasa la orden por otro shell, que se comería los $
    guion = f"echo {base64.b64encode(guion.encode()).decode()} | base64 -d > /tmp/lalo-kali.sh; sh /tmp/lalo-kali.sh"
    if WIN:
        return corre("wsl.exe", "-d", NOMBRE, "-u", "root", "-e", "sh", "-c", guion)
    return corre("distrobox", "enter", NOMBRE, "--", "sudo", "sh", "-c", guion)


def instalar():
    d = lee()
    k = d.get("tamano") if d.get("propio") and not d.get("listo") else None
    if k and not pregunta(f"Quedó a medias: {TAMANOS[k][1]}. ¿Continuar?"):
        k = None
    k = k or elegir()
    if not k:
        print("  No se cambió nada. Cuando quieras: Ajustes → Kali.")
        return 0
    pon(tamano=k)
    if not (preparar_windows() if WIN else preparar_linux()):
        return 1
    print("\n  Bajando e instalando las herramientas. Tarda bastante: puedes seguir usando el equipo.\n  Si se corta, vuelve a abrirlo desde Ajustes → Kali y continúa donde iba.\n")
    pon(listo=False, reiniciar=0)
    paquete = os.environ.get("LALO_KALI_PRUEBA") or TAMANOS[k][0]
    if dentro(APT.replace("PAQUETE", paquete)) or dentro(f"dpkg-query -W -f '${{db:Status-Status}}' {paquete} | grep -qx installed"):
        print("\n  No terminó. Revisa la conexión y el espacio, y vuelve a intentar desde Ajustes → Kali: continúa donde iba.")
        return 1
    pon(listo=True)
    print("\n  Listo. Ábrelo desde Ajustes → Kali.")
    return 0


def abrir():
    if not existe():
        print("  Kali no está instalado: Ajustes → Kali.")
        return 1
    return corre("wsl.exe", "-d", NOMBRE, "--cd", "~") if WIN else corre("distrobox", "enter", NOMBRE)


def quitar():
    d = lee()
    if not existe():
        print("  Kali no está instalado.")
        return 0
    if not d.get("propio"):
        print("  Ese Kali ya lo tenías antes: no lo toco. Para quitarlo tú:  wsl --unregister kali-linux")
        return 1
    if not pregunta("¿Quitar Kali con todas sus herramientas y lo que hayas guardado dentro?"):
        print("  No se cambió nada.")
        return 0
    if corre(*(["wsl.exe", "--unregister", NOMBRE] if WIN else ["distrobox", "rm", "--force", NOMBRE])) or existe():
        print("  No se pudo quitar.")
        return 1
    if not WIN:
        calla("podman", "rmi", IMAGEN)
        print(f"  Tu carpeta de Kali sigue en {CASA}")
        if CASA.exists() and pregunta("¿Borrarla también?"):
            shutil.rmtree(CASA, ignore_errors=True)
    pon(listo=False, propio=False, tamano="", reiniciar=0, retomado=False)
    print("  Quitado.")
    return 0


def main(a):
    que = a[0] if a else ""
    if que == "estado":
        print(json.dumps(estado(), ensure_ascii=False))
        return 0
    if que == "ofrecer":
        d = lee()
        sigue = d.get("reiniciar", 0) and encendido() > d["reiniciar"]          # Windows ya se reinició
        if d.get("ofrecido") and not sigue:
            return 0
        pon(ofrecido=True, reiniciar=0, **({"retomado": True} if sigue else {}))
        return 0 if terminal("_instalar") else 1
    if que in ("instalar", "abrir", "quitar"):
        return 0 if terminal("_" + que) else 1
    if que in ("_instalar", "_abrir", "_quitar"):
        r = 1
        try:
            r = {"_instalar": instalar, "_abrir": abrir, "_quitar": quitar}[que]()
        except (KeyboardInterrupt, EOFError):
            print("\n  Detenido.")
        if que != "_abrir" or r:
            try:
                input("\n  Enter para cerrar ")
            except (KeyboardInterrupt, EOFError):
                pass
        return r
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
