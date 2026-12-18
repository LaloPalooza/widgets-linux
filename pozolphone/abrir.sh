#!/bin/sh
# Abre la app PozolPhone (qs -c pozolphone). «abrir.sh hilo N» abre esa conversación de SMS.
if [ "$1" = hilo ] && [ -n "$2" ]; then orden="hilo $2"; else orden=abrir; fi
timeout 3 qs -c pozolphone ipc call pozol $orden >/dev/null 2>&1 && exit 0
timeout 3 qs kill -c pozolphone >/dev/null 2>&1
qs -n -d -c pozolphone >/dev/null 2>&1
[ "$orden" = abrir ] && exit 0
for _ in 1 2 3 4 5 6 7 8 9 10; do
    sleep 0.5
    timeout 3 qs -c pozolphone ipc call pozol $orden >/dev/null 2>&1 && exit 0
done
