#!/bin/sh
# Reinstala la colección desde /repo en /home/lalo y corre qs; muestra errores.
rm -rf /tmp/repo; cp -r /repo /tmp/repo
python3 -I /s/montar.py /tmp/repo /s/end4/dots /home/lalo >/dev/null || exit 1
su lalo -c "mkdir -p ~/.local/state/quickshell/user && echo 1 > ~/.local/state/quickshell/user/first_run.txt"
chown -R lalo /home/lalo
/s/correr.sh lalo ${1:-25} lalo
grep -E "ERROR|TypeError|ReferenceError|is not defined|Unable to assign|Cannot assign|non-existent" /out/qs-lalo.log | grep -vE "Cliphist|pipewire|HyprlandData|HyprlandXkb" | head -${2:-30}
