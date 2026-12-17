#!/bin/sh
# Abre la app «Música» (qs -c lalo-musica). «abrir-musica.sh buscar TEXTO» la abre buscando eso.
if [ "$1" = buscar ] && [ -n "$2" ]; then orden="buscar"; arg="$2"; else orden=abrir; arg=""; fi
if [ -n "$arg" ]; then timeout 3 qs -c lalo-musica ipc call musica "$orden" "$arg" >/dev/null 2>&1 && exit 0
else timeout 3 qs -c lalo-musica ipc call musica abrir >/dev/null 2>&1 && exit 0; fi
timeout 3 qs kill -c lalo-musica >/dev/null 2>&1
qs -n -d -c lalo-musica >/dev/null 2>&1
[ -z "$arg" ] && exit 0
for _ in 1 2 3 4 5 6 7 8 9 10; do
    sleep 0.5
    timeout 3 qs -c lalo-musica ipc call musica "$orden" "$arg" >/dev/null 2>&1 && exit 0
done
