#!/bin/sh
# Pila de audio del usuario lalo: dbus + pipewire + wireplumber + pipewire-pulse + salida nula
export XDG_RUNTIME_DIR=/run/user/1000
cd ~
[ -S $XDG_RUNTIME_DIR/bus ] || dbus-daemon --session --address=unix:path=$XDG_RUNTIME_DIR/bus --fork
export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/bus
pgrep -u lalo -x pipewire >/dev/null || { nohup pipewire >/tmp/pw.log 2>&1 & sleep 1; nohup wireplumber >/tmp/wp.log 2>&1 & nohup pipewire-pulse >/tmp/pwp.log 2>&1 & sleep 3; }
pactl list short sinks | grep -q salida || pactl load-module module-null-sink sink_name=salida sink_properties=device.description=Salida >/dev/null
pactl set-default-sink salida
pactl info | grep -E "Server Name|Default Sink"
