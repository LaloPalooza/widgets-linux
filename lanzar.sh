#!/bin/sh
# Abre el instalador de la colección en una terminal. No cierra ningún programa.
DIR=$(dirname "$(readlink -f "$0")")
export LALO_ESPERAR=1
T="Instalador de widgets de Lalo"
P="$DIR/instalar.py"
A="$*"                                   # p. ej. --solo asistente (instaladores de prueba)
if command -v kitty >/dev/null; then exec kitty --title "$T" python3 "$P" $A
elif command -v foot >/dev/null; then exec foot --title "$T" python3 "$P" $A
elif command -v alacritty >/dev/null; then exec alacritty --title "$T" -e python3 "$P" $A
elif command -v konsole >/dev/null; then exec konsole -e python3 "$P" $A
elif command -v gnome-terminal >/dev/null; then exec gnome-terminal --title "$T" -- python3 "$P" $A
elif command -v xterm >/dev/null; then exec xterm -T "$T" -e python3 "$P" $A
fi
notify-send "$T" "No encontré una terminal (kitty, foot, alacritty, konsole…)" 2>/dev/null
echo "No encontré una terminal. Ejecuta: python3 $P" >&2
exit 1
