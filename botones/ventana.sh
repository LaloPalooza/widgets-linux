#!/bin/sh
# Botones de la barra de título (hyprbars): cerrar | maximizar | minimizar | restaurar DIRECCIÓN
# Hyprland no tiene "minimizar": la ventana pasa al espacio especial «minimizadas»; al minimizarla otra vez
# (o con «restaurar») vuelve al escritorio que estás viendo.
d() { hyprctl dispatch "$1" >/dev/null; }
case "$1" in
    cerrar) d 'hl.dsp.window.close()' ;;
    maximizar) d 'hl.dsp.window.fullscreen({ mode = "maximized", action = "toggle" })' ;;
    minimizar|restaurar)
        if [ "$1" = restaurar ] && [ -n "${2:-}" ]; then
            dir=$2; case "$dir" in 0x*) ;; *) dir="0x$dir" ;; esac
            d "hl.dsp.focus({ window = \"address:$dir\" })"
        fi
        esp=$(hyprctl activewindow -j | sed -n 's/.*"name": *"\(special:[^"]*\)".*/\1/p' | head -1)
        if [ "$esp" = "special:minimizadas" ] || [ "$1" = restaurar ]; then
            ws=$(hyprctl monitors -j | python3 -c 'import json,sys; m=[x for x in json.load(sys.stdin) if x["focused"]][0]; print(m["activeWorkspace"]["id"])')
            d "hl.dsp.window.move({ workspace = \"$ws\", follow = true })"
            hyprctl monitors -j | grep -q '"name": "special:minimizadas"' && d 'hl.dsp.workspace.toggle_special("minimizadas")'
        else
            d 'hl.dsp.window.move({ workspace = "special:minimizadas", follow = false })'
        fi ;;
    *) echo "uso: ventana.sh cerrar|maximizar|minimizar|restaurar [DIRECCIÓN]"; exit 2 ;;
esac
