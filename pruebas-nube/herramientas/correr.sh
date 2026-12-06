#!/bin/sh
# uso: correr.sh SEGUNDOS  (usuario lalo)
pkill -u lalo -x qs; pkill -u lalo -x quickshell; sleep 1
su lalo -c "export XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=/run/user/1000/wayland-1 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus ILLOGICAL_IMPULSE_VIRTUAL_ENV=\$HOME/.local/state/quickshell/.venv QT_QPA_PLATFORM=wayland LIBGL_ALWAYS_SOFTWARE=1 LANG=es_MX.UTF-8 HTTPS_PROXY=http://127.0.0.1:34165 https_proxy=http://127.0.0.1:34165 http_proxy=http://127.0.0.1:34165; cd ~; nohup qs -c ii > /out/qs.log 2>&1 &"
sleep ${1:-25}
