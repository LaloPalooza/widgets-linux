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


def archivos():
    lista = {f.name: f for f in sorted(AQUI.glob("*.qml"))}           # shell.qml, Abanico.qml, AjustesFondos.qml…
    for n in ("fondos.py", "paleta.py", "abrir.sh"):
        lista[n] = AQUI / n
    for f in sorted((AQUI / "shaders").glob("*.frag*")):          # fuente .frag y compilado .frag.qsb
        lista[f"shaders/{f.name}"] = f
    return lista


CABECERA = r'''#!/bin/sh
# Instalador de «Fondos de pantalla» (fondos animados e interactivos; app propia: qs -c lalo-fondos) · versión @VERSION@
# Instala en ~/.config/quickshell/lalo-fondos/, crea el lanzador en el menú de apps y, si aceptas, añade a
# ~/.config/hypr/custom/ el arranque al iniciar sesión y la regla de ventana flotante (líneas marcadas «-- lalo-fondos»).
# Sin sudo. Pregunta antes de sobrescribir o borrar (por defecto No) y respalda lo que cambia.
set -eu
VERSION="@VERSION@"
CFG="${XDG_CONFIG_HOME:-$HOME/.config}"
DEST="$CFG/quickshell/lalo-fondos"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
LANZADOR="$APPS/lalo-fondos-app.desktop"
VIEJO="$APPS/lalo-fondos.desktop"            # ícono del módulo 10 (Wallhaven), ya sin uso
EXECS="$CFG/hypr/custom/execs.lua"
REGLAS="$CFG/hypr/custom/rules.lua"
ATAJOS="$CFG/hypr/custom/keybinds.lua"
MARCA="-- lalo-fondos"
RESPALDO="$CFG/lalo-widgets/respaldos/fondos-$(date +%Y-%m-%d_%H%M%S)"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

pregunta() { printf '%s [s/N] ' "$1"; read -r r || r=""; case "$r" in s|S|si|sí|Si|Sí) return 0;; *) return 1;; esac; }
respaldar() { mkdir -p "$RESPALDO"; cp -p "$1" "$RESPALDO/$(echo "$1" | sed "s|^$HOME/||; s|/|_|g")"; }

sed '1,/^__PAQUETE__$/d' "$0" | base64 -d | tar -xzf - -C "$TMP"
cat > "$TMP/lanzador.desktop" <<FIN
[Desktop Entry]
Type=Application
Name=Fondos de pantalla
Comment=Fondos animados e interactivos (videos y shaders)
Exec=sh "$DEST/abrir.sh"
Icon=preferences-desktop-wallpaper
Categories=Settings;
FIN
ARRANQUE='hl.on("hyprland.start", function () hl.exec_cmd("LALO_FONDOS_OCULTO=1 qs -n -d -c lalo-fondos") end) '"$MARCA"
REGLA1='hl.window_rule({ match = { title = "^(Fondos de pantalla)$" }, float = true }) '"$MARCA"
REGLA2='hl.window_rule({ match = { title = "^(Fondos de pantalla)$" }, center = true }) '"$MARCA"
REGLA3='hl.layer_rule({ match = { namespace = "lalo-fondos-abanico" }, no_anim = true }) '"$MARCA"
ATAJO='hl.bind("SUPER + SHIFT + W", hl.dsp.exec_cmd("sh ~/.config/quickshell/lalo-fondos/abrir.sh alternar"), { description = "Fondos de pantalla" }) '"$MARCA"

poner_lineas() {   # archivo línea...  (añade al final las que falten)
    f="$1"; shift
    [ -f "$f" ] && respaldar "$f"
    mkdir -p "$(dirname "$f")"; touch "$f"
    for l in "$@"; do grep -qxF "$l" "$f" || printf '%s\n' "$l" >> "$f"; done
}
quitar_lineas() { [ -f "$1" ] && grep -q -- "$MARCA\$" "$1" && respaldar "$1" && sed -i "/ $MARCA\$/d" "$1" || true; }

instalar() {
    if ! command -v qs >/dev/null 2>&1; then echo "No encuentro Quickshell (qs). No se instaló nada."; return 1; fi
    [ -x "$CFG/quickshell/ii/scripts/colors/switchwall.sh" ] || echo "Aviso: no encontré switchwall.sh de end-4; los colores no seguirán al fondo."
    if command -v pacman >/dev/null 2>&1 && ! pacman -Q qt6-multimedia-ffmpeg >/dev/null 2>&1; then
        echo "Falta el motor de video de Qt (sin él los fondos de video no se ven). Ejecútalo tú:"
        echo "  sudo pacman -S --needed qt6-multimedia-ffmpeg"
    fi
    mkdir -p "$DEST/shaders" "$APPS"
    cambiados=""
    for f in $(cd "$TMP" && find *.qml fondos.py paleta.py abrir.sh shaders -type f); do
        if [ -f "$DEST/$f" ] && ! cmp -s "$TMP/$f" "$DEST/$f"; then respaldar "$DEST/$f"; cambiados="$cambiados $f"; fi
        cp "$TMP/$f" "$DEST/$f"
    done
    [ -n "$cambiados" ] && echo "Actualizado (versión anterior respaldada en $RESPALDO):$cambiados"
    chmod +x "$DEST/fondos.py" "$DEST/paleta.py" "$DEST/abrir.sh"
    cmp -s "$TMP/lanzador.desktop" "$LANZADOR" 2>/dev/null || { [ -f "$LANZADOR" ] && respaldar "$LANZADOR"; cp "$TMP/lanzador.desktop" "$LANZADOR"; }
    echo "Instalado en $DEST. Lanzador: «Fondos de pantalla» en el menú de apps."
    if [ -f "$VIEJO" ]; then
        pregunta "Hay otro ícono «Fondos de pantalla» (el del módulo 10, ya sin uso). ¿Quitarlo? (se respalda)" \
            && respaldar "$VIEJO" && rm -f "$VIEJO" && echo "  quitado"
    fi
    if ! grep -qF -- "$MARCA" "$EXECS" 2>/dev/null; then
        echo "Para que el fondo animado vuelva al iniciar sesión hay que añadir una línea a $EXECS"
        echo "  $ARRANQUE"
        pregunta "¿Añadirla? (se respalda el archivo)" && poner_lineas "$EXECS" "$ARRANQUE" && echo "  añadida"
    fi
    if ! grep -qF -- "$MARCA" "$REGLAS" 2>/dev/null; then
        pregunta "¿Añadir a $REGLAS la regla para que la ventana salga flotante y centrada?" && poner_lineas "$REGLAS" "$REGLA1" "$REGLA2" "$REGLA3" && echo "  añadida"
    elif ! grep -qF "lalo-fondos-abanico" "$REGLAS" 2>/dev/null; then
        poner_lineas "$REGLAS" "$REGLA3" && echo "Añadida a $REGLAS la regla de la interfaz abanico (sin animación de Hyprland; respaldado)."
    fi
    if ! grep -qF "lalo-fondos/abrir.sh alternar" "$ATAJOS" 2>/dev/null; then
        echo "Atajo propuesto: Super+Shift+W abre o cierra la app (libre en end-4 y en la colección). Línea para $ATAJOS:"
        echo "  $ATAJO"
        pregunta "¿Añadirla? (se respalda el archivo)" && poner_lineas "$ATAJOS" "$ATAJO" && echo "  añadida"
    fi
    if [ -d "$CFG/quickshell/ii/modules/ii/fondos" ]; then
        echo "Nota: sigue instalado el módulo 10 (Fondos, Wallhaven) del instalador de widgets. Ya no hace falta:"
        echo "      quítalo con ese instalador, opción 3 «Quitar módulos», número 10."
    fi
    if [ -n "$cambiados" ] && pgrep -f '^qs .*-c lalo-fondos$' >/dev/null 2>&1; then
        pregunta "La app está corriendo con la versión anterior. ¿Reiniciarla ahora?" \
            && { qs kill -c lalo-fondos >/dev/null 2>&1; pkill -f '^qs .*-c lalo-fondos$' 2>/dev/null; sleep 0.5
                 LALO_FONDOS_OCULTO=1 qs -n -d -c lalo-fondos >/dev/null 2>&1; }
    fi
    if pregunta "¿Abrir ahora?"; then
        sh "$DEST/abrir.sh"
    fi
}

quitar() {
    echo "Se borrarán $DEST y $LANZADOR, y las líneas «$MARCA» de hypr/custom. Tus videos descargados no se tocan."
    pregunta "¿Seguir?" || { echo "No se borró nada."; return 0; }
    qs kill -c lalo-fondos >/dev/null 2>&1 || true
    for f in $(cd "$DEST" 2>/dev/null && find . -type f | sed 's|^\./||'); do respaldar "$DEST/$f"; done
    rm -rf "$DEST"
    [ -f "$LANZADOR" ] && respaldar "$LANZADOR" && rm -f "$LANZADOR"
    quitar_lineas "$EXECS"; quitar_lineas "$REGLAS"; quitar_lineas "$ATAJOS"
    echo "Quitado (respaldo en $RESPALDO). El fondo vuelve a ser la imagen de end-4."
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
        for nombre, origen in archivos().items():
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
