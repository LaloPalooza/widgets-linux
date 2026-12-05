#!/bin/sh
# Uso: ventanas.sh clasicas|desplazables|alternar   (va en ~/.config/lalo-widgets/)
dir="${XDG_CONFIG_HOME:-$HOME/.config}/lalo-widgets"
file="$dir/ventanas"
mode="$1"
if [ "$mode" = alternar ]; then
    if [ "$(cat "$file" 2>/dev/null)" = desplazables ]; then mode=clasicas; else mode=desplazables; fi
fi
case "$mode" in
    clasicas|desplazables) ;;
    *) echo "uso: $0 clasicas|desplazables|alternar" >&2; exit 2 ;;
esac
mkdir -p "$dir" && echo "$mode" > "$file" || exit 1
hyprctl reload >/dev/null || exit 1
notify-send -a Hyprland "Ventanas" "Modo $mode" 2>/dev/null || true
