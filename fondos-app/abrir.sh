#!/bin/sh
# Abre la ventana de «Fondos de pantalla». Si la app no corre o no responde, la (re)inicia.
timeout 3 qs -c lalo-fondos ipc call fondos open >/dev/null 2>&1 && exit 0
timeout 3 qs kill -c lalo-fondos >/dev/null 2>&1
pkill -9 -f '^qs .*-c lalo-fondos$' 2>/dev/null && sleep 0.5      # instancia colgada que no responde a qs kill
exec qs -n -d -c lalo-fondos
