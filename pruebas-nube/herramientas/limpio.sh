#!/bin/sh
# Deja /home/lalo/.config como end-4 limpio + una pestaña "Monitor de temperatura" simulada (prueba del instalador)
pkill -u lalo -x qs; pkill -u lalo kitty; pkill -f "lalo-eq.conf"; sleep 1
rm -rf /home/lalo/.config /home/lalo/.local/share/lalo-widgets /home/lalo/.local/share/applications/lalo-widgets-instalador.desktop
cp -r /s/end4/dots/.config /home/lalo/.config
F=/home/lalo/.config/quickshell/ii/modules/ii/sidebarLeft/SidebarLeftContent.qml
python3 - "$F" <<'PY'
import sys, re
p = sys.argv[1]; t = open(p).read()
t = t.replace('...(root.translatorEnabled ? [{"icon"', '{"icon": "thermostat", "name": "Monitor de temperatura"},\n        ...(root.translatorEnabled ? [{"icon"', 1)
t = t.replace("...(root.translatorEnabled ? [translator.createObject()]", "monitor.createObject(),\n                    ...(root.translatorEnabled ? [translator.createObject()]", 1)
m = re.search(r"^([ \t]*)Component \{\n[ \t]*id: aiChat$", t, re.M)
ind = m.group(1)
t = t[:m.start()] + f'{ind}Component {{ id: monitor; Item {{ StyledText {{ anchors.centerIn: parent; text: "Monitor de temperatura (app propia de Lalo, simulada)" }} }} }}\n' + t[m.start():]
open(p, "w").write(t)
PY
chown -R lalo:lalo /home/lalo/.config
grep -n "thermostat\|monitor" "$F"
