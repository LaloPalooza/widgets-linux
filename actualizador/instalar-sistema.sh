#!/bin/sh
# Instala el actualizador en el sistema. Se ejecuta con: sudo sh ~/.config/lalo-widgets/actualizador/instalar-sistema.sh
set -e
D=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" = 0 ] || { echo "Ejecútalo con sudo."; exit 1; }
MODELO=qwen2.5:1.5b
pacman -S --needed --noconfirm ollama python
install -Dm755 "$D/actualizador.py" /usr/local/lib/lalo-actualizador/actualizador.py
install -Dm755 "$D/quitar-sistema.sh" /usr/local/lib/lalo-actualizador/quitar.sh
install -Dm644 "$D/lalo-actualizador@.service" /etc/systemd/system/lalo-actualizador@.service
install -Dm644 "$D/lalo-actualizador.timer" /etc/systemd/system/lalo-actualizador.timer
install -Dm644 "$D/50-lalo-actualizador.rules" /etc/polkit-1/rules.d/50-lalo-actualizador.rules
install -d -m755 /var/lib/lalo-actualizador
systemctl daemon-reload
systemctl enable --now lalo-actualizador.timer
# La IA (~1 GB): se descarga una vez. Ollama solo se enciende durante la revisión.
if ! ollama list 2>/dev/null | grep -q "^$MODELO"; then
    activo=0; systemctl is-active --quiet ollama && activo=1
    systemctl start ollama; sleep 3
    ollama pull "$MODELO" || echo "Aviso: no se pudo descargar la IA; el actualizador usará solo las reglas."
    [ "$activo" = 1 ] || systemctl stop ollama
fi
command -v snapper >/dev/null || echo "Aviso: sin snapper no habrá punto de restauración antes de actualizar."
systemctl start --no-block lalo-actualizador@revisar.service
echo "Listo: el actualizador revisa cada día y actualiza cada 15 días."
