#!/bin/sh
# Pasa todas las órdenes de spotify.py contra spotify_falso.py (debe estar corriendo) y falla si alguna da error.
# Uso: sh prueba_spotify.sh [RUTA/spotify.py]   (solo pruebas en la nube; no se instala)
S=${1:-$HOME/.config/lalo-widgets/spotify.py}
export LALO_SPOTIFY_API=http://127.0.0.1:8799/v1 no_proxy=127.0.0.1 NO_PROXY=127.0.0.1
mal=0
for o in "estado" "fila" "playlists" "playlist gusta" "playlist p1" "buscar bad" "reproducir spotify:track:t002 gusta" \
         "reproducir gusta" "reproducir spotify:track:t006 spotify:playlist:p1" "encolar spotify:track:t003" "saltar 1" \
         "agregar p2 spotify:track:t003" "quitar p2 spotify:track:t003" "gusta spotify:track:t003" \
         "megusta spotify:track:t003 1" "megusta spotify:track:t003 0" "aleatorio normal" "aleatorio apagado" "dispositivos"; do
    r=$(python3 "$S" $o 2>&1)
    case "$r" in *'"error"'*|*Traceback*) echo "MAL  $o → $r"; mal=1 ;; *) echo "bien $o" ;; esac
done
# Errores esperados
python3 "$S" aleatorio inteligente | grep -q '"codigo": "inteligente"' && echo "bien aleatorio inteligente (rechazado)" || { echo "MAL aleatorio inteligente"; mal=1; }
python3 "$S" playlist | grep -q "Faltan datos" && echo "bien faltan datos" || { echo "MAL faltan datos"; mal=1; }
[ $mal = 0 ] && echo "SPOTIFY OK" || { echo "SPOTIFY CON ERRORES"; exit 1; }
