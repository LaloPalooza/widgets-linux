"""Prueba de tareas.py en una carpeta temporal (HOME, autostart y systemctl falsos). No toca nada real.
Uso: python3 tareas/prueba.py"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

aqui = Path(__file__).parent
tmp = Path(tempfile.mkdtemp())
home, xdg = tmp / "home", tmp / "xdg"
cfg = home / ".config"
(cfg / "hypr/hyprland").mkdir(parents=True)
(cfg / "hypr/custom").mkdir(parents=True)
(cfg / "autostart").mkdir(parents=True)
(cfg / "systemd/user").mkdir(parents=True)
(xdg / "autostart").mkdir(parents=True)
(cfg / "hypr/hyprland/execs.lua").write_text('hl.on("hyprland.start", function ()\n    hl.exec_cmd("qs -c $qsConfig")\n'
                                            '    hl.exec_cmd("hypridle")\nend)\n')
propio = cfg / "hypr/custom/execs.lua"
propio.write_text('hl.on("hyprland.start", function ()\n    hl.exec_cmd("syncthing --no-browser") -- mío\n'
                  '    -- hl.exec_cmd("comentada por Lalo")\nend)\n')
(xdg / "autostart/nube.desktop").write_text("[Desktop Entry]\nName=Nube\nExec=nube --tray\n")
(xdg / "autostart/plasma.desktop").write_text("[Desktop Entry]\nName=Plasma\nExec=plasmashell\nOnlyShowIn=KDE;\n")
(cfg / "autostart/mia.desktop").write_text("[Desktop Entry]\nName=Mía\nExec=mia\nHidden=false\n")
(cfg / "systemd/user/respaldo.service").write_text("[Service]\nExecStart=true\n")
estado = tmp / "svc.json"
estado.write_text(json.dumps({"pipewire.service": "enabled", "respaldo.service": "disabled",
                              "otro-del-sistema.service": "disabled", "sincro.service": "enabled"}))
bin_ = tmp / "bin"
bin_.mkdir()
(bin_ / "systemctl").write_text(f"""#!{sys.executable}
import json, sys
e = json.load(open({str(estado)!r})); a = sys.argv[2:]
if a[0] == "list-unit-files":
    print("\\n".join(f"{{k}} {{v}} enabled" for k, v in e.items()))
elif a[0] in ("enable", "disable"):
    e[a[1]] = a[0] + "d"; json.dump(e, open({str(estado)!r}, "w"))
""")
(bin_ / "systemctl").chmod(0o755)


def correr(*args):
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_DIRS=str(xdg), PATH=f"{bin_}:{os.environ['PATH']}")
    env.pop("XDG_CONFIG_HOME", None)
    r = subprocess.run([sys.executable, str(aqui / "tareas.py"), *args], env=env, capture_output=True, text=True, timeout=30)
    return json.loads(r.stdout.splitlines()[-1])


def entradas():
    return {e["nombre"]: e for e in correr("inicio")["inicio"]}


e = entradas()
assert set(e) == {"syncthing", "qs", "hypridle", "Nube", "Mía", "pipewire", "respaldo", "sincro"}, sorted(e)
assert e["qs"]["editable"] is False and e["syncthing"]["editable"] and e["pipewire"]["editable"] is False
assert e["respaldo"]["activo"] is False and e["sincro"]["activo"] and e["Nube"]["activo"]
print("inicio ok:", sorted(e))

# Apagar y volver a encender cada tipo
for nombre in ("syncthing", "Nube", "Mía", "sincro"):
    assert correr("inicio-poner", e[nombre]["id"], "0").get("ok"), nombre
x = entradas(); assert all(not x[n]["activo"] for n in ("syncthing", "Nube", "Mía", "sincro")), {n: x.get(n) for n in ("syncthing", "Nube", "Mía", "sincro")}
assert '    -- lalo-off hl.exec_cmd("syncthing --no-browser") -- mío' in propio.read_text()
assert "Hidden=true" in (cfg / "autostart/nube.desktop").read_text()
for nombre in ("syncthing", "Nube", "Mía", "sincro"):
    assert correr("inicio-poner", e[nombre]["id"], "1").get("ok"), nombre
assert all(entradas()[n]["activo"] for n in ("syncthing", "Nube", "Mía", "sincro"))
assert '    hl.exec_cmd("syncthing --no-browser") -- mío' in propio.read_text()
assert not (cfg / "autostart/nube.desktop").exists()                    # se borró solo nuestra anulación
assert (cfg / "autostart/mia.desktop").read_text() == "[Desktop Entry]\nName=Mía\nExec=mia\n"
assert "comentada por Lalo" in propio.read_text()
# Protegidos
assert "error" in correr("inicio-poner", e["qs"]["id"], "0")
assert "error" in correr("inicio-poner", e["pipewire"]["id"], "0")
assert "error" in correr("inicio-poner", "xdg:../../x.desktop", "0")
print("activar/desactivar ok")

# Procesos: un hijo propio aparece, se baja su prioridad y se finaliza
hijo = subprocess.Popen(["sleep", "60"])
env = dict(os.environ, HOME=str(home))
p = subprocess.Popen([sys.executable, str(aqui / "tareas.py"), "procesos"], env=env, stdout=subprocess.PIPE, text=True)
datos = json.loads(p.stdout.readline())
p.kill()
mio = next(x for x in datos["procesos"] if x["pid"] == hijo.pid)
assert mio["nombre"] == "sleep" and mio["mio"] and mio["ram"] > 0, mio
assert correr("prioridad", str(hijo.pid)).get("ok") and os.getpriority(os.PRIO_PROCESS, hijo.pid) >= 10
assert correr("ubicacion", str(hijo.pid))["carpeta"].endswith("bin")
assert correr("senal", str(hijo.pid), "TERM").get("ok")
hijo.wait(5)
assert "error" in correr("senal", str(hijo.pid), "KILL")
if os.getuid() != 0:
    assert "error" in correr("senal", "1", "TERM")
print("TAREAS OK")
