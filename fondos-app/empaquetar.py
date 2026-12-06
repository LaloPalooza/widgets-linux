#!/usr/bin/env python3
"""Genera dist/lalo-fondos-instalador.sh: instalador de un solo archivo de la app Fondos de pantalla.
Uso en la laptop: sh ~/Descargas/lalo-fondos-instalador.sh"""
import base64
import hashlib
import io
import tarfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ARCHIVOS = {"shell.qml": AQUI / "shell.qml", "fondos.py": AQUI.parent / "fondos/fondos.py"}   # el motor es el mismo del módulo

CABECERA = r'''#!/bin/sh
# Instalador de «Fondos de pantalla» (app independiente: qs -c lalo-fondos) · versión @VERSION@
# Instala en ~/.config/quickshell/lalo-fondos/ y crea el lanzador en el menú de apps. Sin sudo.
# Pregunta antes de sobrescribir o borrar (por defecto No) y respalda lo que reemplaza.
set -eu
VERSION="@VERSION@"
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"
DEST="$CFG/quickshell/lalo-fondos"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
LANZADOR="$APPS/lalo-fondos-app.desktop"
RESPALDO="$CFG/lalo-widgets/respaldos/fondos-$(date +%Y-%m-%d_%H%M%S)"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

pregunta() { printf '%s [s/N] ' "$1"; read -r r || r=""; case "$r" in s|S|si|sí|Si|Sí) return 0;; *) return 1;; esac; }

sed '1,/^__PAQUETE__$/d' "$0" | base64 -d | tar -xzf - -C "$TMP"
cat > "$TMP/lanzador.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=Fondos de pantalla
Comment=Buscar, previsualizar y aplicar fondos (Wallhaven)
Exec=sh -c "qs -c lalo-fondos ipc call fondos open >/dev/null 2>&1 || qs -n -d -c lalo-fondos"
Icon=preferences-desktop-wallpaper
Categories=Settings;
FIN

respaldar() { mkdir -p "$RESPALDO"; cp -p "$1" "$RESPALDO/"; echo "  respaldo: $RESPALDO/$(basename "$1")"; }

instalar() {
    if ! command -v qs >/dev/null 2>&1; then echo "No encuentro Quickshell (qs). No se instaló nada."; return 1; fi
    [ -x "$CFG/quickshell/ii/scripts/colors/switchwall.sh" ] || echo "Aviso: no encontré switchwall.sh de end-4; «Aplicar» dará error."
    mkdir -p "$DEST" "$APPS"
    for f in shell.qml fondos.py; do
        if [ -f "$DEST/$f" ] && ! cmp -s "$TMP/$f" "$DEST/$f"; then
            if pregunta "Ya existe $DEST/$f y es distinto. ¿Sobrescribirlo? (se respalda)"; then respaldar "$DEST/$f"; else echo "  se deja: $f"; continue; fi
        fi
        cp "$TMP/$f" "$DEST/$f"
    done
    chmod +x "$DEST/fondos.py"
    if [ -f "$LANZADOR" ] && ! cmp -s "$TMP/lanzador.desktop" "$LANZADOR"; then
        if pregunta "El lanzador ya existe y es distinto. ¿Sobrescribirlo? (se respalda)"; then respaldar "$LANZADOR"; cp "$TMP/lanzador.desktop" "$LANZADOR"; fi
    else
        cp "$TMP/lanzador.desktop" "$LANZADOR"
    fi
    echo "Instalado. Ábrelo desde el menú de apps: «Fondos de pantalla»."
    if [ -d "$CFG/quickshell/ii/modules/ii/fondos" ]; then
        echo "Nota: sigue instalado el módulo 10 (Fondos) del instalador de widgets. Ya no hace falta: quítalo con"
        echo "      ese instalador, opción 3 «Quitar módulos», número 10."
    fi
    if pregunta "¿Abrir ahora?"; then
        qs -c lalo-fondos ipc call fondos open >/dev/null 2>&1 || qs -n -d -c lalo-fondos
    fi
}

quitar() {
    echo "Se borrarán $DEST (shell.qml, fondos.py) y $LANZADOR. Tus fondos descargados no se tocan."
    pregunta "¿Seguir?" || { echo "No se borró nada."; return 0; }
    for f in "$DEST/shell.qml" "$DEST/fondos.py" "$LANZADOR"; do [ -f "$f" ] && respaldar "$f" && rm -f "$f"; done
    rmdir "$DEST" 2>/dev/null || true
    echo "Quitado."
}

echo "Fondos de pantalla · instalador $VERSION"
echo "  1) Instalar o actualizar"
echo "  2) Quitar"
echo "  0) Salir"
printf 'Opción: '; read -r op || op=0
case "$op" in 1) instalar;; 2) quitar;; *) echo "Nada que hacer.";; esac
exit 0
__PAQUETE__
'''


def main():
    h = hashlib.sha256()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz", compresslevel=9) as tar:
        for nombre, origen in ARCHIVOS.items():
            data = origen.read_bytes()
            h.update(nombre.encode() + b"\0" + data)
            info = tarfile.TarInfo(nombre)
            info.size, info.mode, info.mtime = len(data), 0o644, 0
            tar.addfile(info, io.BytesIO(data))
    ver = time.strftime("%Y-%m-%d") + "+" + h.hexdigest()[:8]
    salida = AQUI.parent / "dist/lalo-fondos-instalador.sh"
    salida.parent.mkdir(exist_ok=True)
    salida.write_text(CABECERA.replace("@VERSION@", ver) + base64.encodebytes(buf.getvalue()).decode())
    print(salida, ver, f"{salida.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
