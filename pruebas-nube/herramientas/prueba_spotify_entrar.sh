#!/bin/sh
# Prueba «Conectar» (spotify.py entrar) sin navegador real: un xdg-open falso que, como Chrome recién abierto, deja un
# proceso con la salida heredada y luego «autoriza» llamando al retorno. También: pulsar «Conectar» dos veces.
# Necesita spotify_falso.py corriendo (127.0.0.1:8799). Uso: sh prueba_spotify_entrar.sh RUTA/spotify.py
S=${1:?ruta de spotify.py}
T=$(mktemp -d)
mkdir -p "$T/bin" "$T/cfg/lalo-widgets"
printf '{"client_id": "prueba"}' > "$T/cfg/lalo-widgets/spotify.json"
cat > "$T/bin/xdg-open" <<'X'
#!/bin/sh
estado=$(printf '%s' "$1" | sed 's/.*[?&]state=\([^&]*\).*/\1/')
sleep 40 &                                   # «Chrome»: se queda con la salida estándar
[ -f "$NO_AUTORIZAR" ] || (sleep 1; curl -s "http://127.0.0.1:8767/callback?code=codigo-prueba&state=$estado" >/dev/null) &
exit 0
X
chmod +x "$T/bin/xdg-open"
export PATH="$T/bin:$PATH" XDG_CONFIG_HOME="$T/cfg" XDG_DATA_HOME="$T/datos" NO_AUTORIZAR="$T/no"
export LALO_SPOTIFY_API=http://127.0.0.1:8799/v1 LALO_SPOTIFY_CUENTAS=http://127.0.0.1:8799 no_proxy=127.0.0.1 NO_PROXY=127.0.0.1
mal=0
r=$(timeout 20 python3 "$S" entrar); echo "entrar: $r" | cut -c1-160
case "$r" in *'"sesion": true'*) echo "bien entrar" ;; *) echo "MAL entrar"; mal=1 ;; esac
# Dos veces: la primera espera (sin autorizar), la segunda la reemplaza y autoriza
rm -rf "$T/datos"; touch "$T/no"
timeout 20 python3 "$S" entrar > "$T/primera" & sleep 2; rm -f "$T/no"
r=$(timeout 20 python3 "$S" entrar); wait
echo "primera: $(cut -c1-120 "$T/primera")"
grep -q '"error"' "$T/primera" && echo "bien primera cancelada" || { echo "MAL primera"; mal=1; }
case "$r" in *'"sesion": true'*) echo "bien segunda" ;; *) echo "MAL segunda: $r"; mal=1 ;; esac
pkill -f "^sleep 40$" 2>/dev/null
rm -rf "$T"
[ $mal = 0 ] && echo "ENTRAR OK" || { echo "ENTRAR CON ERRORES"; exit 1; }
