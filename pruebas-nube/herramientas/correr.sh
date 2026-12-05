#!/bin/sh
# uso: correr.sh USUARIO SEGUNDOS NOMBRE
u=$1; t=$2; n=$3
pkill -u $u -x qs; pkill -u $u -x quickshell
su $u -c "export XDG_RUNTIME_DIR=/run/user/\$(id -u) WAYLAND_DISPLAY=/run/user/1000/wayland-1 QT_QPA_PLATFORM=wayland LIBGL_ALWAYS_SOFTWARE=1 LANG=es_MX.UTF-8; cd ~; nohup qs -c ii > /out/qs-$n.log 2>&1 &"
sleep $t
su lalo -c "XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 grim /out/$n.png"
