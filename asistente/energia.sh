#!/bin/sh
# Apaga o enciende Luna por completo (sin sudo). Lo usa el botón de encendido del panel de Luna.
#   apagar:   detiene y desactiva sus servicios de usuario (Luna y su buscador SearXNG), así no vuelven al encender
#             la laptop, y saca el modelo de IA de la memoria de la GPU. Ollama (servicio del sistema) queda
#             encendido pero sin modelo cargado: casi no gasta.
#   encender: los vuelve a activar.
# Uso: sh ~/.config/lalo-widgets/asistente/energia.sh apagar|encender
MARCA=${XDG_CONFIG_HOME:-$HOME/.config}/lalo-widgets/luna-apagada
MODELO=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('modelo','qwen3:8b'))" \
         "${XDG_CONFIG_HOME:-$HOME/.config}/lalo-widgets/luna.json" 2>/dev/null || echo qwen3:8b)
case "${1:-}" in
    apagar)
        touch "$MARCA"
        systemctl --user disable --now lalo-luna lalo-searxng
        command -v ollama >/dev/null && ollama stop "$MODELO" >/dev/null 2>&1
        echo "Luna apagada." ;;
    encender)
        rm -f "$MARCA"
        systemctl --user enable --now lalo-searxng lalo-luna
        echo "Luna encendida." ;;
    *)
        echo "Uso: sh $0 apagar|encender"; exit 2 ;;
esac
exit 0
