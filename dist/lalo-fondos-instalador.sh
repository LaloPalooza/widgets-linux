#!/bin/sh
# Instalador de «Fondos de pantalla» (app independiente: qs -c lalo-fondos) · versión 2026-12-06+5c8877a5
# Instala en ~/.config/quickshell/lalo-fondos/ y crea el lanzador en el menú de apps. Sin sudo.
# Pregunta antes de sobrescribir o borrar (por defecto No) y respalda lo que reemplaza.
set -eu
VERSION="2026-12-06+5c8877a5"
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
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
PLb00iBOQT2W2EpQ8Zfm4+gCdMV727It27It27It27It27It27It27It27It27It27It27It27It
27It27It27It27It27It27It27Itv+by/98Y6VcAeAAA
