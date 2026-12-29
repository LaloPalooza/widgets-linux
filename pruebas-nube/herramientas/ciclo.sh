#!/bin/sh
# Reinstala la colección desde /repo en /home/lalo, corre qs y muestra errores.
rm -rf /tmp/repo; cp -r /repo /tmp/repo
python3 -I /s/montar.py /tmp/repo /s/end4/dots /home/lalo >/dev/null || exit 1
chown -R lalo /home/lalo
/s/correr.sh ${1:-25}
grep -E "ERROR|TypeError|ReferenceError|Unable to assign|Cannot" /out/qs.log | grep -vE "Cliphist|NotificationPopup|commandPrefix|BarContent.qml\[1[34][0-9]:13\]|ToolbarTabBar|HyprlandData|HyprlandXkb" | head -20
