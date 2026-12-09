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
assert conf.count("bq_peaking") == 20 and "label = sc4" in conf and balanced(conf)
assert "pw-cli set-param 77 Props" in calls and '"comp:Ratio (1:n)" 1' in calls  # compresor en bypass
assert '"comp:Threshold level (dB)" -18' in run(comp={"on": True, "threshold": -18})
# Apagar y encender: en caliente (filtro transparente), sin systemctl: el audio no cambia de ruta (sin corte)
calls = run(on=True, gains=presets["Rock"], power=False)
assert "systemctl" not in calls and '"b0_l:Gain" 0' in calls and '"comp:Ratio (1:n)" 1' in calls, calls
assert "systemctl" not in run(desk=False)
calls = run(power=True)
assert "systemctl" not in calls and f'"b0_l:Gain" {round(presets["Rock"][0], 2)}' in calls, calls
# Filtro sin correr (primera vez, o la versión anterior lo detuvo al apagar): se arranca
(fake / "pw-dump").write_text(f'#!/bin/sh\necho pw-dump >> {log}\necho "[]"\n')
run(power=False)
assert "systemctl --user enable --now lalo-eq" in run(power=True)
assert "systemctl" not in run(power=False)               # apagado y sin correr: nada
(fake / "pw-dump").write_text(f"#!/bin/sh\necho pw-dump >> {log}\necho '{dump}'\n")
(fake / "sc4_1882.so").unlink()
assert "systemctl --user restart lalo-eq" in run()
conf = eq.CONF.read_text()
assert "sc4" not in conf and balanced(conf) and "b9_r:Out" in conf
off = eq.controls(eq.clean({"on": False, "gains": [12] * 10}), False)
assert all(v == (1 if k.endswith("Mult") else 0) for k, v in off.items())
assert eq.clean({"gains": [99, -99, "nan"]})["gains"][:3] == [12, -12, 0]
assert eq.clean({"comp": {"ratio": 999, "attack": "x"}})["comp"]["ratio"] == 20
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
