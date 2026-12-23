#!/bin/sh
# Prepara Luna en la ZBook (sin sudo): entorno de Python, modelos sin conexión y el servicio de usuario.
# Uso: sh ~/.config/lalo-widgets/asistente/preparar.sh          (se puede repetir: salta lo que ya está)
set -eu
ORIGEN=$(cd "$(dirname "$0")" && pwd)
DATOS=${XDG_DATA_HOME:-$HOME/.local/share}/lalo-widgets/luna
MODELO=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('modelo','qwen3:8b'))" \
         "$HOME/.config/lalo-widgets/luna.json" 2>/dev/null || echo qwen3:8b)
mkdir -p "$DATOS/vosk" "$DATOS/voz" "$DATOS/saludos"

echo "== Entorno de Python (Vosk, Whisper, Piper)"
[ -x "$DATOS/venv/bin/python" ] || python3 -m venv "$DATOS/venv"
"$DATOS/venv/bin/python" -c "import vosk, faster_whisper, piper_tts" 2>/dev/null \
    || "$DATOS/venv/bin/pip" install --progress-bar on vosk faster-whisper piper-tts

echo "== «Oye Luna» (Vosk, español, 39 MB)"
if [ ! -d "$DATOS/vosk/vosk-model-small-es-0.42" ]; then
    curl -fL -o "$DATOS/vosk/m.zip" https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip
    (cd "$DATOS/vosk" && python3 -c "import zipfile; zipfile.ZipFile('m.zip').extractall()" && rm m.zip)
fi

echo "== Voz mexicana de Piper (mientras se entrena la de Marlene, 63 MB)"
B=https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/claude/high
for f in es_MX-claude-high.onnx es_MX-claude-high.onnx.json; do
    [ -s "$DATOS/voz/$f" ] || curl -fL -o "$DATOS/voz/$f" "$B/$f"
done

echo "== Saludos grabados por Marlene"
cp "$ORIGEN/marlene/luna_0002.flac" "$DATOS/saludos/días.flac"
cp "$ORIGEN/marlene/luna_0003.flac" "$DATOS/saludos/tardes.flac"
cp "$ORIGEN/marlene/luna_0004.flac" "$DATOS/saludos/noches.flac"

echo "== Whisper small (reconocimiento de voz, 480 MB)"
"$DATOS/venv/bin/python" -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"

echo "== Modelo de IA ($MODELO, ~5.2 GB)"
if command -v ollama >/dev/null; then
    ollama pull "$MODELO" || echo "Aviso: no se pudo bajar $MODELO (¿está encendido Ollama? systemctl start ollama)"
else
    echo "Aviso: falta Ollama: sudo pacman -S --needed ollama-cuda; and sudo systemctl enable --now ollama"
fi

echo "== Buscador local (SearXNG, ~150 MB)"
sh "$ORIGEN/buscador.sh"

echo "== Servicios de usuario"
systemctl --user daemon-reload
if [ -e "${XDG_CONFIG_HOME:-$HOME/.config}/lalo-widgets/luna-apagada" ]; then
    echo "Listo. Luna está apagada (botón de encendido de su panel); enciéndela desde ahí."
    exit 0
fi
systemctl --user enable --now lalo-searxng lalo-luna
systemctl --user restart lalo-searxng lalo-luna
echo "Listo. Di «Oye Luna» o abre su icono en la barra."
