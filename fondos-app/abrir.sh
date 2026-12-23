#!/bin/sh
# Abre la app «Fondos de pantalla» con la interfaz elegida en sus ajustes (abanico o clásica).
#   abrir.sh            abre (lanzador del menú de apps)
#   abrir.sh alternar   abre o cierra (atajo Super+Shift+W)
# Si la app no corre o no responde, la (re)inicia y se abre sola.
orden=open
[ "$1" = alternar ] && orden=toggle
timeout 3 qs -c lalo-fondos ipc call fondos "$orden" >/dev/null 2>&1 && exit 0
timeout 3 qs kill -c lalo-fondos >/dev/null 2>&1
pkill -9 -f '^qs .*-c lalo-fondos$' 2>/dev/null && sleep 0.5      # instancia colgada que no responde a qs kill
exec qs -n -d -c lalo-fondos
