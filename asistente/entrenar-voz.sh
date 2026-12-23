#!/bin/sh
# Entrena la voz de Luna (Marlene) con Piper, en la GPU de la ZBook. Sin sudo.
# Uso: sh ~/.config/lalo-widgets/asistente/entrenar-voz.sh
# Se puede interrumpir (Ctrl+C) y volver a lanzar: continúa desde el último punto guardado.
# Al terminar instala la voz en ~/.local/share/lalo-widgets/luna/voz/luna.onnx y reinicia Luna.
#
# Variables opcionales: EPOCAS (1000), LOTE (8, baja a 4 si la GPU se queda sin memoria),
# PRUEBA=1 (solo comprueba el proceso: 24 frases, 1 época, en CPU).
set -eu

ORIGEN=$(cd "$(dirname "$0")" && pwd)
DATOS=${XDG_DATA_HOME:-$HOME/.local/share}/lalo-widgets/luna
D=$DATOS/entrenamiento
PIPER_COMMIT=71d01e8d40ca78e66723047d4464b445fa47e1ff        # piper1-gpl probado con este script
BASE_URL=https://huggingface.co/datasets/rhasspy/piper-checkpoints/resolve/main/es/es_MX/ald/medium
BASE_CKPT="epoch=3799-step=114000.ckpt"
EPOCAS=${EPOCAS:-1000}
LOTE=${LOTE:-8}
PRUEBA=${PRUEBA:-0}

# La prueba guarda todo aparte: si dejara su punto guardado en «salida», el entrenamiento real continuaría desde ella
# (1 época, 24 frases y la tasa de aprendizaje ya reducida) en vez de empezar desde la voz base.
if [ "$PRUEBA" = 1 ]; then SUF=-prueba; else SUF=; fi

paso() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
mkdir -p "$D"

paso "1/6 Código de Piper"
if [ ! -d "$D/piper1-gpl/.git" ]; then
    git clone https://github.com/OHF-Voice/piper1-gpl "$D/piper1-gpl"
fi
git -C "$D/piper1-gpl" fetch -q --depth 1 origin "$PIPER_COMMIT" 2>/dev/null || true
git -C "$D/piper1-gpl" checkout -q --force "$PIPER_COMMIT"
# En esta versión, si el evaluador UTMOS no carga (se baja de GitHub con torch.hub), el guardado por «val_mos» detiene
# el entrenamiento al final de la primera época. Se apaga UTMOS y se quita ese guardado; quedan los 5 mejores por
# «val_mel» y el último (last.ckpt).
"${PYTHON:-python3}" - "$D/piper1-gpl/src/piper_tts/train/__main__.py" <<'PY'
import re, sys
p = sys.argv[1]
s = open(p).read()
n = re.sub(r"\n        ModelCheckpoint\(\n            monitor=\"val_mos\",.*?\n        \),", "", s, count=1, flags=re.S)
if n == s and 'monitor="val_mos"' in s:
    sys.exit("No pude quitar el guardado por val_mos de Piper")
open(p, "w").write(n)
PY

paso "2/6 Entorno de Python (PyTorch con CUDA; la primera vez descarga ~3 GB)"
for c in cmake ninja gcc git; do
    command -v $c >/dev/null || { echo "Falta $c: sudo pacman -S --needed cmake ninja gcc git"; exit 1; }
done
V="$D/venv"
[ -x "$V/bin/python" ] || python3 -m venv "$V"
if ! "$V/bin/python" -c "import piper_tts.train, lightning" 2>/dev/null; then
    "$V/bin/pip" install -q --upgrade pip
    (cd "$D/piper1-gpl" && "$V/bin/pip" install -q -e '.[train]')
fi
if ! ls "$D"/piper1-gpl/src/piper_tts/train/vits/monotonic_align/monotonic_align/core*.so >/dev/null 2>&1; then
    (cd "$D/piper1-gpl" && . "$V/bin/activate" && ./build_monotonic_align.sh && python3 setup.py build_ext --inplace >/dev/null)
fi
"$V/bin/python" -c "import torch; print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'no (CPU)')"

paso "3/6 Grabaciones de Marlene"
CSV="$D/metadata$SUF.csv"
if [ "$PRUEBA" = 1 ]; then
    head -n 24 "$ORIGEN/marlene/metadata.csv" | sed 's/^\([^|]*\)|/\1.flac|/' > "$CSV"
else
    sed 's/^\([^|]*\)|/\1.flac|/' "$ORIGEN/marlene/metadata.csv" > "$CSV"
fi
echo "$(wc -l < "$CSV") frases"

paso "4/6 Voz base mexicana para afinar (~850 MB, una sola vez)"
if [ ! -s "$D/base.ckpt" ]; then
    curl -fL --retry 3 -C - -o "$D/base.ckpt.part" "$BASE_URL/$BASE_CKPT"
    mv "$D/base.ckpt.part" "$D/base.ckpt"
fi

paso "5/6 Entrenamiento ($EPOCAS épocas, lote $LOTE). Puedes cerrar esto con Ctrl+C y continuar después."
SALIDA="$D/salida$SUF"
if [ "$PRUEBA" != 1 ] && [ -d "$SALIDA" ] && [ ! -e "$SALIDA/.real" ]; then
    echo "La carpeta $SALIDA es de una prueba anterior: se aparta a $SALIDA-prueba-vieja (no se borra)."
    mv "$SALIDA" "$SALIDA-prueba-vieja-$(date +%Y%m%d-%H%M%S)"
fi
mkdir -p "$SALIDA"
[ "$PRUEBA" = 1 ] || touch "$SALIDA/.real"
ULTIMO=$(ls -t "$SALIDA"/lightning_logs/version_*/checkpoints/last.ckpt 2>/dev/null | head -1 || true)
set -- --data.voice_name luna --data.csv_path "$CSV" --data.audio_dir "$ORIGEN/marlene" \
       --data.espeak_voice es-419 --data.cache_dir "$D/cache$SUF" --data.config_path "$D/luna$SUF.onnx.json" \
       --data.batch_size "$LOTE" --model.sample_rate 22050 --trainer.default_root_dir "$SALIDA" \
       --trainer.max_epochs "$EPOCAS" --model.mos_metric none
if [ "$PRUEBA" = 1 ]; then
    set -- "$@" --trainer.accelerator cpu --trainer.max_epochs 1 --data.batch_size 4 --data.num_workers 1
else
    set -- "$@" --trainer.precision 16-mixed
fi
if [ -n "$ULTIMO" ]; then
    echo "Continuando desde $ULTIMO"
    "$V/bin/python" -m piper_tts.train fit "$@" --ckpt_path "$ULTIMO"
else
    "$V/bin/python" -m piper_tts.train fit "$@" --model.warmstart_ckpt "$D/base.ckpt"
fi

paso "6/6 Exportar e instalar la voz"
FINAL=$(ls -t "$SALIDA"/lightning_logs/version_*/checkpoints/last.ckpt | head -1)
"$V/bin/python" -m piper_tts.train.export_onnx --checkpoint "$FINAL" --output-file "$D/luna$SUF.onnx"
mkdir -p "$DATOS/voz"
NOMBRE=luna.onnx
[ "$PRUEBA" = 1 ] && NOMBRE=luna-prueba.onnx          # la prueba no reemplaza la voz de Luna
cp "$D/luna$SUF.onnx" "$DATOS/voz/$NOMBRE"
cp "$D/luna$SUF.onnx.json" "$DATOS/voz/$NOMBRE.json"
echo "Voz instalada: $DATOS/voz/$NOMBRE"
if [ "$PRUEBA" != 1 ] && systemctl --user is-active --quiet lalo-luna; then
    systemctl --user restart lalo-luna
    echo "Luna ya habla con la voz de Marlene."
fi
