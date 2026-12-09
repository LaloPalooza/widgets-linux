"""Pruebas sin PipeWire: curva, configuración y parches sobre end-4."""
import json, os, re, sys, tempfile
from pathlib import Path

os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp()
fake = Path(tempfile.mkdtemp())
(fake / "sc4_1882.so").touch()
os.environ["LADSPA_PATH"] = str(fake)
log = fake / "llamadas.log"
dump = '[{"id": 77, "info": {"props": {"node.name": "effect_input.lalo_eq"}}}]'
for name, body in {"systemctl": "", "pw-cli": "", "pw-dump": f"echo '{dump}'"}.items():
    (fake / name).write_text(f'#!/bin/sh\necho {name} "$@" >> {log}\n{body}\n')
    (fake / name).chmod(0o755)
os.environ["PATH"] = f"{fake}:{os.environ['PATH']}"
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
import eq, parches

state_qml = (Path(__file__).parent / "qml/EqState.qml").read_text()
presets = {n: [float(x) for x in g.split(",")] for n, g in re.findall(r'name: "(\w+)",\s+gains: \[([^\]]+)\]', state_qml)}
assert len(presets) == 8
for name, g in presets.items():
    peak = max(eq.response_db(g, 20 * 1000 ** (i / 2000)) for i in range(2001))
    assert eq.controls({"on": True, "gains": g, "comp": {}}, False)["pre_l:Mult"] == 1.0   # sin atenuación previa
    print(f"{name:8s} pico {peak:5.2f} dB")
assert abs(eq.response_db([0] * 10, 1000)) < 1e-9
assert abs(eq.response_db([0, 0, 0, 0, 0, 6, 0, 0, 0, 0], 1000) - 6) < 1e-6

def run(**changes):
    state = eq.load()
    state.update(changes)
    log.write_text("")
    assert eq.main(["set", "--json", json.dumps(state)]) == 0
    return log.read_text()

def balanced(text):
    return text.count("{") == text.count("}") and text.count("[") == text.count("]")

calls = run(on=True, preset="Rock", gains=presets["Rock"])
conf = eq.CONF.read_text()
assert conf.count("bq_peaking") == 20 and conf.count("label = mixer") == 20 and "label = sc4" in conf and balanced(conf)
assert "pw-cli set-param 77 Props" in calls and '"comp:Ratio (1:n)" 1' in calls  # compresor en bypass
assert '"comp:Threshold level (dB)" -18' in run(comp={"on": True, "threshold": -18})
# Apagar y encender: en caliente (filtro transparente), sin systemctl: el audio no cambia de ruta (sin corte)
calls = run(on=True, gains=presets["Rock"], power=False)
assert "systemctl" not in calls and '"b0_peaking_l:Gain" 0' in calls and '"comp:Ratio (1:n)" 1' in calls, calls[:300]
assert "systemctl" not in run(desk=False)
calls = run(power=True)
assert "systemctl" not in calls and f'"b0_peaking_l:Gain" {round(presets["Rock"][0], 2)}' in calls, calls[:300]
# Filtro sin correr (primera vez, o la versión anterior lo detuvo al apagar): se arranca
(fake / "pw-dump").write_text(f'#!/bin/sh\necho pw-dump >> {log}\necho "[]"\n')
run(power=False)
calls = run(power=True)
assert "systemctl --user restart lalo-eq" in calls
# el filtro con mezcladores no apareció: se pasa al grafo sencillo (un tipo fijo por banda), como antes
assert eq.simple() and "label = mixer" not in eq.CONF.read_text() and "b9_r:Out" in eq.CONF.read_text()
p2 = eq.clean({})["param"]; p2[0]["on"] = True
st2 = eq.clean({"on": True, "modo": "parametrico", "param": p2})
assert eq.tipos(st2)[:2] == ["highpass", "lowshelf"] and eq.controls(st2, False)["b0_l:Freq"] == 30.0
st2["on"] = False                                       # apagado: el pasa altos se lleva a 5 Hz
assert eq.controls(st2, False)["b0_l:Freq"] == 5.0
assert "systemctl" not in run(power=False)               # apagado y sin correr: nada
eq.SIMPLE.unlink()
(fake / "pw-dump").write_text(f"#!/bin/sh\necho pw-dump >> {log}\necho '{dump}'\n")
(fake / "sc4_1882.so").unlink()
assert "systemctl --user restart lalo-eq" in run()
conf = eq.CONF.read_text()
assert "sc4" not in conf and balanced(conf) and "m9_r:Out" in conf
off = eq.controls(eq.clean({"on": False, "gains": [12] * 10}), False)
assert all(v == (1 if k.endswith(("Mult", "Gain 1")) else 0) for k, v in off.items() if not k.endswith(("Freq", "Q")))
# Modo paramétrico: todo en caliente (también modo y tipo: 7 tipos en paralelo + mezclador por filtro)
param = eq.clean({})["param"]
param[4].update(freq=600, q=2.5, gain=-6)
calls = run(on=True, power=True, modo="parametrico", param=param, comp={})
conf = eq.CONF.read_text()
assert "systemctl" not in calls and "bq_highpass" in conf and "bq_lowshelf" in conf, calls
assert balanced(conf) and conf.count("label = bq_") == 140 and conf.count("label = mixer") == 20
assert '"b4_peaking_l:Gain" -6' in calls and '"m4_l:Gain 1" 1.0' in calls and '"m0_l:Gain 5" 0.0' in calls, calls[:300]
# configuración vieja (un tipo fijo por filtro): se reinicia una sola vez
eq.CONF.write_text(conf.replace("label = mixer", "label = linear"))
assert "systemctl --user restart lalo-eq" in run(on=True, modo="parametrico", param=param)
assert "systemctl" not in run(on=True, modo="parametrico", param=param)
param[4].update(freq=700)
calls = run(on=True, modo="parametrico", param=param)
assert "systemctl" not in calls and '"b4_peaking_l:Freq" 700.0' in calls and '"b4_peaking_l:Q" 2.5' in calls, calls[:300]
# pw-cli en bloques pequeños (algunas versiones rechazan mensajes de más de ~4 KB)
assert all(len(l) < 3000 for l in calls.splitlines() if l.startswith("pw-cli")), max(map(len, calls.splitlines()))
assert '"b4_notch_l:Freq"' not in calls                        # los tipos que no suenan no se mandan
param[4]["tipo"] = "notch"
calls = run(on=True, modo="parametrico", param=param)
assert "systemctl" not in calls and '"m4_l:Gain 6" 1.0' in calls and '"m4_l:Gain 1" 0.0' in calls, calls[:300]
assert "systemctl" not in run(on=True, modo="grafico")
# Pasa-altos/bajos apagados = fuera del rango audible; respuesta plana con todo en 0
st = eq.clean({"on": True, "modo": "parametrico"})
flat = max(abs(eq.response_db(None, 20 * 1000 ** (i / 200), eq.filtros(st))) for i in range(201))
assert flat < 0.5, flat
st["param"][0]["on"] = True                                   # pasa-altos a 30 Hz
assert eq.response_db(None, 10, eq.filtros(st)) < -12 and abs(eq.response_db(None, 1000, eq.filtros(st))) < 0.1
st["param"][2].update(gain=9, on=True)
assert abs(eq.response_db(None, 160, eq.filtros(st)) - 9) < 0.3
assert eq.clean({"modo": "x", "param": [{"tipo": "raro", "freq": 1e9, "q": 0}]})["param"][0] == \
    {"tipo": "highpass", "freq": 20000, "q": 0.1, "gain": 0.0, "on": False}
run(modo="grafico", gains=[0] * 10)
assert eq.clean({"gains": [99, -99, "nan"]})["gains"][:3] == [18, -18, 0]
assert eq.clean({"comp": {"ratio": 999, "attack": "x"}})["comp"]["ratio"] == 20
# Autorreparación: valores no aplicados o música que no pasa por el filtro → reinicio; sin nodo → reinicio
st = eq.clean({"on": True, "power": True})
props = {"info": {"props": {"node.name": "effect_input.lalo_eq"}, "params": {"Props": [{"params": [
    k for kv in eq.controls(st).items() for k in kv]}]}}}
props["id"] = 77
assert eq.aplicado(st, [props]) is True
props["info"]["params"]["Props"][0]["params"][1] = 0.5        # pre_l:Mult distinto
assert eq.aplicado(st, [props]) is False
red = [{"id": 5, "type": "PipeWire:Interface:Node", "info": {"props": {"media.class": "Stream/Output/Audio",
        "node.name": "spotify", "application.name": "Spotify"}}},
       {"id": 6, "type": "PipeWire:Interface:Node", "info": {"props": {"media.class": "Audio/Sink", "node.name": "tarjeta"}}},
       {"id": 9, "type": "PipeWire:Interface:Metadata", "props": {"metadata.name": "default"},
        "metadata": [{"key": "default.audio.sink", "value": {"name": "tarjeta"}}]},
       {"id": 10, "type": "PipeWire:Interface:Link", "info": {"output-node-id": 5, "input-node-id": 6}}]
assert eq.desviados(red) == ["Spotify"]
red[3]["info"]["input-node-id"] = 77
assert eq.desviados(red + [props]) == []
eq.STATE.write_text("basura")
assert eq.load()["preset"] == "Flat"
print("encendido/apagado, compresor y estado: ok")

root = Path(sys.argv[1])
for rel, fn in parches.ARCHIVOS.items():
    original = (root / rel).read_text()
    new = fn(original)
    assert new != original and fn(new) == new and parches.quitar(new) == original, rel
    print("parche ok:", rel, [l.strip() for l in new.splitlines() if parches.MARK in l])
print("TODO OK")
