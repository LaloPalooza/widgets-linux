#!/usr/bin/env python3
"""Instalador de la colección de widgets de Lalo (CachyOS + Hyprland + end-4 / illogical-impulse).

Uso:  python3 instalar.py            menú interactivo
      python3 instalar.py --simular  igual, pero no escribe nada

Reglas: comprueba que TODOS los parches aplican antes de escribir (si uno falla, no cambia nada), respalda todo lo
que toca, pregunta antes de sobrescribir o borrar (por defecto "No"), no usa sudo por su cuenta (muestra el comando y
solo lo ejecuta si se lo pides; la contraseña la escribes tú) y no cierra ningún programa.
Los widgets de escritorio (*DesktopWidget.qml) no se instalan.
"""
import argparse
import difflib
import fnmatch
import hashlib
import json
import re
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.dont_write_bytecode = True       # no dejar __pycache__ junto al instalador
import parches  # noqa: E402

NUMERO = int((AQUI / "NUMERO").read_text()) if (AQUI / "NUMERO").exists() else 0      # hora en que se empaquetó: siempre sube
VERSION = (AQUI / "VERSION").read_text().strip() if (AQUI / "VERSION").exists() else "desarrollo"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
LW = "lalo-widgets"
ESTADO = CONFIG / LW / "instalado.json"
RESPALDOS = CONFIG / LW / "respaldos"
QS = "quickshell/ii/modules/ii"
FONDOS = "quickshell/lalo-fondos"        # app aparte: qs -c lalo-fondos
APPS = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "applications"
LANZADOR_FONDOS = APPS / "lalo-fondos-app.desktop"
LANZADOR_POZOL = APPS / "lalo-pozolphone.desktop"
LANZADOR_MUSICA = APPS / "lalo-musica.desktop"
VENV_MUSICA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "lalo-widgets/musica/venv"

NOMBRES = {
    "ventanas": "Ventanas (modo clásico/desplazable, Super+Ctrl+Alt+V)",
    "apariencia": "Apariencia común + Ajustes (transparencia, popups líquidos, desenfoque)",
    "sistema": "Barra de sistema (esquina inferior izquierda)",
    "multimedia": "Menú multimedia (sustituye MediaControls)",
    "ecualizador": "Ecualizador + compresor + analizador RTA",
    "terminal": "Terminal (pestaña de la barra izquierda; reemplaza la IA o va junto a Noticias)",
    "noticias": "Noticias de espectáculos y belleza (reemplaza la pestaña de IA de la barra izquierda)",
    "fotos": "Fotos: gestor (local, Google Drive, Google Fotos) y widget en el escritorio",
    "ola": "Ola pegada a la barra que se mueve con el audio",
    "tareas": "Administrador de tareas (pestaña de la barra izquierda: procesos e inicio)",
    "menu": "Menú de apps estilo Windows 11 (Super+Z o botón en la barra, centrado)",
    "botones": "Botones de ventana: minimizar, maximizar y cerrar (plugin hyprbars)",
    "rosa": "Tema rosa: los colores siguen al fondo, siempre en tonos rosas o lilas",
    "fondos": "Fondos animados (videos y shaders; se pausan cuando las ventanas tapan el escritorio)",
    "actualizador": "Actualizador: actualiza el sistema cada 15 días; una IA local revisa conflictos (icono en la barra)",
    "asistente": "Luna: asistente de voz local («Oye Luna», Ollama, búsqueda web; pensado para la ZBook)",
    "pozolphone": "PozolPhone: el celular en la laptop (KDE Connect): globo en la barra, portapapeles, SMS, monitor en el celular",
    "spotify": "Spotify en la barra + app «Música» (busca en Spotify, YouTube Music, YouTube y SoundCloud; video oficial detrás)",
    "mascota": "Mascota (arañita o ajolote) que cuelga de la barra (foco, pendientes, recordatorios, rachas y orden de Descargas)",
    "lateral": "Dock de la derecha: anillos y herramientas que tú eliges y ordenas (memoria, volumen, foco, música…)",
    "iconos": "Iconos Papirus con carpetas rosas",
    "chrome": "Google Chrome optimizado (Wayland + video por hardware) como navegador predeterminado",
}
ICONOS = "Papirus-Light"
ORDEN = list(parches.MODULOS)
# Modos: cada uno recomienda sus módulos (se puede instalar cualquiera en los dos) y cambia el comportamiento:
#   normal     → desenfoque en vivo de Hyprland, refrescos rápidos (equipos con buena GPU, p. ej. la ZBook)
#   optimizado → vidrio prerenderizado, refrescos más bajos (laptops modestas, p. ej. la ASUS)
MODOS = {
    "normal": ["ventanas", "apariencia", "sistema", "multimedia", "ecualizador", "terminal", "fotos", "ola", "tareas",
               "menu", "fondos", "asistente", "spotify", "pozolphone", "mascota", "lateral"],
    "optimizado": ["ventanas", "apariencia", "sistema", "multimedia", "noticias", "fotos", "ola", "tareas", "menu",
                   "botones", "rosa", "fondos", "actualizador", "spotify", "pozolphone", "mascota", "lateral", "iconos", "chrome"],
}
MODO = CONFIG / LW / "modo"


def _disponible(m):
    origenes = [src for src, _ in COPIAS.get(m, [])]
    # ojo: AQUI.glob() da un generador, que cuenta como verdadero aunque no encuentre nada
    return not origenes or any(next(AQUI.glob(src), None) is not None if "*" in src else (AQUI / src).exists()
                               for src in origenes)


def leer_modo():
    try:
        m = MODO.read_text().strip()
    except OSError:
        return ""
    return m if m in MODOS else ""
NECESITA_APARIENCIA = {"sistema", "multimedia", "ecualizador", "terminal", "noticias", "fotos", "ola", "tareas", "actualizador", "asistente", "pozolphone", "spotify", "mascota", "lateral"}
# El menú de apps lleva su propia copia de comun/ (vidrio y colores): se puede instalar solo, sin cambiar la apariencia
# Dependencias: todo lo de NECESITA_APARIENCIA usa comun/; Tareas además usa las vistas de Sistema (Rendimiento)
DEPENDE = {m: {"apariencia"} for m in NECESITA_APARIENCIA} | {"tareas": {"apariencia", "sistema"},
                                                                 "pozolphone": {"apariencia", "sistema"},
                                                                 "lateral": {"apariencia", "sistema"}}

# (origen en el paquete, destino relativo a ~/.config). Un origen con * copia todos los que coincidan.
ACTUALIZADOR = ["actualizador.py", "lalo-actualizador@.service", "lalo-actualizador.timer", "50-lalo-actualizador.rules",
                "instalar-sistema.sh", "quitar-sistema.sh"]
COPIAS = {
    "ventanas": [("ventanas/ventanas.sh", f"{LW}/ventanas.sh"),
                 ("ventanas/lalo-ventanas.lua", "hypr/custom/lalo-ventanas.lua")],
    "apariencia": [("comun/*.qml", f"{QS}/lalo/"), ("comun/desenfoque.py", f"{LW}/desenfoque.py"),
                   ("comun/rendimiento.py", f"{LW}/rendimiento.py"), ("ajustes/qml/*.qml", f"{QS}/ajustes/"),
                   ("novedades/novedades.py", f"{LW}/novedades.py"), ("seguridad/seguridad.py", f"{LW}/seguridad.py"),
                   ("seguridad/catalogo.json", f"{LW}/seguridad-catalogo.json")],
    "sistema": [("sistema/qml/*.qml", f"{QS}/sistema/"), ("sistema/sistema.py", f"{LW}/sistema.py")],
    "multimedia": [("multimedia/qml/*.qml", f"{QS}/multimedia/"), ("multimedia/lyrics.py", f"{LW}/lyrics.py")],
    "ecualizador": [("ecualizador/qml/*.qml", f"{QS}/ecualizador/"), ("ecualizador/eq.py", f"{LW}/eq.py"),
                    ("ecualizador/rta.py", f"{LW}/rta.py"), ("ecualizador/lalo-eq.service", "systemd/user/lalo-eq.service")],
    "terminal": [("terminal/qml/*.qml", f"{QS}/terminal/"), ("terminal/term.py", f"{LW}/term.py")],
    "noticias": [("noticias/qml/*.qml", f"{QS}/noticias/"), ("noticias/noticias.py", f"{LW}/noticias.py")],
    "fotos": [("fotos/qml/*.qml", f"{QS}/fotos/"), ("fotos/fotos.py", f"{LW}/fotos.py")],
    "ola": [("ola/qml/*.qml", f"{QS}/ola/"), ("ola/qml/*.qsb", f"{QS}/ola/"), ("ola/ola-cava.conf", f"{LW}/ola-cava.conf"),
            ("ola/ola-cava-normal.conf", f"{LW}/ola-cava-normal.conf")],
    "tareas": [("tareas/qml/*.qml", f"{QS}/tareas/"), ("tareas/tareas.py", f"{LW}/tareas.py")],
    "menu": [("menu/qml/*.qml", f"{QS}/menu/"), ("comun/*.qml", f"{QS}/lalo/"), ("comun/desenfoque.py", f"{LW}/desenfoque.py"),
             ("botones/ventana.sh", f"{LW}/ventana.sh")],
    "rosa": [("rosa/rosa.py", f"{LW}/rosa.py")],
    "chrome": [("chrome/chrome-flags.conf", "chrome-flags.conf")],
    "fondos": [("fondos-app/shell.qml", f"{FONDOS}/shell.qml"), ("fondos-app/fondos.py", f"{FONDOS}/fondos.py"),
               ("fondos-app/abrir.sh", f"{FONDOS}/abrir.sh"), ("fondos-app/paleta.py", f"{FONDOS}/paleta.py"),
               ("fondos-app/Abanico.qml", f"{FONDOS}/Abanico.qml"), ("fondos-app/AjustesFondos.qml", f"{FONDOS}/AjustesFondos.qml"),
               ("fondos-app/ShaderFondo.qml", f"{FONDOS}/ShaderFondo.qml"), ("fondos-app/shaders/*", f"{FONDOS}/shaders/")],
    "actualizador": [("actualizador/qml/*.qml", f"{QS}/actualizador/")]
                    + [(f"actualizador/{a}", f"{LW}/actualizador/{a}") for a in ACTUALIZADOR],
    "asistente": [("asistente/qml/*.qml", f"{QS}/asistente/"), ("asistente/luna.py", f"{LW}/luna.py"),
                  ("asistente/lalo-luna.service", "systemd/user/lalo-luna.service"),
                  ("asistente/lalo-searxng.service", "systemd/user/lalo-searxng.service"),
                  ("asistente/buscador.sh", f"{LW}/asistente/buscador.sh"),
                  ("asistente/preparar.sh", f"{LW}/asistente/preparar.sh"),
                  ("asistente/energia.sh", f"{LW}/asistente/energia.sh"),
                  ("asistente/entrenar-voz.sh", f"{LW}/asistente/entrenar-voz.sh"),
                  ("asistente/voz/marlene/*", f"{LW}/asistente/marlene/")],
    "botones": [("botones/lalo-botones.lua", "hypr/custom/lalo-botones.lua"), ("botones/ventana.sh", f"{LW}/ventana.sh")],
    "pozolphone": [("pozolphone/qml/*.qml", f"{QS}/pozolphone/"), ("pozolphone/app/shell.qml", "quickshell/pozolphone/shell.qml"),
                   ("pozolphone/pozolphone.py", f"{LW}/pozolphone/pozolphone.py"),
                   ("pozolphone/abrir.sh", f"{LW}/pozolphone/abrir.sh"),
                   ("pozolphone/panel*", f"{LW}/pozolphone/"),
                   ("pozolphone/lalo-pozolphone.service", "systemd/user/lalo-pozolphone.service")],
    "mascota": [("mascota/qml/*.qml", f"{QS}/mascota/"), ("mascota/mascota.py", f"{LW}/mascota.py"),
                ("mascota/mascota_vida.py", f"{LW}/mascota_vida.py"), ("mascota/compartido/mascota-catalogo.json", f"{LW}/mascota-catalogo.json")],
    "lateral": [("lateral/qml/*.qml", f"{QS}/lateral/")],
    "spotify": [("spotify/qml/*.qml", f"{QS}/spotify/"), ("spotify/spotify.py", f"{LW}/spotify.py"),
                ("spotify/LEEME-spotify.html", f"{LW}/spotify-LEEME.html"),
                ("spotify/app/shell.qml", "quickshell/lalo-musica/shell.qml"), ("spotify/musica.py", f"{LW}/musica.py"),
                ("spotify/abrir-musica.sh", f"{LW}/abrir-musica.sh"), ("multimedia/lyrics.py", f"{LW}/musica-letras.py")],
}
# Archivos que genera la colección al usarse (se ofrecen borrar al quitar el módulo)
# Venían en versiones anteriores de la colección y ya no
RETIRADOS = [f"{LW}/kali.py", f"{QS}/ajustes/KaliSeccion.qml"]
GENERADOS = {"ecualizador": ["pipewire/lalo-eq.conf", f"{LW}/eq.json", f"{LW}/rta.json"],
             "terminal": [f"{LW}/tmux.conf"],
             "sistema": [f"{LW}/apps.json", f"{LW}/sistema.json"],
             "apariencia": [f"{LW}/cristal.json", f"{LW}/seguridad.json", f"{LW}/kali.json"],
             "ventanas": [f"{LW}/ventanas"],
             "fotos": [f"{LW}/fotos.json", f"{LW}/fotos-escritorio.json"],
             "ola": [f"{LW}/ola.json"],
             "tareas": [f"{LW}/tareas-apagados.json"],
             "fondos": [f"{LW}/fondo-animado.json"],
             "pozolphone": [f"{LW}/pozolphone.json"],
             "spotify": [f"{LW}/spotify.json", f"{LW}/musica.json"],
             "mascota": [f"{LW}/mascota.json"],
             "lateral": [f"{LW}/lateral.json"]}

# Paquetes y módulos del kernel: (cómo comprobar, comando para fish, para qué)
SUDO = {
    "multimedia": [("pkg", "cava", "sudo pacman -S --needed cava", "espectro del menú multimedia")],
    "ecualizador": [("pkg", "swh-plugins", "sudo pacman -S --needed swh-plugins", "compresor del ecualizador (sin él, el EQ funciona igual)")],
    "terminal": [("pkg", "tmux", "sudo pacman -S --needed tmux", "motor de la terminal")],
    "botones": [("pkg", "cmake", "sudo pacman -S --needed cmake meson cpio pkgconf git gcc", "compilar el plugin hyprbars"),
                ("hyprbars", "hyprbars", "hyprpm update; and hyprpm add https://github.com/hyprwm/hyprland-plugins; and hyprpm enable hyprbars",
                 "plugin de barras de título (hyprpm pide la contraseña)")],
    "iconos": [("pkg", "papirus-icon-theme", "sudo pacman -S --needed papirus-icon-theme", "tema de iconos Papirus"),
               ("pkg", "papirus-folders", "paru -S --needed papirus-folders", "herramienta para teñir las carpetas (AUR)"),
               ("carpetas", "pink", f"papirus-folders -C pink --theme {ICONOS}", "carpetas rosas (pide la contraseña)")],
    "chrome": [("pkg", "intel-media-driver", "sudo pacman -S --needed intel-media-driver libva-utils",
                "video por hardware en la Intel HD 520"),
               ("pkg", "google-chrome", "paru -S --needed google-chrome", "Google Chrome (AUR; paru pide la contraseña)"),
               ("navegador", "google-chrome.desktop", "xdg-settings set default-web-browser google-chrome.desktop",
                "Chrome como navegador predeterminado (sin sudo)")],
    "fondos": [("pkg", "qt6-multimedia-ffmpeg", "sudo pacman -S --needed qt6-multimedia-ffmpeg ffmpeg",
                "reproducir los fondos de video")],
    "actualizador": [("servicio", "actualizador.py", f"sudo sh ~/.config/{LW}/actualizador/instalar-sistema.sh",
                      "servicio del sistema + Ollama y la IA (~1 GB); también al actualizar el módulo")],
    "asistente": [("pkg", "ollama-cuda", "sudo pacman -S --needed ollama-cuda", "IA local de Luna (usa la Quadro T1000)"),
                  ("unidad", "ollama", "sudo systemctl enable --now ollama", "encender Ollama al iniciar"),
                  ("pkg", "cmake", "sudo pacman -S --needed cmake ninja gcc git", "entrenar la voz de Luna (una sola vez)")],
    "pozolphone": [("pkg", "kdeconnect", "sudo pacman -S --needed kdeconnect sshfs wl-clipboard qrencode",
                    "KDE Connect (habla con el celular), fotos y archivos del celular, portapapeles, código QR"),
                   ("pkg", "scrcpy", "sudo pacman -S --needed scrcpy android-tools", "pantalla del celular en la laptop"),
                   ("pkg", "wayvnc", "sudo pacman -S --needed wayvnc", "el celular como segunda pantalla"),
                   ("ufw", "pozolphone", "sudo ufw allow 1714:1764/udp; and sudo ufw allow 1714:1764/tcp; and "
                    "sudo ufw allow 8766/tcp; and sudo ufw allow 5901/tcp",
                    "firewall: KDE Connect, página Panel y segunda pantalla (solo si ufw está activo)")],
    "spotify": [("pkg", "playerctl", "sudo pacman -S --needed playerctl", "reproducir sin Premium y saltar en la fila"),
                ("pkg", "mpv", "sudo pacman -S --needed mpv mpv-mpris", "app Música: sonar YouTube Music, YouTube y SoundCloud"),
                ("pkg", "deno", "sudo pacman -S --needed deno", "app Música: YouTube exige deno para dar el audio y el video"),
                ("pkg", "qt6-multimedia-ffmpeg", "sudo pacman -S --needed qt6-multimedia-ffmpeg", "app Música: el video de fondo")],
    "fotos": [("pkg", "rclone", "sudo pacman -S --needed rclone", "fotos de Google Drive")],
    "ola": [("pkg", "cava", "sudo pacman -S --needed cava", "audio de la ola")],
    "sistema": [("pkg", "udisks2", "sudo pacman -S --needed udisks2", "extraer discos externos"),
                ("archivo", "/etc/modules-load.d/drivetemp.conf",
                 "echo drivetemp | sudo tee /etc/modules-load.d/drivetemp.conf", "cargar drivetemp al iniciar (temperatura de discos SATA)"),
                ("kmod", "drivetemp", "sudo modprobe drivetemp", "temperatura de discos SATA ahora mismo")],
}

# Paquetes básicos de la primera instalación (opcionales): (paquete, para qué). Repositorios oficiales y AUR (paru).
BASICOS = [("loupe", "visor de fotos (Loupe)"), ("gnome-calculator", "calculadora"), ("spotify-launcher", "Spotify"),
           ("celluloid", "videos (Celluloid, sobre mpv)"), ("file-roller", "archivos comprimidos zip/rar/7z"),
           ("gnome-text-editor", "editor de texto"), ("papers", "visor de PDF"), ("noto-fonts-emoji", "emojis")]
BASICOS_AUR = [("brave-bin", "navegador Brave"), ("localsend-bin", "pasar archivos al celular (LocalSend)"),
               ("artcraft-photocraft-bin", "PhotoCraft: fotos por capas (como Photoshop)"),
               ("artcraft-vectorcraft-bin", "VectorCraft: ilustración vectorial (como Illustrator)"),
               ("artcraft-lightcraft-bin", "LightCraft: biblioteca y revelado de fotos (como Lightroom)"),
               ("artcraft-filmcraft-prebuilt-bin", "FilmCraft: editor de video (como Premiere)"),
               ("artcraft-soundcraft-bin", "SoundCraft: estudio de audio (como Pro Tools)"),
               ("artcraft-pdfcraft-bin", "PDFCraft: editar PDF (como Acrobat)")]

# Fondo "pixel art morado rosa" (torii con cerezos y monte Fuji) y su combinación de colores
FONDO_PIXEL = {
    "url": "https://w.wallhaven.cc/full/9m/wallhaven-9mjoy1.png",       # wallhaven.cc/w/9mjoy1, 3840x2160
    "sha256": "100c947de1aa5ae36ffa5be2f4f559c8686fbf5e394bdf445a01d00c591a730d",
    "archivo": "lalo-pixel-morado-rosa.png",
    "autor": "artstation.com/artwork/EaDPkK",
    "color": "#d790b3",          # el rosa que saca rosa.py de este fondo (primario #884b6b)
}

C = {"b": "\033[1m", "v": "\033[32m", "a": "\033[33m", "r": "\033[31m", "g": "\033[2m", "0": "\033[0m"}
if not sys.stdout.isatty():
    C = {k: "" for k in C}


def say(text="", color=None):
    print(f"{C[color]}{text}{C['0']}" if color else text, flush=True)


def ask(question, default=False):
    """Sí/No. Enter = valor por defecto (No salvo que se indique)."""
    hint = "[S/n]" if default else "[s/N]"
    try:
        answer = input(f"{question} {hint} ").strip().lower()
    except EOFError:
        print()
        return default
    return default if not answer else answer in ("s", "si", "sí", "y", "yes")


def read_line(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        print()
        raise SystemExit(0)            # sin entrada (terminal cerrada): salir en vez de repetir la pregunta


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def cargar_estado():
    try:
        return json.loads(ESTADO.read_text())
    except (OSError, ValueError):
        return {"modulos": [], "copias": {}, "parches": {}, "creados": []}


def escribir(path, data, mode=None):
    """Escritura atómica (nunca deja un archivo a medias)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.lalo-tmp")
    tmp.write_bytes(data if isinstance(data, bytes) else data.encode())
    if mode is not None:
        os.chmod(tmp, mode)
    elif path.exists():
        shutil.copymode(path, tmp)
    os.replace(tmp, path)


def ordenar(modulos):
    return [m for m in ORDEN if m in modulos]


def copias_de(modulos):
    """{destino relativo: origen} de los módulos dados (sin widgets de escritorio)."""
    result = {}
    for m in ordenar(modulos):
        if not _disponible(m):        # sin sus archivos en este paquete: los instalados se quedan como están
            continue
        for src, dst in COPIAS.get(m, []):
            matches = sorted(AQUI.glob(src)) if "*" in src else [AQUI / src]
            for f in matches:
                if f.name != "DesktopWidget.qml" and fnmatch.fnmatch(f.name, "*DesktopWidget.qml"):
                    continue                  # widgets de escritorio anulados (la base sí, la usa Fotos)
                result[dst + f.name if dst.endswith("/") else dst] = f
    return result


# Módulos cuyos archivos no vienen en este paquete (p. ej. Luna, que aún no se reparte en el grande): no salen en los
# menús, pero si ya están instalados (con el instalador de prueba) se conservan tal cual: sus parches se mantienen y
# sus archivos no se tocan.
OCULTOS = {m for m in ORDEN if not _disponible(m)}
VISIBLES = [m for m in ORDEN if m not in OCULTOS]
MODOS = {k: [m for m in v if m not in OCULTOS] for k, v in MODOS.items()}

# ---------- Comprobaciones ----------

def version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.strip().splitlines()
        return out[0][:80] if out else "?"
    except (OSError, subprocess.TimeoutExpired):
        return "no encontrado"


END4_REPO = "https://github.com/end-4/dots-hyprland"
END4_COMMIT = "21733c3ca7f4edc20faafedea844dc96002c6f7f"     # la versión con la que se probaron los parches
END4_DIR = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / LW / "dots-hyprland"


def hay_end4():
    return (CONFIG / "quickshell/ii/shell.qml").exists() and (CONFIG / QS).is_dir()


def instalar_end4(simular):
    """Instala Hyprland + Quickshell + end-4 (illogical-impulse) con su propio instalador, en la versión probada.
    Pensado para un CachyOS recién instalado con KDE: KDE se queda; Hyprland aparece como otra sesión."""
    say("Instalar end-4 (Hyprland + Quickshell + illogical-impulse)", "b")
    say(f"  Versión: commit {END4_COMMIT[:7]} (con la que se probaron los parches de la colección)", "g")
    say(f"  Se descarga en: {END4_DIR}", "g")
    say("  Lo instala el instalador oficial de end-4 (./setup install): actualiza el sistema, instala paquetes")
    say("  (pedirá tu contraseña de sudo él mismo), y copia su configuración a ~/.config respaldando lo que choque.")
    say("  Te hará preguntas: responde «y» (sí) a cada paso. KDE no se borra.", "g")
    if simular:
        say("  (simulación: no se descarga ni se instala nada)", "g")
        return False
    if os.geteuid() == 0:
        say("No abras este instalador con sudo ni como root: end-4 se niega. Ábrelo como tu usuario.", "r")
        return False
    if not ask("¿Instalar end-4 ahora? (tarda de 15 a 40 min según internet)"):
        return False
    if not shutil.which("git"):
        say("Falta git. Comando: sudo pacman -S --needed git", "a")
        if not (ask("¿Ejecutarlo ahora? (pedirá tu contraseña)") and run(["sudo", "pacman", "-S", "--needed", "git"])):
            return False
    if (END4_DIR / ".git").is_dir():
        ok = run(["git", "-C", str(END4_DIR), "fetch", "-q", "origin"])
    else:
        END4_DIR.parent.mkdir(parents=True, exist_ok=True)
        ok = run(["git", "clone", "-q", END4_REPO, str(END4_DIR)])
    ok = ok and run(["git", "-C", str(END4_DIR), "checkout", "-q", "--force", "--detach", END4_COMMIT]) \
        and run(["git", "-C", str(END4_DIR), "submodule", "update", "-q", "--init", "--recursive"])
    if not ok:
        say("No se pudo descargar end-4 (¿internet?). No se cambió nada.", "r")
        return False
    say("Abriendo el instalador de end-4…", "b")
    run(["./setup", "install"], cwd=END4_DIR)
    if not hay_end4():
        say("end-4 no quedó instalado (revisa los mensajes de arriba). Puedes volver a intentarlo: continúa "
            "donde se quedó.", "r")
        return False
    say("end-4 instalado.", "v")
    return True


def reconocer():
    say(f"Instalador de la colección de widgets de Lalo · versión {VERSION}", "b")
    say(f"Configuración: {CONFIG}")
    say(f"Hyprland:   {version(['hyprctl', 'version'])}")
    say(f"Quickshell: {version(['qs', '--version'])}")
    ok = hay_end4()
    if not ok:
        say("No encontré end-4 (illogical-impulse) en ~/.config/quickshell/ii: la primera instalación lo instala "
            "primero.", "a")
    elif not (CONFIG / "hypr/custom").is_dir():
        say("Aviso: no existe ~/.config/hypr/custom (se creará si hace falta).", "a")
    try:
        cfg = json.loads((CONFIG / "illogical-impulse/config.json").read_text())
        if cfg.get("sidebar", {}).get("cornerOpen", {}).get("bottom"):
            say("Aviso: en la configuración de end-4 sidebar.cornerOpen.bottom es true: la esquina inferior izquierda "
                "abriría la barra izquierda y chocaría con la barra de sistema. Cámbialo a false en Ajustes de end-4.", "a")
    except (OSError, ValueError):
        pass
    return ok


def comprobar(modulos):
    """Calcula TODO lo que se va a escribir, sin escribir. Lanza error si algo no aplica."""
    estado = cargar_estado()
    plan = {"parches": {}, "copias": {}, "borrar": [], "errores": []}
    tocados = set(parches.archivos(set(estado["modulos"]) | set(modulos)))
    for rel in sorted(tocados):
        path = CONFIG / rel
        actual = path.read_text() if path.exists() else ""
        if not path.exists() and not rel.startswith("hypr/custom/"):
            plan["errores"].append(f"{rel}: no existe (¿versión distinta de end-4?)")
            continue
        try:
            nuevo = parches.aplicar(rel, actual, modulos)
        except ValueError as error:
            plan["errores"].append(f"{rel}: {error}")
            continue
        base = parches.quitar(actual)
        if parches.quitar(nuevo) != base:     # garantía: quitar deja el archivo exactamente como estaba
            plan["errores"].append(f"{rel}: el parche no se puede revertir limpio")
            continue
        anterior = estado["parches"].get(rel)
        if anterior and anterior != sha(actual):
            say(f"Aviso: {rel} cambió desde la última instalación (¿actualizaste end-4?). "
                "Se usa la versión actual como base.", "a")
        if nuevo != actual:
            plan["parches"][rel] = (actual if path.exists() else None, nuevo)
    for dst, src in copias_de(modulos).items():
        path = CONFIG / dst
        data = src.read_bytes()
        if not path.exists() or path.read_bytes() != data:
            plan["copias"][dst] = (src, path.exists())
    for m in set(estado["modulos"]) - set(modulos):          # módulos que se quitan
        for dst in copias_de([m]):
            if (CONFIG / dst).exists():
                plan["borrar"].append(dst)
    for dst in RETIRADOS:                                    # archivos que ya no van: solo si siguen como los dejamos
        path = CONFIG / dst
        if path.exists() and sha(path.read_bytes()) == estado["copias"].get(dst):
            plan["borrar"].append(dst)
    return plan


def monitor(plan):
    """La pestaña propia "Monitor de temperatura" de la barra izquierda debe seguir ahí."""
    rel = f"{QS}/sidebarLeft/SidebarLeftContent.qml"
    if rel not in plan["parches"]:
        return
    actual, nuevo = plan["parches"][rel]
    lineas = [l for l in (actual or "").splitlines() if "emperatura" in l or "thermostat" in l]
    if not lineas:
        say("Pestaña \"Monitor de temperatura\": no encontré la palabra «temperatura» en la barra izquierda; "
            "de todos modos ninguna línea tuya se borra (comprobado).", "a")
    elif all(l in nuevo.splitlines() for l in lineas):
        say("Pestaña \"Monitor de temperatura\": se conserva.", "v")
    else:
        plan["errores"].append("La pestaña \"Monitor de temperatura\" no se conservaría")


def mostrar(plan, detalle):
    for rel, (actual, nuevo) in plan["parches"].items():
        say(f"  modifica  {rel}" if actual is not None else f"  crea      {rel}")
        if detalle:
            diff = list(difflib.unified_diff((actual or "").splitlines(), nuevo.splitlines(), lineterm="", n=1))[2:]
            for line in diff[:40]:
                say("      " + line, "v" if line.startswith("+") else "r" if line.startswith("-") else "g")
            if len(diff) > 40:
                say(f"      … {len(diff) - 40} líneas más", "g")
    for dst, (src, existe) in plan["copias"].items():
        say(f"  {'reemplaza' if existe else 'copia    '} {dst}")
    for dst in plan["borrar"]:
        say(f"  borra     {dst}")


# ---------- Escritura con respaldo ----------

def respaldar(rutas):
    base = RESPALDOS / time.strftime("%Y-%m-%d_%H%M%S")
    carpeta, n = base, 1
    while carpeta.exists():             # dos cambios en el mismo segundo: no mezclar respaldos
        n += 1
        carpeta = base.with_name(f"{base.name}-{n}")
    carpeta.mkdir(parents=True)
    existian, nuevos = [], []
    for rel in sorted(set(rutas) | {str(ESTADO.relative_to(CONFIG))}):
        src = CONFIG / rel
        if src.exists():
            dst = carpeta / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            existian.append(rel)
        else:
            nuevos.append(rel)
    (carpeta / "respaldo.json").write_text(json.dumps({"existian": existian, "nuevos": nuevos}, indent=1))
    return carpeta


def restaurar(carpeta, preguntar=True):
    info = json.loads((carpeta / "respaldo.json").read_text())
    if preguntar:
        say(f"Se restauran {len(info['existian'])} archivos y se borran {len(info['nuevos'])} que no existían.")
        if not ask("¿Restaurar este respaldo?"):
            return False
    for rel in info["existian"]:
        escribir(CONFIG / rel, (carpeta / rel).read_bytes(), mode=(carpeta / rel).stat().st_mode & 0o777)
    for rel in info["nuevos"]:
        p = CONFIG / rel
        if p.is_file():
            p.unlink()
    return True


def ejecutar(plan, modulos, saltar, diario=None):
    """Escribe el plan. Si algo falla a medias, restaura el respaldo. «diario»: archivo donde anotar el respaldo antes de
    escribir (actualización automática: si se apaga el equipo a la mitad, novedades.py lo restaura al volver)."""
    rutas = list(plan["parches"]) + [d for d in plan["copias"] if d not in saltar] + plan["borrar"]
    carpeta = respaldar(rutas)
    say(f"Respaldo: {carpeta}", "g")
    if diario:
        escribir(diario, json.dumps({"respaldo": str(carpeta)}))
    estado = cargar_estado()
    try:
        for dst, (src, _) in plan["copias"].items():         # primero los módulos, después los parches
            if dst in saltar:
                continue
            escribir(CONFIG / dst, src.read_bytes(), mode=0o755 if dst.endswith((".sh", ".py")) else 0o644)
        for rel, (actual, nuevo) in plan["parches"].items():
            escribir(CONFIG / rel, nuevo)
            if actual is None and rel not in estado["creados"]:
                estado["creados"].append(rel)
        for dst in plan["borrar"]:
            (CONFIG / dst).unlink(missing_ok=True)
            carpeta_mod = (CONFIG / dst).parent
            if carpeta_mod.parent == CONFIG / QS and carpeta_mod.is_dir() and not any(carpeta_mod.iterdir()):
                carpeta_mod.rmdir()          # carpeta del módulo, ya vacía
        # Parches que quedan vacíos y que creamos nosotros: se borran
        for rel in list(estado["creados"]):
            p = CONFIG / rel
            if p.exists() and not p.read_text().strip() and rel not in parches.archivos(modulos):
                p.unlink()
                estado["creados"].remove(rel)
    except Exception as error:
        say(f"Error al escribir: {error}. Restaurando el respaldo…", "r")
        restaurar(carpeta, preguntar=False)
        say("Restaurado: todo quedó como antes.", "a")
        return False
    estado["modulos"] = ordenar(modulos)
    estado["copias"] = {d: sha((CONFIG / d).read_bytes()) for d in copias_de(modulos) if (CONFIG / d).exists()}
    estado["parches"] = {rel: sha((CONFIG / rel).read_text()) for rel in parches.archivos(modulos) if (CONFIG / rel).exists()}
    estado["conservados"] = sorted(saltar)                # los que Lalo decidió no sobrescribir
    estado["sudo"] = sorted(cmd for m in estado["modulos"] for _, _, cmd, _ in SUDO.get(m, []))
    estado["numero"] = NUMERO
    estado["version"], estado["fecha"] = VERSION, time.strftime("%Y-%m-%d %H:%M")
    escribir(ESTADO, json.dumps(estado, indent=1, ensure_ascii=False))
    return True


# ---------- Pasos posteriores ----------

def run(cmd, **kw):
    say("  $ " + " ".join(cmd), "g")
    try:
        return subprocess.run(cmd, **kw).returncode == 0
    except OSError as error:
        say(f"  {error}", "r")
        return False


def tiene(tipo, que):
    if tipo == "pkg":
        return bool(shutil.which("pacman")) and subprocess.run(["pacman", "-Q", que], capture_output=True).returncode == 0
    if tipo == "archivo":
        return Path(que).exists()
    if tipo == "hyprbars":
        r = subprocess.run(["hyprpm", "list"], capture_output=True, text=True) if shutil.which("hyprpm") else None
        return bool(r and re.search(r"hyprbars\W+enabled:\W+(true|✔)", re.sub(r"\x1b\[[0-9;]*m", "", r.stdout)))
    if tipo == "navegador":
        r = subprocess.run(["xdg-settings", "get", "default-web-browser"], capture_output=True, text=True) \
            if shutil.which("xdg-settings") else None
        return bool(r and r.stdout.strip() == que)
    if tipo == "servicio":             # copia del sistema igual a la de ~/.config
        sistema, propia = Path("/usr/local/lib/lalo-actualizador") / que, CONFIG / LW / "actualizador" / que
        return sistema.exists() and propia.exists() and sistema.read_bytes() == propia.read_bytes()
    if tipo == "unidad":
        return subprocess.run(["systemctl", "is-enabled", "--quiet", que]).returncode == 0 if shutil.which("systemctl") else False
    if tipo == "ufw":                  # sin ufw activo no hay que abrir nada
        if not shutil.which("ufw") or subprocess.run(["systemctl", "is-active", "--quiet", "ufw"]).returncode:
            return True
        r = subprocess.run(["sudo", "-n", "ufw", "status"], capture_output=True, text=True)
        return r.returncode == 0 and "1714:1764/tcp" in r.stdout and "8766/tcp" in r.stdout
    if tipo == "carpetas":
        r = subprocess.run(["papirus-folders", "-l", "--theme", ICONOS], capture_output=True, text=True) \
            if shutil.which("papirus-folders") else None
        return bool(r and re.search(rf">\s*{que}\b", r.stdout))
    return Path(f"/sys/module/{que}").exists()


def comandos_sudo(modulos, simular):
    if not modulos:
        return
    faltan, vistos = [], set()
    for m in ordenar(modulos):
        for t, q, cmd, para in SUDO.get(m, []):
            if cmd not in vistos and not tiene(t, q):      # cava lo piden dos módulos: una sola vez
                vistos.add(cmd)
                faltan.append((t, q, cmd, para))
    if not faltan:
        say("Comandos con sudo: no hace falta ninguno.", "v")
        return
    say("Comandos con sudo (los ejecutas tú; funcionan en fish):", "b")
    for _, _, cmd, para in faltan:
        say(f"  {cmd}    # {para}")
    if simular:
        return
    fallo_pacman = False
    for tipo, que, cmd, para in faltan:
        if tipo == "unidad" and not unidad_existe(que):
            # Sin el paquete que trae el servicio (p. ej. ollama), «systemctl enable» solo fallaría
            say(f"  Omitido «{cmd}»: el servicio {que} no existe (¿falló la instalación del paquete?).", "a")
            continue
        if not ask(f"¿Ejecutar ahora «{cmd}»? (sudo te pedirá tu contraseña)"):
            continue
        if tipo == "pkg":
            if not run(cmd.split()):
                fallo_pacman = True
        elif tipo == "archivo":
            run(["sudo", "tee", que], input=b"drivetemp\n", stdout=subprocess.DEVNULL)
        elif tipo == "ufw":
            for paso in cmd.split("; and "):
                if not run(paso.split()):
                    break
        elif tipo == "hyprbars":           # hyprpm compila el plugin y pide la contraseña él mismo
            for paso in cmd.split("; and "):
                if not run(paso.split()):
                    break
        else:
            run([os.path.expanduser(p) for p in cmd.split()])
    if fallo_pacman:
        aviso_espejos()


def unidad_existe(que):
    """¿Hay un archivo de servicio de systemd con ese nombre (del sistema)?"""
    if not shutil.which("systemctl"):
        return True                     # sin systemd no se puede saber: que lo intente
    return subprocess.run(["systemctl", "cat", que], capture_output=True).returncode == 0


def aviso_espejos():
    """pacman falló: lo más común es un espejo que no entrega las firmas (.sig) o va mal."""
    say("pacman no pudo instalar algo. Si el error dice «no se pudo obtener el archivo ….sig desde ESPEJO»,", "a")
    say("ese espejo está fallando. Los paquetes ya bajados quedan en caché y no se vuelven a descargar.", "a")
    say("En CachyOS, reordena los espejos y repite (funciona en fish):", "a")
    say("  sudo cachyos-rate-mirrors")
    say("Luego vuelve a abrir el instalador o ejecuta el comando que falló.", "a")


def tema_iconos(nombre=None):
    """Lee (sin nombre) o cambia el tema de iconos de Qt/KDE (kdeglobals) y de GTK (gsettings)."""
    kde = CONFIG / "kdeglobals"
    texto = kde.read_text() if kde.exists() else ""
    actual = re.search(r"^\[Icons\]\n(?:.*\n)*?Theme=(.*)$", texto, re.M)
    if nombre is None:
        return actual.group(1).strip() if actual else ""
    if actual:
        texto = texto[:actual.start(1)] + nombre + texto[actual.end(1):]
    else:
        texto = texto.rstrip("\n") + f"\n\n[Icons]\nTheme={nombre}\n"
    escribir(kde, texto)
    if shutil.which("gsettings"):
        run(["gsettings", "set", "org.gnome.desktop.interface", "icon-theme", nombre])


def despues(modulos, nuevos, simular):
    lw = CONFIG / LW
    if not simular and leer_modo() != parches.MODO:
        escribir(MODO, parches.MODO + "\n")
    if "ecualizador" in modulos:
        python = Path(os.environ.get("ILLOGICAL_IMPULSE_VIRTUAL_ENV") or Path.home() / ".local/state/quickshell/.venv") / "bin/python"
        if not python.exists() or subprocess.run([str(python), "-c", "import numpy"], capture_output=True).returncode:
            say("Aviso: no encontré numpy en el venv de end-4; el analizador RTA dirá «Falta numpy».", "a")
    if "ecualizador" in nuevos and not simular:
        say("Ecualizador: generar su configuración y activar el servicio de usuario (sin sudo).", "b")
        if ask("¿Hacerlo ahora?", default=True):
            run([sys.executable, str(lw / "eq.py"), "write"])
            run(["systemctl", "--user", "daemon-reload"])
            run(["systemctl", "--user", "enable", "--now", "lalo-eq"])
    antes = lw / "iconos-antes"
    if "iconos" in nuevos and not simular:
        if not antes.exists():
            escribir(antes, tema_iconos() + "\n")
        tema_iconos(ICONOS)
        say(f"Tema de iconos: {ICONOS} (las apps abiertas lo toman al reiniciarse).", "v")
    if "iconos" not in modulos and antes.exists() and not simular:
        tema_iconos(antes.read_text().strip() or "breeze-dark")
        antes.unlink()
        say("Tema de iconos restaurado.", "v")
    if "fondos" in modulos and not simular:
        escribir(LANZADOR_FONDOS, "[Desktop Entry]\nType=Application\nName=Fondos de pantalla\n"
                 "Comment=Fondos animados (videos y shaders)\n"
                 f'Exec=sh "{CONFIG / FONDOS}/abrir.sh"\nIcon=preferences-desktop-wallpaper\nCategories=Settings;\n')
    elif LANZADOR_FONDOS.exists() and not simular:
        subprocess.run(["qs", "kill", "-c", "lalo-fondos"], capture_output=True)   # la app es aparte de end-4
        LANZADOR_FONDOS.unlink()
    if "fondos" in nuevos and not simular and shutil.which("qs") \
            and subprocess.run(["pgrep", "-f", "^qs .*-c lalo-fondos$"], capture_output=True).returncode == 0:
        say("La app de fondos estaba abierta: se reinicia para tomar la versión nueva.", "g")
        subprocess.run(["qs", "kill", "-c", "lalo-fondos"], capture_output=True)
        subprocess.Popen(["qs", "-n", "-d", "-c", "lalo-fondos"], env=dict(os.environ, LALO_FONDOS_OCULTO="1"),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if "asistente" in nuevos and not simular:
        preparar = "sh ~/.config/lalo-widgets/asistente/preparar.sh"
        say("Luna: falta bajar sus modelos (~1 GB de voz y oído + ~5.2 GB de la IA), instalar su buscador local "
            "(SearXNG) y encender sus servicios (sin sudo; tarda según internet).", "b")
        if not shutil.which("ollama"):
            say("Primero instala Ollama con los comandos con sudo de abajo. Después, en una terminal (fish):", "a")
            say(f"  {preparar}")
        elif ask("¿Preparar Luna ahora?", default=True):
            run(["sh", str(lw / "asistente/preparar.sh")])
        else:
            say(f"Cuando quieras: {preparar}", "g")
    if "pozolphone" in modulos and not simular:
        escribir(LANZADOR_POZOL, "[Desktop Entry]\nType=Application\nName=PozolPhone\n"
                 "Comment=El celular en la laptop: mensajes, fotos, archivos, pantalla y portapapeles\n"
                 f'Exec=sh "{CONFIG / LW}/pozolphone/abrir.sh"\nIcon=kdeconnect\nCategories=Utility;Network;\n')
    elif LANZADOR_POZOL.exists() and not simular:
        subprocess.run(["qs", "kill", "-c", "pozolphone"], capture_output=True)
        LANZADOR_POZOL.unlink()
    if "spotify" in modulos and not simular:
        escribir(LANZADOR_MUSICA, "[Desktop Entry]\nType=Application\nName=Música\n"
                 "Comment=Spotify, YouTube Music, YouTube y SoundCloud con el video oficial detrás\n"
                 f'Exec=sh "{CONFIG / LW}/abrir-musica.sh"\nIcon=multimedia-audio-player\nCategories=AudioVideo;Audio;Player;\n')
        # ytmusicapi y yt-dlp en un entorno propio (sin sudo; yt-dlp se actualiza seguido porque YouTube cambia)
        if not (VENV_MUSICA / "bin/yt-dlp").exists() or "spotify" in nuevos:
            say("Música: preparando el buscador de YouTube (ytmusicapi y yt-dlp, sin sudo)…", "b")
            if not (VENV_MUSICA / "bin/pip").exists():
                run([sys.executable, "-m", "venv", str(VENV_MUSICA)])
            run([str(VENV_MUSICA / "bin/pip"), "install", "-q", "-U", "yt-dlp[default]", "ytmusicapi"])
    elif LANZADOR_MUSICA.exists() and not simular:
        subprocess.run(["qs", "kill", "-c", "lalo-musica"], capture_output=True)
        LANZADOR_MUSICA.unlink()
    if "spotify" in nuevos and not simular and not (Path.home() / ".local/share/lalo-widgets/spotify/token.json").exists():
        guia = CONFIG / LW / "spotify-LEEME.html"
        say(f"Spotify: para conectar tu cuenta sigue los pasos de {guia} (se abre en el navegador).", "g")
        subprocess.Popen(["xdg-open", str(guia)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    if "pozolphone" in nuevos and not simular:
        run(["systemctl", "--user", "daemon-reload"])
        run(["systemctl", "--user", "enable", "lalo-pozolphone"])
        run(["systemctl", "--user", "restart", "lalo-pozolphone"])
        say("PozolPhone: en el celular instala «KDE Connect» (Play Store) y emparéjalo con la laptop en la misma Wi-Fi. "
            "Pasos del Honor (inicio automático y batería): LEEME.md, sección PozolPhone.", "b")
    if "ventanas" in nuevos and not (lw / "ventanas").exists() and not simular:
        escribir(lw / "ventanas", "clasicas\n")
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and not simular and ({"ventanas", "apariencia", "ecualizador"} & set(nuevos)):
        say("Errores de configuración de Hyprland (debe salir vacío o «no errors»):", "b")
        run(["hyprctl", "configerrors"])


# ---------- Menús ----------

def elegir(opciones, titulo, recomendados=None):
    say(titulo, "b")
    for i, m in enumerate(opciones, 1):
        marca = " ★" if recomendados and m in recomendados else ""
        say(f"  {i}) {NOMBRES[m]}{marca}")
    if recomendados:
        say(f"  r) los recomendados del modo {parches.MODO} (★)     t) todos     Enter) cancelar")
    else:
        say("  t) todos     Enter) cancelar")
    texto = read_line("Números separados por espacios: ").lower()
    if texto == "t":
        return list(opciones)
    if texto == "r" and recomendados:
        return ordenar(recomendados)
    elegidos = []
    for parte in texto.replace(",", " ").split():
        if parte.isdigit() and 1 <= int(parte) <= len(opciones):
            elegidos.append(opciones[int(parte) - 1])
    return ordenar(elegidos)


def instalar(simular):
    estado = cargar_estado()
    elegidos = elegir(VISIBLES, "¿Qué módulos instalar o actualizar? (orden recomendado: uno por uno)", MODOS[parches.MODO])
    if not elegidos:
        return
    faltan = {d for m in elegidos for d in DEPENDE.get(m, ())} - set(elegidos) - set(estado["modulos"])
    if faltan:
        say("Esos módulos necesitan " + ", ".join(f"«{NOMBRES[d]}»" for d in ordenar(faltan)) + "; se agregan.", "a")
        elegidos = ordenar(elegidos + list(faltan))
    modulos = ordenar(set(estado["modulos"]) | set(elegidos))
    aplicar(modulos, elegidos, simular)


def quitar_modulos(simular):
    estado = cargar_estado()
    if not estado["modulos"]:
        say("No hay módulos instalados con este instalador.")
        return
    quitar = elegir(estado["modulos"], "¿Qué módulos quitar?")
    if not quitar:
        return
    quedan = [m for m in estado["modulos"] if m not in quitar]
    sueltos = []
    while True:     # lo que depende de algo que se quita, también se quita
        caen = [m for m in quedan if not DEPENDE.get(m, set()) <= set(quedan)]
        if not caen:
            break
        sueltos += caen
        quedan = [m for m in quedan if m not in caen]
    if sueltos:
        say("Sin lo que quitas estos módulos no cargan; se quitarán también: " + ", ".join(sueltos), "a")
        quitar = [m for m in estado["modulos"] if m not in quedan]
    if "ecualizador" in quitar and not simular:
        run(["systemctl", "--user", "disable", "--now", "lalo-eq"])
    if "pozolphone" in quitar and not simular:
        run(["systemctl", "--user", "disable", "--now", "lalo-pozolphone"])
        say("El historial del portapapeles queda en ~/.local/share/lalo-widgets/pozolphone (bórralo a mano si quieres).", "g")
    if "spotify" in quitar and not simular:
        say("La sesión de Spotify queda en ~/.local/share/lalo-widgets/spotify/token.json; bórrala con «Desconectar» "
            "antes de quitar o a mano.", "g")
    if "asistente" in quitar and not simular:
        run(["systemctl", "--user", "disable", "--now", "lalo-luna", "lalo-searxng"])
        say("Los modelos de Luna quedan en ~/.local/share/lalo-widgets/luna (bórralos a mano si quieres el espacio).", "g")
    if "actualizador" in quitar and Path("/usr/local/lib/lalo-actualizador/quitar.sh").exists():
        say("El servicio del actualizador sigue en el sistema. Para quitarlo (fish):", "a")
        say("  sudo sh /usr/local/lib/lalo-actualizador/quitar.sh")
    if aplicar(quedan, [], simular) and not simular:
        generados = [g for m in quitar for g in GENERADOS.get(m, []) if (CONFIG / g).exists()]
        if generados:
            say("Archivos generados al usar estos módulos (tus ajustes guardados):")
            for g in generados:
                say(f"  {g}")
            if ask("¿Borrarlos también?"):
                for g in generados:
                    (CONFIG / g).unlink()
        if "ecualizador" in quitar:
            run(["systemctl", "--user", "daemon-reload"])



def aplicar(modulos, nuevos, simular):
    say("Comprobando que todos los parches aplican (sin escribir)…", "b")
    plan = comprobar(modulos)
    monitor(plan)
    if plan["errores"]:
        say("No se cambió nada. Estos parches no aplican:", "r")
        for e in plan["errores"]:
            say(f"  {e}", "r")
        return False
    if not (plan["parches"] or plan["copias"] or plan["borrar"]):
        say("Ya está todo al día: no hay nada que cambiar.", "v")
        estado = cargar_estado()
        if not simular and estado["modulos"] != ordenar(modulos):     # módulos sin archivos (iconos)
            estado["modulos"] = ordenar(modulos)
            escribir(ESTADO, json.dumps(estado, indent=1, ensure_ascii=False))
        if not simular and estado.get("numero", 0) < NUMERO:
            estado["numero"], estado["version"] = NUMERO, VERSION
            escribir(ESTADO, json.dumps(estado, indent=1, ensure_ascii=False))
        if nuevos or not simular:
            despues(modulos, nuevos, simular)
            comandos_sudo(nuevos, simular)
        return True
    say("Todos los parches aplican. Cambios:", "v")
    mostrar(plan, detalle=simular)
    if simular:
        say("Simulación: no se escribió nada.", "a")
        comandos_sudo(nuevos, simular=True)
        return True
    saltar = set()
    reemplazos = [d for d, (_, existe) in plan["copias"].items() if existe]
    if reemplazos:
        say(f"{len(reemplazos)} archivo(s) de la colección ya existen y son distintos.")
        if not ask("¿Sobrescribirlos? (hay respaldo)"):
            saltar = set(reemplazos)
            say("Se conservan los existentes.", "a")
    if plan["borrar"] and not ask(f"Se borrarán {len(plan['borrar'])} archivo(s) de la colección (hay respaldo). ¿Seguir?"):
        say("No se cambió nada.", "a")
        return False
    if plan["parches"] and not ask(f"Se modificarán {len(plan['parches'])} archivo(s) de end-4/Hyprland (hay respaldo). ¿Seguir?"):
        say("No se cambió nada.", "a")
        return False
    if not ejecutar(plan, modulos, saltar):
        return False
    say("Listo. Quickshell recarga solo; no se cerró nada.", "v")
    say("Si la barra no aparece: vuelve a abrir este instalador y usa «Restaurar un respaldo» "
        "(Super+Return sigue abriendo la terminal). Registro: qs log -c ii -t 40", "g")
    despues(modulos, nuevos, simular)
    comandos_sudo(nuevos, simular)
    return True


def elegir_modo(actual=""):
    say("Modo de la colección:", "b")
    say("  1) Normal: desenfoque en vivo y refrescos rápidos (equipos con buena GPU, p. ej. la ZBook)")
    say("  2) Optimizado: vidrio prerenderizado y refrescos más bajos (laptops modestas, p. ej. la ASUS)")
    if actual:
        say(f"  Ahora: {actual}.  Enter) no cambiar")
    texto = read_line("Modo: ")
    return {"1": "normal", "2": "optimizado"}.get(texto, actual)


def estado_y_respaldos():
    estado = cargar_estado()
    say("Instalados: " + (", ".join(estado["modulos"]) or "ninguno"), "b")
    if estado.get("fecha"):
        say(f"Última instalación: {estado['fecha']} (versión {estado.get('version')})", "g")
    cambiados = [d for d, h in estado["copias"].items() if not (CONFIG / d).exists() or sha((CONFIG / d).read_bytes()) != h]
    if cambiados:
        say("Archivos de la colección cambiados desde la instalación: " + ", ".join(cambiados), "a")
    carpetas = sorted(RESPALDOS.glob("*/respaldo.json"), reverse=True) if RESPALDOS.exists() else []
    if not carpetas:
        say("Sin respaldos.")
        return
    say("Respaldos (el más reciente primero):")
    for i, f in enumerate(carpetas[:10], 1):
        say(f"  {i}) {f.parent.name}")
    texto = read_line("Número para restaurar (Enter para volver): ")
    if texto.isdigit() and 1 <= int(texto) <= min(10, len(carpetas)):
        if restaurar(carpetas[int(texto) - 1].parent):
            say("Restaurado.", "v")


def paquetes_basicos(simular):
    """Apps para un primer inicio. Solo se instalan si Lalo dice que sí; los comandos los ejecuta él (sudo/paru)."""
    faltan = [(q, para) for q, para in BASICOS if not tiene("pkg", q)]
    faltan_aur = [(q, para) for q, para in BASICOS_AUR if not tiene("pkg", q)]
    if not (faltan or faltan_aur):
        say("Paquetes básicos: ya están todos instalados.", "v")
        return
    say("Paquetes básicos para un primer inicio:", "b")
    for q, para in faltan + faltan_aur:
        say(f"  {q:34} {para}")
    say("  (La suite Craft son las alternativas libres a Adobe; sus versiones aún son tempranas.)", "g")
    if not ask("¿Instalar los paquetes básicos?"):
        return
    comandos = []
    if faltan:
        comandos.append("sudo pacman -S --needed " + " ".join(q for q, _ in faltan))
    if faltan_aur:
        ayudante = "paru" if shutil.which("paru") or not shutil.which("yay") else "yay"
        comandos.append(f"{ayudante} -S --needed " + " ".join(q for q, _ in faltan_aur))
    say("Comandos (funcionan en fish; puedes copiarlos):", "b")
    for c in comandos:
        say(f"  {c}")
    if simular:
        return
    for c in comandos:
        if ask(f"¿Ejecutar ahora «{c.split(' --needed')[0]} …»? (pedirá tu contraseña)"):
            run(c.split())


def pedir_modo(actual=""):
    """Modo obligatorio en la primera instalación; en la actualización, Enter conserva el actual."""
    while True:
        modo = elegir_modo(actual)
        if modo:
            return modo
        say("Elige 1 o 2.", "a")


def poner_modo(nuevo, simular):
    """Cambia el modo; si hay módulos instalados, rehace sus parches (reglas de desenfoque). False si no se pudo."""
    if nuevo == parches.MODO:
        return True
    estado = cargar_estado()
    antes, parches.MODO = parches.MODO, nuevo
    if estado["modulos"]:
        say(f"Modo {nuevo}: se rehacen los parches (cambian las reglas de desenfoque de Hyprland).")
        if not aplicar(estado["modulos"], [], simular) or simular:
            parches.MODO = antes
            return simular
    elif not simular:
        escribir(MODO, nuevo + "\n")
    return True


def con_dependencias(elegidos, instalados):
    faltan = {d for m in elegidos for d in DEPENDE.get(m, ())} - set(elegidos) - set(instalados)
    if faltan:
        say("Esos módulos necesitan " + ", ".join(f"«{NOMBRES[d]}»" for d in ordenar(faltan)) + "; se agregan.", "a")
    return ordenar(set(elegidos) | faltan)


def primera_instalacion(simular):
    estado = cargar_estado()
    if estado["modulos"]:
        say("Ya hay módulos instalados: " + ", ".join(estado["modulos"]) + ". Para cambiarlos o ponerlos al día usa "
            "«Actualización» (así no se mezclan versiones).", "a")
        if not ask("¿Seguir con la primera instalación de todos modos?"):
            return
    say("Primera instalación", "b")
    end4_nuevo = False
    if not hay_end4():
        say("Paso 1: end-4 no está instalado; va primero (los widgets se montan sobre él).", "a")
        if not instalar_end4(simular):
            if simular:
                say("Sin end-4 no se pueden simular los módulos (los parches se calculan sobre sus archivos).", "g")
            return
        else:
            end4_nuevo = True
    modo = pedir_modo()
    parches.MODO = modo
    if not simular:
        escribir(MODO, modo + "\n")
    paquetes_basicos(simular)
    recomendados = MODOS[modo]
    say(f"Módulos recomendados del modo {modo}:", "b")
    for m in recomendados:
        say(f"  · {NOMBRES[m]}")
    if ask("¿Instalar los recomendados?", default=True):
        elegidos = list(recomendados)
    else:
        elegidos = elegir(VISIBLES, "¿Qué módulos instalar?", recomendados)
    if elegidos:
        elegidos = con_dependencias(elegidos, estado["modulos"])
        aplicar(ordenar(set(estado["modulos"]) | set(elegidos)), elegidos, simular)
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        say("Siguiente paso: cierra la sesión de KDE y, en la pantalla de inicio (SDDM), elige la sesión «Hyprland» "
            "(menú abajo a la izquierda) antes de escribir tu contraseña.", "b")
        if end4_nuevo:
            say("La primera vez end-4 tarda unos segundos en generar sus colores. Luego abre de nuevo este instalador "
                "(menú de apps → «Instalador de widgets de Lalo») → 4) para el fondo pixel art.", "g")


def cambios_de(m, instalados):
    """Archivos del módulo que cambiarían al actualizar (copias distintas o parches por rehacer)."""
    n = 0
    for dst, src in copias_de([m]).items():
        d = CONFIG / dst
        n += not d.exists() or d.read_bytes() != src.read_bytes()
    for rel in parches.MODULOS[m]:
        f = CONFIG / rel
        actual = f.read_text() if f.exists() else ""
        try:
            n += parches.aplicar(rel, actual, set(instalados)) != actual
        except ValueError:
            n += 1
    return n


def actualizacion(simular):
    say("Actualización", "b")
    if not poner_modo(pedir_modo(parches.MODO), simular):
        return
    estado = cargar_estado()
    instalados = estado["modulos"]
    recomendados = MODOS[parches.MODO]
    say("Módulos (★ recomendado en este modo):", "b")
    for i, m in enumerate(VISIBLES, 1):
        if m in instalados:
            n = cambios_de(m, instalados)
            situacion = f"instalado · {n} archivo(s) por actualizar" if n else "instalado · al día"
            color = "a" if n else "v"
        else:
            situacion, color = "sin instalar", None
        say(f"  {i:2}) {NOMBRES[m]}{' ★' if m in recomendados else ''}")
        say(f"      {situacion}", color or "g")
    say("  u) actualizar los instalados   r) los recomendados   Enter) cancelar")
    texto = read_line("Números separados por espacios: ").lower()
    if texto == "u":
        elegidos = list(instalados)
    elif texto == "r":
        elegidos = list(recomendados)
    else:
        elegidos = [VISIBLES[int(x) - 1] for x in texto.replace(",", " ").split() if x.isdigit() and 1 <= int(x) <= len(VISIBLES)]
    if not elegidos:
        return
    elegidos = con_dependencias(elegidos, instalados)
    aplicar(ordenar(set(instalados) | set(elegidos)), elegidos, simular)


def mas_opciones(simular):
    estado = cargar_estado()
    say("Más opciones", "b")
    say("  1) Simular una instalación      2) Simular quitar módulos")
    say("  3) Quitar módulos               4) Comandos con sudo de los módulos instalados")
    say("  5) Estado y restaurar un respaldo")
    say("  6) Paquetes básicos (navegador, fotos, calculadora, Spotify, suite Craft…)")
    if "asistente" in estado["modulos"]:     # también con el instalador grande si Luna se puso con el de prueba
        say("  7) Preparar Luna (modelos y servicio)     8) Entrenar la voz de Luna (Marlene; horas, en la GPU)")
    say("  9) Instalar o reparar end-4 (versión probada)")
    say("  Enter) volver")
    opcion = read_line("Opción: ")
    if opcion == "1":
        instalar(True)
    elif opcion == "2":
        quitar_modulos(True)
    elif opcion == "3":
        quitar_modulos(simular)
    elif opcion == "4":
        comandos_sudo(estado["modulos"], simular)
    elif opcion == "5":
        estado_y_respaldos()
    elif opcion == "6":
        paquetes_basicos(simular)
    elif opcion == "9":
        instalar_end4(simular)
    elif opcion in ("7", "8") and not simular:
        if "asistente" not in estado["modulos"]:
            say("Primero instala el módulo asistente (Actualización → asistente).", "a")
            return
        script = CONFIG / LW / "asistente" / ("preparar.sh" if opcion == "7" else "entrenar-voz.sh")
        if opcion == "8":
            say("Entrenar tarda unas 8 a 12 horas en la Quadro T1000 (déjala conectada al cargador).", "b")
            say("Puedes cerrarlo con Ctrl+C y volver a elegir esta opción: continúa donde se quedó.", "g")
            if not ask("¿Empezar?"):
                return
        run(["sh", str(script)])


def carpeta_fondos():
    try:
        fotos = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True).stdout.strip()
    except OSError:
        fotos = ""
    if not fotos or Path(fotos) == Path.home():      # sin carpetas de usuario configuradas
        fotos = Path.home() / "Imágenes"
    return Path(fotos) / "Wallpapers"


def fondo_pixel(simular):
    """Descarga el fondo pixel art morado/rosa (verifica su huella) y lo aplica con su combinación de colores."""
    destino = carpeta_fondos() / FONDO_PIXEL["archivo"]
    say("Fondo pixel art morado rosa: torii con cerezos y el monte Fuji (4K, ~16 MB).", "b")
    say(f"  Origen: {FONDO_PIXEL['url']}  (autor: {FONDO_PIXEL['autor']})", "g")
    say(f"  Se guarda en: {destino}", "g")
    say(f"  Colores: rosa {FONDO_PIXEL['color']} (como en las pruebas)", "g")
    if simular or not ask("¿Descargarlo y aplicarlo?", default=True):
        return
    listo = destino.exists() and sha(destino.read_bytes()) == FONDO_PIXEL["sha256"]
    if not listo:
        if destino.exists() and not ask(f"Ya existe {destino.name} y es distinto. ¿Reemplazarlo?"):
            return
        say("Descargando…")
        try:
            import urllib.request
            req = urllib.request.Request(FONDO_PIXEL["url"], headers={"User-Agent": "lalo-widgets-instalador"})
            with urllib.request.urlopen(req, timeout=120) as r:
                datos = r.read()
        except OSError as error:
            say(f"No se pudo descargar: {error}. No se cambió nada.", "r")
            return
        if sha(datos) != FONDO_PIXEL["sha256"]:
            say("La descarga no coincide con el archivo esperado (huella distinta). No se cambió nada.", "r")
            return
        escribir(destino, datos)
        say("Descargado y verificado.", "v")
    switchwall = CONFIG / "quickshell/ii/scripts/colors/switchwall.sh"
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        say("Hyprland no está corriendo en esta terminal: el fondo quedó descargado; aplícalo desde el selector de "
            "fondos de end-4 o abre este instalador dentro de tu sesión.", "a")
        return
    if not run(["bash", str(switchwall), "--image", str(destino)]):
        say("switchwall.sh falló; el fondo quedó descargado.", "r")
        return
    # Siempre el mismo color, para que la combinación salga idéntica (en Ajustes → Colores, «Fondo» lo vuelve automático)
    run(["bash", str(switchwall), "--color", FONDO_PIXEL["color"]])
    try:
        animado = json.loads((CONFIG / LW / "fondo-animado.json").read_text()).get("tipo")
    except (OSError, ValueError):
        animado = ""
    if animado:
        say("Ojo: hay un fondo animado activo encima; quítalo en la app «Fondos de pantalla» para ver este.", "a")
    say("Listo: fondo y colores aplicados.", "v")


def solo(m, simular):
    """Instalador de prueba de un módulo: lo instala (con lo que necesite) y no toca los demás."""
    if m not in VISIBLES:
        say(f"Este paquete no trae el módulo «{m}».", "r")
        return 1
    if not hay_end4():
        say("Primero instala end-4 y la colección con el instalador grande.", "r")
        return 1
    estado = cargar_estado()
    say(f"Instalador de prueba: {NOMBRES[m]}", "b")
    say("Solo instala este módulo; los demás quedan como están. Para quitarlo: instalador grande → "
        "5) Más opciones → 3) Quitar módulos.", "g")
    if m in estado["modulos"]:
        say("Ya está instalado: se pone al día con los archivos de este paquete.", "g")
    if not ask("¿Seguir?", default=True):
        return 0
    elegidos = con_dependencias([m], estado["modulos"])
    return 0 if aplicar(ordenar(set(estado["modulos"]) | set(elegidos)), elegidos, simular) else 1


# ---------- actualización automática (la llama novedades.py; sin preguntas) ----------

def reiniciar_servicios(cambiados):
    """Los servicios de usuario y la app de fondos no se recargan solos como Quickshell."""
    def toco(*partes):
        return any(p in c for c in cambiados for p in partes)
    mudo = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if shutil.which("systemctl"):
        if toco("systemd/user/"):
            run(["systemctl", "--user", "daemon-reload"], **mudo)
        if toco("pozolphone/pozolphone.py", "lalo-pozolphone.service"):
            run(["systemctl", "--user", "try-restart", "lalo-pozolphone"], **mudo)
        if toco("lalo-eq.service"):
            run(["systemctl", "--user", "try-restart", "lalo-eq"], **mudo)
    if toco(FONDOS + "/") and shutil.which("qs") \
            and subprocess.run(["pgrep", "-f", "^qs .*-c lalo-fondos$"], capture_output=True).returncode == 0:
        subprocess.run(["qs", "kill", "-c", "lalo-fondos"], capture_output=True)
        subprocess.Popen(["qs", "-n", "-d", "-c", "lalo-fondos"], env=dict(os.environ, LALO_FONDOS_OCULTO="1"), **mudo)


def actualizar_solo():
    """Pone al día lo ya instalado, sin agregar módulos. Solo si TODO es seguro; si no, no escribe nada y dice por qué."""
    def no(motivo):
        return {"ok": False, "motivo": motivo}
    estado = cargar_estado()
    modulos = estado["modulos"]
    if not modulos or not hay_end4():
        return no("No encontré la colección instalada")
    if NUMERO <= estado.get("numero", 0):
        return no("La versión publicada no es más nueva que la instalada")
    plan = comprobar(modulos)
    monitor(plan)
    if plan["errores"]:
        return no("Un parche no aplica en tu end-4 (" + plan["errores"][0][:160] + "). No se cambió nada")
    tuyos = [d for d, (_, existe) in plan["copias"].items() if existe
             and (d in estado.get("conservados", []) or sha((CONFIG / d).read_bytes()) != estado["copias"].get(d))]
    if tuyos:
        return no("Cambiaste a mano " + ", ".join(Path(d).name for d in tuyos[:3]) + (f" y {len(tuyos) - 3} más" if len(tuyos) > 3 else "")
                  + ". No se cambió nada; para decidir archivo por archivo usa «Instalador de widgets de Lalo»")
    for src, _ in plan["copias"].values():
        if src.suffix == ".py":
            try:
                compile(src.read_bytes(), src.name, "exec")
            except SyntaxError as error:
                return no(f"El paquete trae un error en {src.name}. No se cambió nada")
    antes = set(estado["sudo"]) if "sudo" in estado else None
    cambiados = list(plan["parches"]) + list(plan["copias"])
    if not ejecutar(plan, modulos, set(), CONFIG / LW / "novedades-encurso.json"):
        (CONFIG / LW / "novedades-encurso.json").unlink(missing_ok=True)
        return no("No se pudo escribir; todo quedó como antes")
    respaldo = json.loads((CONFIG / LW / "novedades-encurso.json").read_text())["respaldo"]
    reiniciar_servicios(cambiados)
    # Solo los comandos sudo que esta versión agrega (los de antes ya los viste en el instalador)
    sudo = [cmd for m in modulos for t, q, cmd, _ in SUDO.get(m, [])
            if ((antes is not None and cmd not in antes) or (t == "servicio" and any(f"{LW}/actualizador/" in c for c in cambiados))) and not tiene(t, q)]
    return {"ok": True, "respaldo": respaldo, "sudo": sorted(set(sudo)), "cambiados": len(cambiados),
            "qml": any(c.startswith("quickshell/ii/") for c in cambiados)}


def restaurar_solo(carpeta):
    info = json.loads((carpeta / "respaldo.json").read_text())
    restaurar(carpeta, preguntar=False)
    reiniciar_servicios(info["existian"] + info["nuevos"])
    return {"ok": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--simular", action="store_true", help="mostrar los cambios sin escribir nada")
    parser.add_argument("--solo", metavar="MODULO", help="instalar o actualizar solo ese módulo (instaladores de prueba)")
    parser.add_argument("--actualizar", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--restaurar", metavar="CARPETA", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.actualizar or args.restaurar:
        parches.MODO = leer_modo() or "normal"
        r = actualizar_solo() if args.actualizar else restaurar_solo(args.restaurar)
        print("RESULTADO " + json.dumps(r, ensure_ascii=False))
        return 0 if r["ok"] else 1
    reconocer()
    parches.MODO = leer_modo()
    if not parches.MODO:
        # sin modo guardado: si ya había módulos (instalador anterior), eran del modo normal
        parches.MODO = "normal" if cargar_estado()["modulos"] else "optimizado"
    if args.solo:
        return solo(args.solo, args.simular)
    while True:
        estado = cargar_estado()
        say()
        say(f"Modo: {parches.MODO}   Instalados: " + (", ".join(estado["modulos"]) or "ninguno"), "g")
        say("  1) Primera instalación (modo, paquetes básicos y módulos)")
        say("  2) Actualización (modo y módulos a la última versión)")
        say("  3) Instalar solo el menú de apps (Super+Z y botón en la barra; no cambia nada más)")
        say("  4) Instalar fondo pixel art morado rosa (con sus colores)")
        say("  5) Más opciones (quitar, simular, respaldos, comandos sudo, paquetes básicos, end-4)")
        say("  0) Salir")
        opcion = read_line("Opción: ")
        if opcion in ("2", "3", "4") and not hay_end4():
            say("Primero instala end-4: opción 1 (Primera instalación).", "a")
        elif opcion == "1":
            primera_instalacion(args.simular)
        elif opcion == "2":
            actualizacion(args.simular)
        elif opcion == "3":
            aplicar(ordenar(set(estado["modulos"]) | {"menu"}), ["menu"], args.simular)
        elif opcion == "4":
            fondo_pixel(args.simular)
        elif opcion == "5":
            mas_opciones(args.simular)
        elif opcion in ("0", ""):
            return 0

if __name__ == "__main__":
    try:
        code = main()
    except KeyboardInterrupt:
        print()
        code = 130
    if os.environ.get("LALO_ESPERAR"):
        read_line("Enter para cerrar esta ventana… ")
    sys.exit(code)
