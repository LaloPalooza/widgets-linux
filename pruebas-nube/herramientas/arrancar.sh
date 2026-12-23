#!/bin/sh
# Levanta la sesión de prueba tras reiniciar el contenedor: sway sin pantalla, audio, mpv y Quickshell
mkdir -p /run/user/1000 && chown lalo /run/user/1000 && chmod 700 /run/user/1000
rm -rf /run/user/1000/bus /run/user/1000/pipewire-0* /run/user/1000/pulse /run/user/1000/wayland-* /run/user/1000/sway-ipc*
cp /s/audio.sh /s/correr.sh /tmp/ && chmod 644 /tmp/audio.sh /tmp/correr.sh
su lalo -c "export XDG_RUNTIME_DIR=/run/user/1000 WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1; cd ~; nohup sway -c /home/lalo/sway.conf > /tmp/sway.log 2>&1 &"
sleep 3
su lalo -c "sh /tmp/audio.sh" >/dev/null
su lalo -c "export XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus; cd ~; nohup mpv --no-video --loop=inf --script=/usr/lib/mpv-mpris/mpris.so /home/lalo/Música/atardecer.flac >/tmp/mpv.log 2>&1 &"
sh /tmp/correr.sh ${1:-20}
