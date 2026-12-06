# uso: uno.sh SHADER  (como lalo) — arranca la app oculta con ese shader
export XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 LIBGL_ALWAYS_SOFTWARE=1
cd ~
for p in $(pgrep -x qs); do tr "\0" " " < /proc/$p/cmdline | grep -q lalo-fondos && kill $p; done
sleep 2
printf '{"tipo":"shader","ruta":"%s","titulo":"%s"}' "$1" "$1" > ~/.config/lalo-widgets/fondo-animado.json
LALO_FONDOS_OCULTO=1 qs -n -d -c lalo-fondos >/dev/null 2>&1
