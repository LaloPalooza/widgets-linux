#!/usr/bin/env python3
"""Genera dist/lalo-widgets-instalador.sh: un solo archivo que se descarga y se abre con
    sh ~/Descargas/lalo-widgets-instalador.sh
Lleva dentro el instalador y los módulos (sin *DesktopWidget.qml)."""
import hashlib
import base64, io, subprocess, sys, tarfile, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ARCHIVOS = ["parches.py", "instalar.py", "lanzar.sh", "LEEME.md", "sudo-al-final.txt", "barra/StyledPopup.qml",
            "novedades/novedades.py", "seguridad/seguridad.py", "seguridad/catalogo.json", "comun/*.qml", "comun/desenfoque.py", "comun/rendimiento.py", "ajustes/qml/*.qml", "sistema/qml/*.qml", "sistema/sistema.py",
            "multimedia/qml/*.qml", "multimedia/lyrics.py", "ecualizador/qml/*.qml", "ecualizador/eq.py",
            "ecualizador/rta.py", "ecualizador/lalo-eq.service", "terminal/qml/*.qml", "terminal/term.py", "noticias/qml/*.qml", "noticias/noticias.py",
            "ventanas/lalo-ventanas.lua", "ventanas/ventanas.sh",
            "fotos/qml/*.qml", "fotos/fotos.py", "ola/qml/*.qml", "ola/qml/*.qsb", "ola/ola-cava.conf", "ola/ola-cava-normal.conf",
            "tareas/qml/*.qml", "tareas/tareas.py", "menu/qml/*.qml", "botones/lalo-botones.lua", "botones/ventana.sh", "rosa/rosa.py",
            "fondos-app/*.qml", "fondos-app/fondos.py", "fondos-app/paleta.py", "fondos-app/abrir.sh", "fondos-app/shaders/*", "chrome/chrome-flags.conf", "actualizador/qml/*.qml", "actualizador/*.py",
            "actualizador/*.sh", "actualizador/*.service", "actualizador/*.timer", "actualizador/*.rules",
            "pozolphone/qml/*.qml", "pozolphone/app/shell.qml", "pozolphone/pozolphone.py", "pozolphone/abrir.sh",
            "pozolphone/panel*", "pozolphone/lalo-pozolphone.service",
            "spotify/qml/*.qml", "spotify/spotify.py", "spotify/LEEME-spotify.html",
            "spotify/app/shell.qml", "spotify/musica.py", "spotify/abrir-musica.sh", "mascota/qml/*.qml", "mascota/mascota.py", "mascota/mascota_vida.py", "mascota/compartido/*.json",
            "lateral/qml/*.qml"]
# Luna (asistente/) todavía NO va en el paquete grande: el instalador oculta los módulos cuyos archivos no vienen.
# `python3 empaquetar.py --luna` genera aparte dist/lalo-luna-prueba.sh (todo + Luna; al abrirlo instala solo Luna).
LUNA = ["asistente/qml/*.qml", "asistente/luna.py", "asistente/*.sh", "asistente/*.service", "asistente/voz/marlene/*"]


def version(archivos):
    """Fecha + huella del contenido: cambia siempre que cambie un archivo (antes usaba el commit y dos paquetes
    distintos podían llevar la misma versión; el instalador ya copiado creía estar «al día» y no se actualizaba)."""
    h = hashlib.sha256()
    for patron in archivos:
        for f in sorted(AQUI.glob(patron)):
            h.update(f.relative_to(AQUI).as_posix().encode() + b"\0" + f.read_bytes())
    return time.strftime("%Y-%m-%d") + "+" + h.hexdigest()[:8]


def paquete(ver, archivos):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", compresslevel=9) as tar:
        def add(name, data, mode=0o644):
            info = tarfile.TarInfo("instalador/" + name)
            info.size, info.mode, info.mtime = len(data), mode, 0
            tar.addfile(info, io.BytesIO(data))
        add("VERSION", (ver + "\n").encode())
        add("NUMERO", f"{int(time.time())}\n".encode())
        for patron in archivos:
            for f in sorted(AQUI.glob(patron)):
                if f.name != "DesktopWidget.qml" and f.name.endswith("DesktopWidget.qml"):
                    continue
                rel = f.relative_to(AQUI).as_posix()
                add(rel, f.read_bytes(), 0o755 if f.suffix in (".sh", ".py") else 0o644)
    return base64.encodebytes(buf.getvalue()).decode()


CABECERA = r'''#!/bin/sh
# Instalador de la colección de widgets de Lalo · versión @VERSION@
# Uso (fish o bash):   sh ~/Descargas/lalo-widgets-instalador.sh
# 1) Copia el instalador a ~/.local/share/lalo-widgets/instalador
# 2) Crea el lanzador «Instalador de widgets de Lalo» en el menú de apps
# 3) Lo abre. Este archivo no cambia nada más: el instalador pregunta antes de cada paso
#    (en un CachyOS recién instalado con KDE, «Primera instalación» instala primero end-4 y luego la colección).
set -eu
VERSION="@VERSION@"
DATOS="${XDG_DATA_HOME:-$HOME/.local/share}"
DEST="$DATOS/lalo-widgets/@CARPETA@"
APPS="$DATOS/applications"
LANZADOR="$APPS/lalo-widgets-instalador.desktop"
pregunta() { printf '%s [s/N] ' "$1"; read r || r=""; case "$r" in s|S|si|sí|Si|Sí|y|Y) return 0;; *) return 1;; esac; }
for c in python3 tar base64; do command -v "$c" >/dev/null || { echo "Falta $c" >&2; exit 1; }; done

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
sed '1,/^__PAQUETE__$/d' "$0" | base64 -d | tar -xzf - -C "$TMP"

if [ ! -d "$DEST" ]; then
    mkdir -p "$(dirname "$DEST")"
    cp -r "$TMP/instalador" "$DEST"
    echo "Instalador copiado en $DEST"
elif diff -rq -x __pycache__ -x NUMERO "$TMP/instalador" "$DEST" >/dev/null 2>&1; then
    echo "El instalador ya está al día ($VERSION)."
else
    echo "Ya hay un instalador en $DEST (versión $(cat "$DEST/VERSION" 2>/dev/null || echo '?'))."
    echo "Si respondes que no, se instala la versión anterior (sin los cambios nuevos)."
    if pregunta "¿Reemplazarlo por la versión $VERSION? (el anterior se guarda al lado)"; then
        mv "$DEST" "$DEST.anterior-$(date +%Y%m%d-%H%M%S)"
        cp -r "$TMP/instalador" "$DEST"
        echo "Instalador actualizado."
    else
        echo "Se conserva el instalador que ya tenías."
    fi
fi

if [ "@LANZADOR@" = si ]; then
mkdir -p "$APPS"
cat > "$TMP/lanzador.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=Instalador de widgets de Lalo
Comment=Instalar, actualizar o quitar la colección de widgets
Exec=sh "$DEST/lanzar.sh"
Icon=system-software-install
Terminal=false
Categories=Settings;
FIN
if [ ! -f "$LANZADOR" ]; then
    cp "$TMP/lanzador.desktop" "$LANZADOR"
    echo "Lanzador creado: «Instalador de widgets de Lalo» en el menú de apps."
elif ! cmp -s "$TMP/lanzador.desktop" "$LANZADOR"; then
    if pregunta "Ya existe el lanzador y es distinto. ¿Sobrescribirlo?"; then cp "$TMP/lanzador.desktop" "$LANZADOR"; fi
fi
fi

if [ -t 0 ] && [ -t 1 ]; then
    exec python3 "$DEST/instalar.py" @ARGS@      # ya estás en una terminal
else
    exec sh "$DEST/lanzar.sh" @ARGS@             # abierto con doble clic: abre una terminal
fi
exit 0
__PAQUETE__
'''


def main():
    if "--luna" in sys.argv:
        # carpeta propia y sin lanzador: no reemplaza el instalador grande ni su entrada en el menú
        archivos, salida, args = ARCHIVOS + LUNA, AQUI / "dist/lalo-luna-prueba.sh", "--solo asistente"
        carpeta, lanzador = "luna-prueba", "no"
        ver = version(archivos) + "-luna"
    else:
        archivos, salida, args = ARCHIVOS, AQUI / "dist/lalo-widgets-instalador.sh", ""
        carpeta, lanzador = "instalador", "si"
        ver = version(archivos)
    salida.parent.mkdir(exist_ok=True)
    cabecera = CABECERA.replace("@VERSION@", ver).replace("@CARPETA@", carpeta).replace("@LANZADOR@", lanzador)
    if "--luna" in sys.argv:
        cabecera = cabecera.replace("# Instalador de la colección de widgets de Lalo", "# Instalador DE PRUEBA de Luna (solo instala Luna)", 1) \
                           .replace("lalo-widgets-instalador.sh", "lalo-luna-prueba.sh", 1) \
                           .replace(cabecera[cabecera.index("# 1) Copia"):cabecera.index("set -eu")],
                                    "# 1) Copia el instalador (con Luna) a ~/.local/share/lalo-widgets/luna-prueba, aparte del grande\n"
                                    "# 2) Instala solo Luna sobre end-4 y la colección, preguntando antes y con respaldo (sin lanzador)\n", 1)
    salida.write_text(cabecera.replace(" @ARGS@", " " + args if args else "")
                      + paquete(ver, archivos))
    salida.chmod(0o755)
    print(salida, ver, f"{salida.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
