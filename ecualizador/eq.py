#!/usr/bin/env python3
"""Backend de audio: EQ de 10 bandas (gráfico o paramétrico) + compresor SC4, con el filter-chain de PipeWire.

Modo gráfico: 10 filtros peaking fijos (31 Hz – 16 kHz, Q 1.41). Modo paramétrico: los mismos 10 filtros con
tipo, frecuencia, Q y ganancia libres (state["param"]). Todo cambia en caliente, también el modo y el tipo:
el filter-chain no puede cambiar la etiqueta de un nodo en vivo (habría que reiniciar el servicio y el
reproductor se detiene), así que cada uno de los 10 filtros tiene los 7 tipos en paralelo y un mezclador
(builtin mixer) deja pasar solo el elegido. Con 0 dB la campana es exactamente transparente.

  eq.py set --json '{...}'   guarda y aplica (enciende o apaga el servicio si cambia)
  eq.py write                (re)genera la configuración con el estado guardado
  eq.py status               informa si el compresor está instalado
  eq.py diagnostico          servicio, nodo, valores aplicados, música que no pasa por el filtro y registro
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
LOG = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lalo-widgets" / "eq.log"
PROPIOS = (NODE, "effect_output.lalo_eq")
# Si el filtro con mezcladores no arranca (p. ej. otra versión de PipeWire), se usa el grafo sencillo de antes:
# un filtro fijo por banda; cambiar el tipo o el modo reinicia el servicio (corte breve).
SIMPLE = STATE.with_name("eq-simple")


def simple():
    return SIMPLE.exists()


def tipos(state):
    """Tipo de cada nodo en el grafo sencillo (una banda apagada es campana: transparente con 0 dB)."""
    if state.get("modo") != "parametrico":
        return ["peaking"] * 10
    return [b["tipo"] if b["on"] else "peaking" for b in state["param"]]
LADSPA_DIRS = os.environ.get("LADSPA_PATH", "/usr/lib/ladspa:/usr/lib64/ladspa").split(":")
# clave: (puerto del plugin, mínimo, máximo, valor inicial)
COMP = {"threshold": ("Threshold level (dB)", -30, 0, -18),
        "ratio": ("Ratio (1:n)", 1, 20, 2),
        "attack": ("Attack time (ms)", 1.5, 400, 20),
        "release": ("Release time (ms)", 2, 800, 200),
        "knee": ("Knee radius (dB)", 1, 10, 4),
        "makeup": ("Makeup gain (dB)", 0, 24, 0)}
TIPOS = ["peaking", "lowshelf", "highshelf", "lowpass", "highpass", "notch", "bandpass"]
PARAM = [("highpass", 30, 0.71), ("lowshelf", 80, 0.71), ("peaking", 160, 1.0), ("peaking", 400, 1.0),
         ("peaking", 1000, 1.0), ("peaking", 2500, 1.0), ("peaking", 5000, 1.0), ("peaking", 8000, 1.0),
         ("highshelf", 10000, 0.71), ("lowpass", 18000, 0.71)]
DEFAULT = {"power": True, "desk": True, "on": False, "preset": "Flat", "gains": [0.0] * 10, "comp": {},
           "modo": "grafico", "param": []}


def clean_param(bands):
    out = []
    for i, (tipo, freq, q) in enumerate(PARAM):
        b = bands[i] if i < len(bands) and isinstance(bands[i], dict) else {}
        t = b.get("tipo") if b.get("tipo") in TIPOS else tipo
        out.append({"tipo": t, "freq": round(number(b.get("freq"), 20, 20000, freq), 1),
                    "q": round(number(b.get("q"), 0.1, 10, q), 2), "gain": number(b.get("gain"), -LIMIT, LIMIT, 0.0),
                    "on": bool(b.get("on", tipo not in ("highpass", "lowpass")))})
    return out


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
            "gains": gains, "comp": clean_comp,
            "modo": "parametrico" if state.get("modo") == "parametrico" else "grafico",
            "param": clean_param(state.get("param") or [])}


def filtros(state):
    """(tipo, frecuencia, Q, ganancia) de cada filtro tal como debe sonar. Apagado = transparente."""
    activo = state["on"] and state.get("power", True)
    if state.get("modo") != "parametrico":
        return [("peaking", float(f), Q, g if activo else 0.0) for f, g in zip(FREQS, state["gains"])]
    out = []
    for b in state["param"]:
        t, f, q, g = b["tipo"], b["freq"], b["q"], b["gain"]
        if not (activo and b["on"]):
            t, g = "peaking", 0.0                        # campana de 0 dB: transparente
        out.append((t, float(f), q, g))
    return out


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


def biquad(tipo, f0, q, gain):
    """Coeficientes (b0, b1, b2, a0, a1, a2) del filtro RBJ (los mismos que usa el filter-chain)."""
    a = 10 ** (gain / 40)
    w = 2 * math.pi * f0 / RATE
    cw, alpha = math.cos(w), math.sin(w) / (2 * q)
    if tipo == "peaking":
        return 1 + alpha * a, -2 * cw, 1 - alpha * a, 1 + alpha / a, -2 * cw, 1 - alpha / a
    if tipo == "lowpass":
        return (1 - cw) / 2, 1 - cw, (1 - cw) / 2, 1 + alpha, -2 * cw, 1 - alpha
    if tipo == "highpass":
        return (1 + cw) / 2, -(1 + cw), (1 + cw) / 2, 1 + alpha, -2 * cw, 1 - alpha
    if tipo == "notch":
        return 1, -2 * cw, 1, 1 + alpha, -2 * cw, 1 - alpha
    if tipo == "bandpass":
        return alpha, 0, -alpha, 1 + alpha, -2 * cw, 1 - alpha
    s = 2 * math.sqrt(a) * alpha
    if tipo == "lowshelf":
        return (a * ((a + 1) - (a - 1) * cw + s), 2 * a * ((a - 1) - (a + 1) * cw), a * ((a + 1) - (a - 1) * cw - s),
                (a + 1) + (a - 1) * cw + s, -2 * ((a - 1) + (a + 1) * cw), (a + 1) + (a - 1) * cw - s)
    return (a * ((a + 1) + (a - 1) * cw + s), -2 * a * ((a - 1) + (a + 1) * cw), a * ((a + 1) + (a - 1) * cw - s),
            (a + 1) - (a - 1) * cw + s, 2 * ((a - 1) - (a + 1) * cw), (a + 1) - (a - 1) * cw - s)


def response_db(gains, f, bands=None):
    """Respuesta total (dB) en la frecuencia f: 10 peaking del modo gráfico, o los filtros dados en bands
    como (tipo, frecuencia, Q, ganancia)."""
    z = cmath.exp(-2j * math.pi * f / RATE)
    bands = bands or [("peaking", f0, Q, g) for f0, g in zip(FREQS, gains)]
    total = 0.0
    for tipo, f0, q, g in bands:
        b0, b1, b2, a0, a1, a2 = biquad(tipo, f0, q, g)
        total += 20 * math.log10(max(abs((b0 + b1 * z + b2 * z * z) / (a0 + a1 * z + a2 * z * z)), 1e-9))
    return total


def controls(state, compressor=None, completo=False):
    """Valores de los controles del filtro. En vivo solo hace falta el nodo activo de cada banda y su mezclador
    (los demás tipos no suenan); completo=True da todos, para escribir la configuración."""
    compressor = has_comp() if compressor is None else compressor
    # Apagado (power) = transparente: el filtro sigue en la ruta del audio (cambiarla causa un corte)
    mult = 1.0      # sin atenuación previa: subir o bajar una banda no cambia el volumen de las demás
    values = {}
    for side in "lr":
        values[f"pre_{side}:Mult"] = mult
        for i, (t, f, q, g) in enumerate(filtros(state)):
            if simple():                             # grafo sencillo: un nodo por banda con su tipo fijo
                fijo = tipos(state)[i]
                if t != fijo:                        # ecualizador apagado: llevar el filtro fuera de lo audible
                    f, q, g = {"lowpass": (23000.0, 0.71), "highpass": (5.0, 0.71),
                               "notch": (23000.0, 10.0)}.get(fijo, (f, q)) + (0.0,)
                values.update({f"b{i}_{side}:Freq": round(f, 1), f"b{i}_{side}:Q": round(q, 3),
                               f"b{i}_{side}:Gain": round(g, 2)})
                continue
            for k, tipo in enumerate(TIPOS):         # los 7 tipos con los mismos valores; el mezclador elige uno
                if completo or tipo == t:
                    values.update({f"b{i}_{tipo}_{side}:Freq": round(f, 1), f"b{i}_{tipo}_{side}:Q": round(q, 3),
                                   f"b{i}_{tipo}_{side}:Gain": round(g, 2) if tipo == t else 0.0})
                values[f"m{i}_{side}:Gain {k + 1}"] = 1.0 if tipo == t else 0.0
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
    v = controls(state, compressor, completo=True)
    nodes, links = [], []
    for side in "lr":
        nodes.append(f'{{ type = builtin name = pre_{side} label = linear control = '
                     f'{{ "Mult" = {v[f"pre_{side}:Mult"]} "Add" = 0.0 }} }}')
        previo = f"pre_{side}:Out"
        for i in range(10):
            if simple():
                n = f"b{i}_{side}"
                nodes.append(f'{{ type = builtin name = {n} label = bq_{tipos(state)[i]} control = '
                             f'{{ "Freq" = {v[n + ":Freq"]} "Q" = {v[n + ":Q"]} "Gain" = {v[n + ":Gain"]} }} }}')
                links.append(f'{{ output = "{previo}" input = "{n}:In" }}')
                previo = f"{n}:Out"
                continue
            mezcla = " ".join(f'"Gain {k + 1}" = {v[f"m{i}_{side}:Gain {k + 1}"]}' for k in range(len(TIPOS)))
            nodes.append(f'{{ type = builtin name = m{i}_{side} label = mixer control = {{ {mezcla} }} }}')
            for k, tipo in enumerate(TIPOS):
                n = f"b{i}_{tipo}_{side}"
                nodes.append(f'{{ type = builtin name = {n} label = bq_{tipo} control = '
                             f'{{ "Freq" = {v[n + ":Freq"]} "Q" = {v[n + ":Q"]} "Gain" = {v[n + ":Gain"]} }} }}')
                links += [f'{{ output = "{previo}" input = "{n}:In" }}',
                          f'{{ output = "{n}:Out" input = "m{i}_{side}:In {k + 1}" }}']
            previo = f"m{i}_{side}:Out"
    fin = "b9" if simple() else "m9"
    outputs = f'"{fin}_l:Out" "{fin}_r:Out"'
    if compressor:
        settings = " ".join(f'"{port}" = {v[f"comp:{port}"]}' for port, *_rest in COMP.values())
        nodes.append(f'{{ type = ladspa name = comp plugin = sc4_1882 label = sc4 control = '
                     f'{{ "RMS/peak" = 0.0 {settings} }} }}')
        links += [f'{{ output = "{fin}_l:Out" input = "comp:Left input" }}',
                  f'{{ output = "{fin}_r:Out" input = "comp:Right input" }}']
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


def registrar(texto):
    """Registro corto en ~/.cache/lalo-widgets/eq.log (últimas 200 líneas) para diagnosticar fallas."""
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        lineas = LOG.read_text().splitlines()[-199:] if LOG.exists() else []
        LOG.write_text("\n".join(lineas + [time.strftime("%d/%m %H:%M:%S ") + texto]) + "\n")
    except OSError:
        pass


def pw_dump():
    try:
        out = subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=8, check=True)
        return json.loads(out.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def find_node(dump):
    for obj in dump or []:
        if (obj.get("info") or {}).get("props", {}).get("node.name") == NODE:
            return obj["id"]
    return None


def leidos(dump):
    """Valores de los controles que el filtro tiene ahora (Props → params)."""
    for obj in dump or []:
        info = obj.get("info") or {}
        if info.get("props", {}).get("node.name") == NODE:
            for p in (info.get("params") or {}).get("Props", []):
                lista = p.get("params") if isinstance(p, dict) else None
                if lista:
                    return dict(zip(lista[::2], lista[1::2]))
    return {}


def desviados(dump, enlaces=False):
    """Reproductores enlazados directo a la salida por defecto, sin pasar por el ecualizador (filter.smart falló:
    pasa a veces tras suspender o al reconectar la tarjeta). Devuelve sus nombres, o con enlaces=True
    [(id del reproductor, nombre, id del enlace)]."""
    dump = dump or []
    nodos = {o["id"]: (o.get("info") or {}).get("props", {}) for o in dump if o.get("type", "").endswith(":Node")}
    defecto = None
    for o in dump:
        if (o.get("props") or {}).get("metadata.name") == "default":
            for item in o.get("metadata") or []:
                if item.get("key") == "default.audio.sink":
                    defecto = (item.get("value") or {}).get("name")
    r, detalle = set(), []
    for o in dump:
        if not o.get("type", "").endswith(":Link"):
            continue
        info = o.get("info") or {}
        sale, entra = nodos.get(info.get("output-node-id"), {}), nodos.get(info.get("input-node-id"), {})
        if (sale.get("media.class") == "Stream/Output/Audio" and sale.get("node.name") not in PROPIOS
                and entra.get("media.class") == "Audio/Sink" and entra.get("node.name") not in PROPIOS
                and (defecto is None or entra.get("node.name") == defecto)):
            nombre = sale.get("application.name") or sale.get("node.name") or "?"
            r.add(nombre)
            detalle.append((info.get("output-node-id"), nombre, o.get("id")))
    return detalle if enlaces else sorted(r)


def entrando(dump):
    """Qué programas mandan audio al ecualizador ahora."""
    nodos = {o.get("id"): (o.get("info") or {}).get("props", {}) for o in dump or []}
    r = set()
    for o in dump or []:
        info = o.get("info") or {}
        if o.get("type", "").endswith(":Link") and nodos.get(info.get("input-node-id"), {}).get("node.name") == NODE:
            sale = nodos.get(info.get("output-node-id"), {})
            r.add(sale.get("application.name") or sale.get("node.name") or "?")
    return sorted(r)


def regresar(dump):
    """Lleva al ecualizador los reproductores que lo saltan: se les pone el filtro como destino (WirePlumber los
    mueve) y, si aun así siguen enlazados directo, se quitan esos enlaces. Reiniciar el filtro no los regresa."""
    fuera = desviados(dump, enlaces=True)
    for nodo in sorted({n for n, _, _ in fuera}):
        subprocess.run(["pw-metadata", str(nodo), "target.object", NODE], capture_output=True, timeout=5)
    time.sleep(1)
    for _, _, enlace in desviados(pw_dump(), enlaces=True):
        subprocess.run(["pw-link", "-d", str(enlace)], capture_output=True, timeout=5)
    time.sleep(0.5)
    return desviados(pw_dump())


def apply_live(state, dump=None):
    """Cambia los filtros en caliente. Devuelve False si el filtro no está activo."""
    try:
        node = find_node(dump if dump is not None else pw_dump())
        if node is None:
            return False
        # En bloques: pw-cli de algunas versiones arma el mensaje en un búfer fijo (~4 KB) y rechaza uno más grande
        # (el grafo con mezcladores tiene cientos de controles; así el ecualizador dejaba de cambiar el sonido).
        items = list(controls(state).items())
        for n in range(0, len(items), 40):
            params = " ".join(f'"{k}" {v}' for k, v in items[n:n + 40])
            r = subprocess.run(["pw-cli", "set-param", str(node), "Props", f"{{ params = [ {params} ] }}"],
                               capture_output=True, text=True, timeout=8)
            if r.returncode != 0 or "rror" in (r.stdout + r.stderr):
                registrar("pw-cli falló: " + (r.stderr or r.stdout).strip()[:200])
                return False
        return True
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def aplicado(state, dump):
    """¿El filtro tiene los valores pedidos? (None si no se pueden leer)"""
    actuales = leidos(dump)
    if not actuales:
        return None
    for k, v in controls(state).items():
        if k in actuales and abs(float(actuales[k]) - float(v)) > 0.02:
            return False
    return True


def reiniciar(state, motivo):
    """Reinicia el filtro (también si systemd lo dejó en «failed» por reinicios seguidos) y aplica el estado."""
    registrar(f"reinicio: {motivo}")
    systemctl("reset-failed", SERVICE)
    ok = systemctl("restart", SERVICE)
    for _ in range(40):                     # esperar el nodo nuevo
        time.sleep(0.1)
        if apply_live(state):
            return True
    if not simple():
        registrar("el filtro con mezcladores no arrancó: se usa el grafo sencillo")
        SIMPLE.touch()
        atomic_write(CONF, render_conf(state))
        systemctl("reset-failed", SERVICE)
        systemctl("restart", SERVICE)
        for _ in range(40):
            time.sleep(0.1)
            if apply_live(state):
                return True
    registrar("el filtro no apareció tras reiniciar")
    return ok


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
    p.add_argument("command", choices=["set", "write", "status", "diagnostico"])
    p.add_argument("--json")
    a = p.parse_args(argv)
    if a.command == "status":
        print(json.dumps({"comp": has_comp()}))
        return 0
    if a.command == "diagnostico":
        dump, st = pw_dump(), load()
        activo = subprocess.run(["systemctl", "--user", "is-active", SERVICE], capture_output=True, text=True).stdout
        print(json.dumps({"servicio": activo.strip(), "nodo": find_node(dump), "grafo": "sencillo" if simple() else "mezcladores",
                          "pipewire": subprocess.run(["pipewire", "--version"], capture_output=True, text=True).stdout.split()[-1:], "valores_aplicados": aplicado(st, dump),
                          "sin_ecualizar": desviados(dump), "por_el_ecualizador": entrando(dump),
                          "controles_leidos": len(leidos(dump)),
                          "distintos": [k for k, v in controls(st).items() if k in leidos(dump)
                                        and abs(float(leidos(dump)[k]) - float(v)) > 0.02][:6],
                          "estado": {k: st[k] for k in ("power", "on", "modo")}},
                         ensure_ascii=False, indent=1))
        print("".join(LOG.read_text().splitlines(True)[-15:]) if LOG.exists() else "(sin registro)")
        return 0
    old = load()
    state = clean(json.loads(a.json)) if a.json else old
    texto = CONF.read_text() if CONF.exists() else ""
    had_comp = "name = comp " in texto if texto else has_comp()
    if simple():                            # grafo sencillo: reiniciar si cambia algún tipo
        habia = [texto.split(f"name = b{i}_l label = bq_", 1)[1].split()[0] if f"name = b{i}_l label = bq_" in texto
                 else "?" for i in range(10)]
        vieja = bool(texto) and ("label = mixer" in texto or habia != tipos(state))
    else:
        vieja = bool(texto) and "label = mixer" not in texto    # configuración anterior (un tipo fijo por filtro)
    save(state)
    print(json.dumps({"comp": has_comp()}))
    if a.command == "write":
        return 0
    # Encender y apagar se hace en caliente (apagado = filtro transparente): el audio no cambia de ruta, sin corte.
    # Solo se arranca el servicio si no estaba corriendo (p. ej. la primera vez, o con la versión anterior, que lo
    # detenía al apagar).
    if had_comp != has_comp() or vieja:
        ok = reiniciar(state, "cambió la configuración del filtro")
    else:
        dump = pw_dump()
        if find_node(dump) is None:
            if not state["power"]:
                return 0                    # no corre y está apagado: nada que hacer
            # No hay nodo: primera vez, o el filtro se cayó (p. ej. tras suspender o reiniciar PipeWire). «enable --now»
            # no basta si systemd lo cree activo o lo dejó en «failed»: se reinicia.
            systemctl("enable", SERVICE)
            ok = reiniciar(state, "no había nodo del ecualizador")
        else:
            ok = apply_live(state, dump)
            dump = pw_dump()
            if not ok or aplicado(state, dump) is False:
                time.sleep(0.2)             # a veces el filtro tarda en reflejar el cambio: reintentar una vez
                dump = pw_dump()
                if aplicado(state, dump) is False:
                    apply_live(state, dump)
                    time.sleep(0.2)
                    dump = pw_dump()
                    if aplicado(state, dump) is False:
                        registrar("el filtro no refleja los valores: " + ", ".join([
                            k for k, v in controls(state).items()
                            if k in leidos(dump) and abs(float(leidos(dump)[k]) - float(v)) > 0.02][:6]))
            fuera = desviados(dump) if state["power"] and state["on"] else []
            if fuera:
                registrar("música sin pasar por el ecualizador: " + ", ".join(fuera))
                quedan = regresar(dump)
                registrar("regresada al ecualizador" if not quedan else "no se pudo regresar: " + ", ".join(quedan))
    if ok and state["power"] and not old["power"]:
        volumen_completo()
    if not ok:
        print("filtro no activo: systemctl --user status lalo-eq", file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
