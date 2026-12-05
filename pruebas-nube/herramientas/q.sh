#!/bin/sh
# q.sh ipc TARGET FUNC | cap NOMBRE | click X Y | move X Y | sh CMD
export XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=/run/user/1000/wayland-1 SWAYSOCK=$(ls /run/user/1000/sway-ipc.*.sock | head -1)
c=$1; shift
case $c in
  ipc) su lalo -c "XDG_RUNTIME_DIR=$XDG_RUNTIME_DIR qs -c ii ipc call $*" ;;
  cap) su lalo -c "XDG_RUNTIME_DIR=$XDG_RUNTIME_DIR WAYLAND_DISPLAY=/run/user/1000/wayland-1 grim /out/$1.png" ;;
  move) su lalo -c "SWAYSOCK=$SWAYSOCK swaymsg seat seat0 cursor set $1 $2" ;;
  click) su lalo -c "SWAYSOCK=$SWAYSOCK swaymsg seat seat0 cursor set $1 $2 && SWAYSOCK=$SWAYSOCK swaymsg seat seat0 cursor press button1 && SWAYSOCK=$SWAYSOCK swaymsg seat seat0 cursor release button1" ;;
esac
case $c in
  vp) su lalo -c "XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-1 vp $*" ;;
esac
