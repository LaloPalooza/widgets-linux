"""Pruebas del modo de ventanas con un Hyprland simulado (no toca la configuración real)."""
import os, subprocess, sys, tempfile
from pathlib import Path

here = Path(__file__).parent.resolve()
sys.path.insert(0, str(here.parent))
import parches
tmp = Path(tempfile.mkdtemp())
conf = tmp / "config"

MOCK = r'''
local log = {}
local function show(t)
  if type(t) ~= "table" then return tostring(t) end
  local keys = {} for k in pairs(t) do keys[#keys+1] = k end table.sort(keys)
  local out = {} for _, k in ipairs(keys) do out[#out+1] = k .. "=" .. show(t[k]) end
  return "{" .. table.concat(out, ",") .. "}"
end
hl = {
  bind = function(k, d) print("bind|" .. k .. "|" .. d) end,
  unbind = function(k) print("unbind|" .. k) end,
  config = function(t) print("config|" .. show(t)) end,
  gesture = function(t) print("gesture|" .. show(t)) end,
  dsp = { exec_cmd = function(c) return "exec " .. c end, layout = function(m) return "layout " .. m end },
}
dofile(arg[1])
'''
(tmp / "mock.lua").write_text(MOCK)

def lua():
    done = subprocess.run(["texlua", str(tmp / "mock.lua"), str(here / "lalo-ventanas.lua")], capture_output=True,
                          text=True, env=dict(os.environ, XDG_CONFIG_HOME=str(conf)))
    assert done.returncode == 0, done.stderr
    return done.stdout.strip().split("\n")

(tmp / "bin").mkdir()
for name in ("hyprctl", "notify-send"):
    p = tmp / "bin" / name
    p.write_text(f'#!/bin/sh\necho "{name} $*" >> {tmp}/log\n')
    p.chmod(0o755)

def sh(arg):
    return subprocess.run(["sh", str(here / "ventanas.sh"), arg], capture_output=True,
                          env=dict(os.environ, XDG_CONFIG_HOME=str(conf), PATH=f"{tmp}/bin:{os.environ['PATH']}")).returncode
state = lambda: (conf / "lalo-widgets" / "ventanas").read_text().strip()

out = lua()
assert len(out) == 1 and out[0].startswith("bind|SUPER + CTRL + ALT + V|exec sh"), out
print("ok: sin archivo de modo no cambia nada (solo el atajo para alternar)")
assert sh("alternar") == 0 and state() == "desplazables"
out = lua()
assert any("layout=scrolling" in l for l in out)
for l in [l for l in out if l.startswith("unbind|")]:
    key = l.split("|")[1]
    assert any(o.startswith(f"bind|{key}|layout ") for o in out[out.index(l):]), key
assert sum(l.startswith("gesture|") for l in out) == 3 and "action=unset" in [l for l in out if l.startswith("gesture|")][0]
print("ok: desplazables aplica layout,", sum(l.startswith("unbind|") for l in out), "atajos y gestos")
assert sh("alternar") == 0 and state() == "clasicas" and len(lua()) == 1
assert sh("desplazables") == 0 and sh("clasicas") == 0 and state() == "clasicas"
assert sh("otra; rm") == 2 and state() == "clasicas"
assert (tmp / "log").read_text().count("hyprctl reload") == 4
print("ok: alternar, volver a clásicas y argumentos inválidos")

# Los atajos nuevos no pisan otros de end-4 (salvo los reemplazados a propósito)
if len(sys.argv) > 1:
    root = Path(sys.argv[1])
    end4 = (root / "hypr/hyprland/keybinds.lua").read_text()
    for key in ("SUPER + CTRL + ALT + V", "SUPER + ALT + Up", "SUPER + ALT + Down", "SUPER + ALT + Left", "SUPER + ALT + Right"):
        parts = set(key.replace(" ", "").split("+"))
        import re
        assert not any(set(m.replace(" ", "").split("+")) == parts for m in re.findall(r'hl\.bind\("([^"]+)"', end4)), key
    assert 'fingers = 3,\n    direction = "swipe",\n    action = "move"' in (root / "hypr/hyprland/general.lua").read_text()
    for rel, fn in parches.ARCHIVOS.items():
        old = (root / rel).read_text() if (root / rel).exists() else ""
        new = fn(old)
        assert parches.quitar(new) == old and fn(new) == new, rel
    # la línea añadida: carga el módulo y, si falla, no rompe el resto de la configuración
    line = parches.ventanas("")
    (tmp / "load.lua").write_text('hl = { exec_cmd = function(c) print("aviso") end }\n' + line + 'print("sigue")\n')
    done = subprocess.run(["texlua", str(tmp / "load.lua")], capture_output=True, text=True, cwd=tmp)
    lines = done.stdout.split()
    assert done.returncode == 0 and lines[0] == "aviso" and lines[-1] == "sigue", done
    print("PARCHES OK", len(parches.ARCHIVOS))
print("VENTANAS OK")
