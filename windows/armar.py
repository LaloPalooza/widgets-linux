#!/usr/bin/env python3
"""Arma la interfaz para Windows: end-4 + la colección (lo mismo que instala Linux) + los ajustes de windows/.

  armar.py DOTS SALIDA [normal|optimizado]     DOTS = carpeta dots/ de end-4 en el commit 21733c3
Deja SALIDA/qs (el QML con sus qmldir) y SALIDA/config (lo que en Linux va en ~/.config)."""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent

# Los módulos de instalar.py que tienen sentido en Windows. Fuera: actualizador (pacman), pozolphone (KDE Connect por D-Bus),
# botones e iconos (cosas de Hyprland y GTK) y asistente (Luna todavía no se empaqueta).
MODULOS = ["apariencia", "sistema", "multimedia", "ecualizador", "terminal", "noticias", "fotos", "ola", "tareas", "menu", "fondos", "spotify", "mascota",
           "lateral"]

# (archivo, texto, reemplazo): cambios que solo valen en Windows. Si un texto no aparece, se detiene.
FONDOS = "../config/quickshell/lalo-fondos/shell.qml"
CAMBIOS = [
    ("modules/common/Directories.qml", "StandardPaths.standardLocations(StandardPaths.ConfigLocation)[0]", '"file://" + Quickshell.env("XDG_CONFIG_HOME")'),
    ("modules/common/Directories.qml", "StandardPaths.standardLocations(StandardPaths.StateLocation)[0]", '"file://" + Quickshell.env("XDG_STATE_HOME") + "/quickshell"'),
    ("modules/common/Directories.qml", "StandardPaths.standardLocations(StandardPaths.CacheLocation)[0]", '"file://" + Quickshell.env("XDG_CACHE_HOME") + "/quickshell"'),
    ("modules/common/Directories.qml", "StandardPaths.standardLocations(StandardPaths.GenericCacheLocation)[0]", '"file://" + Quickshell.env("XDG_CACHE_HOME")'),
    ("services/SystemInfo.qml", 'default: distroIcon = "linux-symbolic"', 'default: distroIcon = "microsoft-symbolic"'),
    # Direcciones bien formadas con C:
    ("modules/ii/lalo/Desenfoque.qml", '"file://" + d.ruta', '"file:///" + d.ruta.replace(/\\\\/g, "/")'),
    ("modules/ii/fotos/FotosState.qml", '"file://" + ruta.split', '"file:///" + ruta.split'),
    ("modules/common/Directories.qml", 'tempImages: "/tmp', 'tempImages: Quickshell.env("LALO_TMP") + "'),
    ("modules/common/Directories.qml", 'screenshotTemp: "/tmp', 'screenshotTemp: Quickshell.env("LALO_TMP") + "'),
    ("modules/common/Directories.qml", "trimFileProtocol(`/tmp/", "trimFileProtocol(`${Quickshell.env(\"LALO_TMP\")}/"),
    ("services/Brightness.qml", 'screenshotDir: "/tmp', 'screenshotDir: Quickshell.env("LALO_TMP") + "'),
    ("services/Wallpapers.qml", "Qt.resolvedUrl(`${Directories.pictures}/Wallpapers`)", '"file:///C:/Windows/Web/Wallpaper"'),
    (FONDOS, 'source: "file://" + modelData', 'source: "file:///" + modelData.replace(/^\\//, "")'),
    (FONDOS, "saveToFile(archivo)", 'saveToFile(Qt.url("file://" + archivo))'),
    # Dock de abajo: el icono aparece aunque la lista de apps llegue después, y la tachuela se recuerda
    ("modules/ii/dock/DockAppButton.qml", "iconPath(AppSearch.guessIcon(appToplevel.appId)", "iconPath(root.desktopEntry?.icon || AppSearch.guessIcon(appToplevel.appId)"),
    ("modules/ii/dock/Dock.qml", "onClicked: root.pinned = !root.pinned", "onClicked: Config.options.dock.pinnedOnStartup = !Config.options.dock.pinnedOnStartup"),
    # El fondo lo pinta Windows (así siguen los iconos del escritorio y su clic derecho); aquí solo quedan los widgets
    ("modules/ii/background/Background.qml", "source: bgRoot.wallpaperSafetyTriggered ? \"\" : bgRoot.wallpaperPath", 'source: ""'),
    ("modules/ii/background/Background.qml", "        exclusionMode: ExclusionMode.Ignore\n",
     "        exclusionMode: ExclusionMode.Ignore\n        mask: Region { regions: [Region { item: cargaClima.item }, Region { item: cargaReloj.item }] }\n"),
    ("modules/ii/background/Background.qml", "FadeLoader {\n                    shown: Config.options.background.widgets.weather.enable",
     "FadeLoader {\n                    id: cargaClima\n                    shown: Config.options.background.widgets.weather.enable"),
    ("modules/ii/background/Background.qml", "FadeLoader {\n                    shown: Config.options.background.widgets.clock.enable",
     "FadeLoader {\n                    id: cargaReloj\n                    shown: Config.options.background.widgets.clock.enable"),
]


def qmldir(raiz):
    for d in [raiz, *[p for p in raiz.rglob("*") if p.is_dir()]]:
        qml = sorted(p for p in d.glob("*.qml") if p.stem[0].isupper())
        if not qml:
            continue
        lineas = ["module " + ".".join(["qs", *d.relative_to(raiz).parts])]
        for p in qml:
            uno = re.search(r"^\s*pragma\s+Singleton", p.read_text(encoding="utf-8"), re.M)
            lineas.append(f"{'singleton ' if uno else ''}{p.stem} 1.0 {p.name}")
        (d / "qmldir").write_text("\n".join(lineas) + "\n", encoding="utf-8")


def main(dots, salida, modo="normal"):
    salida = Path(salida)
    if salida.exists():
        shutil.rmtree(salida)
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([sys.executable, str(REPO / "pruebas-nube/herramientas/montar.py"), str(REPO), str(dots), t, ",".join(MODULOS)], check=True,
                       stdout=subprocess.DEVNULL)
        cfg = Path(t) / ".config"
        shutil.copytree(cfg / "quickshell/ii", salida / "qs", ignore=shutil.ignore_patterns("__pycache__", "*.sh"))
        for n in ("lalo-widgets", "quickshell/lalo-fondos", "quickshell/lalo-musica", "matugen/templates/colors.json"):
            o, d = cfg / n, salida / "config" / n
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(o, d, ignore=shutil.ignore_patterns("__pycache__")) if o.is_dir() else shutil.copyfile(o, d)
    shutil.copyfile(REPO / "fondos-app/paleta.py", AQUI / "guiones/apoyo/paleta.py")      # mismos esquemas que Linux
    qs = salida / "qs"
    for d in (qs / "modules/waffle").iterdir():           # la otra familia de paneles no se usa; el calendario sí ocupa «looks»
        if d.name != "looks":
            shutil.rmtree(d) if d.is_dir() else d.unlink()
    (qs / "panelFamilies/WaffleFamily.qml").unlink(missing_ok=True)
    s = qs / "shell.qml"
    x = s.read_text(encoding="utf-8")
    x, n = re.subn(r"\n\s*PanelFamilyLoader \{\s*identifier: \"waffle\".*?\n    \}\n", "\n", x, flags=re.S)
    if n != 1:
        raise SystemExit("shell.qml: no encontré la familia waffle")
    s.write_text(x, encoding="utf-8")
    for archivo, a, b in CAMBIOS:
        p = qs / archivo
        x = p.read_text(encoding="utf-8")
        if a not in x:
            raise SystemExit(f"{archivo}: ya no aparece «{a[:60]}»")
        p.write_text(x.replace(a, b), encoding="utf-8")
    for p in (AQUI / "cambios").rglob("*"):              # archivos completos que cambian en Windows
        if p.is_file():
            d = qs / p.relative_to(AQUI / "cambios")
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, d)
    (salida / "config/lalo-widgets/modo").write_text("optimizado\n")       # vidrio prerenderizado
    (salida / "config/lalo-widgets/variante").write_text(modo + "\n")
    qmldir(qs)
    print("Interfaz armada en", salida)


if __name__ == "__main__":
    main(*sys.argv[1:])
