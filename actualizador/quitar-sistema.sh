#!/bin/sh
# Quita el actualizador del sistema: sudo sh /usr/local/lib/lalo-actualizador/quitar.sh
# No desinstala Ollama ni borra el modelo (sudo pacman -Rns ollama los quita).
[ "$(id -u)" = 0 ] || { echo "Ejecútalo con sudo."; exit 1; }
systemctl disable --now lalo-actualizador.timer 2>/dev/null
rm -f /etc/systemd/system/lalo-actualizador@.service /etc/systemd/system/lalo-actualizador.timer \
      /etc/polkit-1/rules.d/50-lalo-actualizador.rules
rm -rf /usr/local/lib/lalo-actualizador /var/lib/lalo-actualizador
systemctl daemon-reload
echo "Actualizador quitado (el registro queda en /var/log/lalo-actualizador.log)."
