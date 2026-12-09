#!/usr/bin/env python3
"""Backend de audio: EQ de 10 bandas + compresor SC4, con el filter-chain de PipeWire.

  eq.py set --json '{...}'   guarda y aplica (enciende o apaga el servicio si cambia)
  eq.py write                (re)genera la configuración con el estado guardado
  eq.py status               informa si el compresor está instalado
"""
import argparse
import cmath
import json
import math
import os
import subprocess
import time
import sys
from pathlib import Path

FREQS = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]
Q = 1.41          # ~1 octava por banda
LIMIT = 18.0      # dB (más dB con el mismo recorrido)
RATE = 48000
NODE = "effect_input.lalo_eq"
CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
STATE = CONFIG_HOME / "lalo-widgets" / "eq.json"
CONF = CONFIG_HOME / "pipewire" / "lalo-eq.conf"
SERVICE = "lalo-eq"
LADSPA_DIRS = os.environ.get("LADSPA_PATH", "/usr/lib/ladspa:/usr/lib64/ladspa").split(":")
# clave: (puerto del plugin, mínimo, máximo, valor inicial)
COMP = {"threshold": ("Threshold level (dB)", -30, 0, -18),
        "ratio": ("Ratio (1:n)", 1, 20, 2),
        "attack": ("Attack time (ms)", 1.5, 400, 20),
        "release": ("Release time (ms)", 2, 800, 200),
        "knee": ("Knee radius (dB)", 1, 10, 4),
        "makeup": ("Makeup gain (dB)", 0, 24, 0)}
DEFAULT = {"power": True, "desk": True, "on": False, "preset": "Flat", "gains": [0.0] * 10, "comp": {}}


def number(value, low, high, default):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    return max(low, min(high, v)) if math.isfinite(v) else default


def clean(state):
    gains = [number(g, -LIMIT, LIMIT, 0.0) for g in state.get("gains", [])][:10]
    gains += [0.0] * (10 - len(gains))
    comp = state.get("comp") or {}
    clean_comp = {"on": bool(comp.get("on", False)), "preset": str(comp.get("preset", "Suave"))}
    for key, (_, low, high, default) in COMP.items():
        clean_comp[key] = number(comp.get(key, default), low, high, default)
    return {"power": bool(state.get("power", True)), "desk": bool(state.get("desk", True)),
            "on": bool(state.get("on", False)), "preset": str(state.get("preset", "Flat")),
            "gains": gains, "comp": clean_comp}


def has_comp():
    return any((Path(d) / "sc4_1882.so").exists() for d in LADSPA_DIRS if d)


def load():
    try:
        return clean(json.loads(STATE.read_text()))
    except (OSError, ValueError, TypeError, AttributeError):
        return clean(DEFAULT)


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text)
    tmp.replace(path)


def response_db(gains, f):
    """Respuesta total de los 10 filtros peaking (RBJ) en la frecuencia f."""
    z = cmath.exp(-2j * math.pi * f / RATE)
    total = 0.0
    for f0, g in zip(FREQS, gains):
        a = 10 ** (g / 40)
        w = 2 * math.pi * f0 / RATE
        alpha = math.sin(w) / (2 * Q)
        num = (1 + alpha * a) - 2 * math.cos(w) * z + (1 - alpha * a) * z * z
        den = (1 + alpha / a) - 2 * math.cos(w) * z + (1 - alpha / a) * z * z
        total += 20 * math.log10(abs(num / den))
    return total


def controls(state, compressor=None):
    compressor = has_comp() if compressor is None else compressor
    # Apagado (power) = transparente: el filtro sigue en la ruta del audio (cambiarla causa un corte)
    gains = state["gains"] if state["on"] and state.get("power", True) else [0.0] * 10
    mult = 1.0      # sin atenuación previa: subir o bajar una banda no cambia el volumen de las demás
    values = {}
    for side in "lr":
        values[f"pre_{side}:Mult"] = mult
        values.update({f"b{i}_{side}:Gain": round(g, 2) for i, g in enumerate(gains)})
    if compressor:
        c = state["comp"]
        for key, (port, *_rest) in COMP.items():
            values[f"comp:{port}"] = round(c[key], 2)
        if not (c["on"] and state.get("power", True)):   # transparente: ratio 1:1 y sin ganancia
            values.update({"comp:Threshold level (dB)": 0, "comp:Ratio (1:n)": 1,
                           "comp:Makeup gain (dB)": 0})
    return values


def render_conf(state):
    compressor = has_comp()
    v = controls(state, compressor)
    nodes, links = [], []
    for side in "lr":
        nodes.append(f'{{ type = builtin name = pre_{side} label = linear control = '
                     f'{{ "Mult" = {v[f"pre_{side}:Mult"]} "Add" = 0.0 }} }}')
        for i, f in enumerate(FREQS):
            nodes.append(f'{{ type = builtin name = b{i}_{side} label = bq_peaking control = '
                         f'{{ "Freq" = {float(f)} "Q" = {Q} "Gain" = {v[f"b{i}_{side}:Gain"]} }} }}')
        chain = [f"pre_{side}"] + [f"b{i}_{side}" for i in range(10)]
        links += [f'{{ output = "{a}:Out" input = "{b}:In" }}' for a, b in zip(chain, chain[1:])]
    outputs = '"b9_l:Out" "b9_r:Out"'
    if compressor:
        settings = " ".join(f'"{port}" = {v[f"comp:{port}"]}' for port, *_rest in COMP.values())
        nodes.append(f'{{ type = ladspa name = comp plugin = sc4_1882 label = sc4 control = '
                     f'{{ "RMS/peak" = 0.0 {settings} }} }}')
        links += ['{ output = "b9_l:Out" input = "comp:Left input" }',
                  '{ output = "b9_r:Out" input = "comp:Right input" }']
        outputs = '"comp:Left output" "comp:Right output"'
    pad = "\n                    "
    return f'''# Generado por eq.py. No editar a mano.
context.properties = {{ log.level = 2 }}
context.spa-libs = {{
    audio.convert.* = audioconvert/libspa-audioconvert
    support.*       = support/libspa-support
}}
context.modules = [
    {{ name = libpipewire-module-rt args = {{ }} flags = [ ifexists nofail ] }}
    {{ name = libpipewire-module-protocol-native }}
    {{ name = libpipewire-module-client-node }}
    {{ name = libpipewire-module-adapter }}
    {{ name = libpipewire-module-filter-chain
        args = {{
            node.description = "Ecualizador"
            media.name = "Ecualizador"
            filter.graph = {{
                nodes = [
                    {pad.join(nodes)}
                ]
                links = [
                    {pad.join(links)}
                ]
                inputs = [ "pre_l:In" "pre_r:In" ]
                outputs = [ {outputs} ]
            }}
            audio.channels = 2
            audio.position = [ FL FR ]
            capture.props = {{
                node.name = "{NODE}"
                media.class = Audio/Sink
                state.restore-props = false
                channelmix.normalize = false
                filter.smart = true
                filter.smart.name = "lalo-eq"
            }}
            playback.props = {{
                node.name = "effect_output.lalo_eq"
                node.passive = true
                state.restore-props = false
                channelmix.normalize = false
            }}
        }}
    }}
]
'''


def save(state):
    atomic_write(STATE, json.dumps(state))
    atomic_write(CONF, render_conf(state))


def find_node(dump):
    for obj in dump:
        if (obj.get("info") or {}).get("props", {}).get("node.name") == NODE:
            return obj["id"]
    return None


def apply_live(state):
    """Cambia los filtros en caliente. Devuelve False si el filtro no está activo."""
    try:
        out = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=3, check=True)
        node = find_node(json.loads(out.stdout))
        if node is None:
            return False
        params = " ".join(f'"{k}" {v}' for k, v in controls(state).items())
        subprocess.run(["pw-cli", "set-param", str(node), "Props", f"{{ params = [ {params} ] }}"],
                       capture_output=True, timeout=3, check=True)
        return True
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def volumen_completo():
    """Volumen 100 % en los dos nodos del ecualizador (por si WirePlumber guardó uno menor de antes)."""
    try:
        dump = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=3, check=True).stdout)
        for obj in dump:
            if (obj.get("info") or {}).get("props", {}).get("node.name") in (NODE, "effect_output.lalo_eq"):
                subprocess.run(["wpctl", "set-volume", str(obj["id"]), "1.0"], capture_output=True, timeout=3)
                subprocess.run(["wpctl", "set-mute", str(obj["id"]), "0"], capture_output=True, timeout=3)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass


def systemctl(*args):
    try:
        return subprocess.run(["systemctl", "--user", *args], capture_output=True, timeout=10).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["set", "write", "status"])
    p.add_argument("--json")
    a = p.parse_args(argv)
    if a.command == "status":
        print(json.dumps({"comp": has_comp()}))
        return 0
    old = load()
    state = clean(json.loads(a.json)) if a.json else old
    had_comp = "name = comp " in CONF.read_text() if CONF.exists() else has_comp()
    save(state)
    print(json.dumps({"comp": has_comp()}))
    if a.command == "write":
        return 0
    # Encender y apagar se hace en caliente (apagado = filtro transparente): el audio no cambia de ruta, sin corte.
    # Solo se arranca el servicio si no estaba corriendo (p. ej. la primera vez, o con la versión anterior, que lo
    # detenía al apagar).
    if had_comp != has_comp():
        ok = systemctl("restart", SERVICE)
    elif apply_live(state):
        ok = True
    elif not state["power"]:
        return 0                            # no corre y está apagado: nada que hacer
    else:
        ok = systemctl("enable", "--now", SERVICE)
    if ok and state["power"] and not old["power"]:
        for _ in range(20):                 # recién arrancado: esperar el nodo
            if apply_live(state):
                break
            time.sleep(0.1)
        volumen_completo()
    if not ok:
        print("filtro no activo: systemctl --user status lalo-eq", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
