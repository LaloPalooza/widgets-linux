#!/bin/sh
# Instala SearXNG (buscador local de Luna) en ~/.local/share/lalo-widgets/luna/searxng. Sin sudo.
# Escucha solo en 127.0.0.1:8888; sin cuentas ni claves. Se puede repetir: salta lo que ya está.
set -eu
DATOS=${XDG_DATA_HOME:-$HOME/.local/share}/lalo-widgets/luna
S=$DATOS/searxng
COMMIT=41017942909eb759cf3f0ed820d7b8001582ef0a          # versión probada (6 dic 2026)
mkdir -p "$S"

# Solo la versión fijada (--depth 1): el historial completo de SearXNG es mucho más grande
if [ ! -d "$S/codigo/.git" ]; then
    git init -q "$S/codigo"
    git -C "$S/codigo" remote add origin https://github.com/searxng/searxng
fi
if ! git -C "$S/codigo" cat-file -e "$COMMIT^{commit}" 2>/dev/null; then
    git -C "$S/codigo" fetch --progress --depth 1 origin "$COMMIT"
fi
git -C "$S/codigo" checkout -q --force "$COMMIT"

[ -x "$S/venv/bin/python" ] || python3 -m venv "$S/venv"
if ! "$S/venv/bin/python" -c "import searx.webapp" 2>/dev/null; then
    "$S/venv/bin/pip" install --progress-bar on -U pip setuptools wheel pyyaml msgspec typing_extensions
    (cd "$S/codigo" && "$S/venv/bin/pip" install --progress-bar on --use-pep517 --no-build-isolation -e .)
fi

if [ ! -s "$S/settings.yml" ]; then
    CLAVE=$(head -c 24 /dev/urandom | base64 | tr -d '/+=')
    printf '%s\n' \
        'use_default_settings: true' \
        'general:' \
        '  instance_name: "Luna"' \
        'search:' \
        '  formats: [html, json]' \
        '  safe_search: 0' \
        '  default_lang: "es-MX"' \
        'server:' \
        '  bind_address: "127.0.0.1"' \
        '  port: 8888' \
        "  secret_key: \"$CLAVE\"" \
        '  limiter: false' \
        '  public_instance: false' \
        '  image_proxy: false' \
        'valkey:' \
        '  url: false' > "$S/settings.yml"
    chmod 600 "$S/settings.yml"
fi
echo "SearXNG listo en $S"
