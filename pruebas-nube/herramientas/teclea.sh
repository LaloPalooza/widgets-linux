#!/bin/sh
# teclea.sh "texto" [espera]: escribe en la ventana enfocada y pulsa Enter (una sola llamada a wtype)
su lalo -c "XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 wtype -d 40 ' $1' -k Return" 2>&1
sleep ${2:-2}
