"""Pruebas con un /sys, /proc, lsblk y udisksctl simulados (no toca ningún disco real)."""
import json, os, select, subprocess, sys, tempfile, time
from pathlib import Path

here = Path(__file__).parent
fake = Path(tempfile.mkdtemp())
def put(path, text):
    p = fake / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(str(text) + "\n")

def stat(busy):
    return "\n".join(f"{n} {busy} 0 0 {1000 - busy} 0 0 0 0" for n in ["cpu"] + [f"cpu{i}" for i in range(12)])
put("proc/stat", stat(100))
put("proc/meminfo", "MemTotal: 65536000 kB\nMemAvailable: 49152000 kB")
for key, value in {"name": "coretemp", "temp1_input": 52000, "temp1_label": "Package id 0", "temp1_crit": 100000,
                   "temp2_input": 49000, "temp2_label": "Core 0", "temp3_input": -5}.items():
    put(f"sys/class/hwmon/hwmon0/{key}", value)
put("sys/class/hwmon/hwmon1/name", "nvme"); put("sys/class/hwmon/hwmon1/temp1_input", 38000)
for key, value in {"type": "Battery", "capacity": 63, "status": "Charging", "energy_now": 52_000_000,
                   "energy_full": 76_000_000, "energy_full_design": 90_000_000, "power_now": 30_000_000,
                   "cycle_count": 212}.items():
    put(f"sys/class/power_supply/BAT0/{key}", value)
for key, value in {"type": "Battery", "scope": "Device", "capacity": 10}.items():
    put(f"sys/class/power_supply/mouse/{key}", value)
put("sys/bus/pci/devices/0000:01:00.0/vendor", "0x10de")
put("sys/bus/pci/devices/0000:01:00.0/class", "0x030200")
put("sys/bus/pci/devices/0000:01:00.0/power/runtime_status", "suspended")

def part(name, mounts, fs="ext4", **extra):
    return dict(name=name, path=f"/dev/{name}", type="part", size=10**11, fstype=fs, label=None,
                mountpoints=mounts, fsused=4 * 10**10, fssize=10**11, **extra)
def disk(name, tran, children, rm=False):
    return dict(name=name, path=f"/dev/{name}", type="disk", size=5 * 10**11, fstype=None, label=None,
                mountpoints=[None], tran=tran, rm=rm, model=f"Disco {name} ", children=children)
DISKS = [disk("nvme0n1", "nvme", [part("nvme0n1p1", ["/boot"], "vfat"), part("nvme0n1p2", ["/"], "btrfs")]),
         disk("sda", "sata", [part("sda1", [None], "ntfs")]),
         disk("sdb", "usb", [part("sdb1", ["/run/media/x/USB"], "exfat")], rm=True),
         disk("sdc", "usb", [dict(part("sdc1", [None], "crypto_LUKS"),
                                  children=[dict(part("dm-0", ["/run/media/x/Cifrado"]), type="crypt")])]),
         disk("sdd", "usb", [part("sdd1", ["/home"])])]   # sistema en USB: nunca extraer
put("lsblk.json", json.dumps({"blockdevices": DISKS}))
log = fake / "log"
for name, body in {"lsblk": f"cat {fake}/lsblk.json", "sync": "",
                   "udisksctl": f'echo "$@" >> {log}\n[ -e {fake}/busy ] && [ "$1" = unmount ] && {{ echo "target is busy" >&2; exit 1; }}\nexit 0'}.items():
    p = fake / "bin" / name
    p.parent.mkdir(exist_ok=True)
    p.write_text(f"#!/bin/sh\n{body}\n")
    p.chmod(0o755)

os.environ.update(LALO_SYS=str(fake / "sys"), LALO_PROC=str(fake / "proc"), PATH=f"{fake}/bin:{os.environ['PATH']}")
sys.path.insert(0, str(here)); sys.path.insert(0, str(here.parent))
import sistema, parches

cpu = sistema.Cpu()
put("proc/stat", stat(100).replace(" 100 0 0 900", " 600 0 0 1400"))
u = cpu.usage()
assert u["total"] == 50 and len(u["threads"]) == 12 and u["threads"][11]["use"] == 50, u
assert sistema.memory()["used"] == 16384000 * 1024
temps = sistema.temperatures()
assert [t["c"] for t in temps] == [52, 49, 38] and temps[0]["group"] == "CPU" and temps[2]["group"] == "SSD NVMe"
assert sistema.Gpu().read()["label"] == "en reposo"
bats = sistema.batteries()
assert len(bats) == 1 and bats[0]["health"] == 84.4 and bats[0]["hours"] == 0.8 and bats[0]["watts"] == 30, bats
print("ok: CPU por hilo, memoria, temperaturas, GPU en reposo, batería")

d = {x["name"]: x for x in sistema.drives()}
assert [n for n, x in d.items() if x["external"]] == ["sdb", "sdc"], d
assert d["nvme0n1"]["system"] and d["sdd"]["system"] and not d["sda"]["external"]
for name in ("nvme0n1", "sda", "sdd", "nada", "sdb; rm"):
    assert not sistema.eject(name)[0], name
assert not log.exists()
print("ok: internos y sistema protegidos")
assert sistema.eject("sdb")[0]
assert log.read_text().split("\n")[:2] == ["unmount -b /dev/sdb1", "power-off -b /dev/sdb"]
log.unlink()
assert sistema.eject("sdc")[0]
assert log.read_text().strip().split("\n") == ["unmount -b /dev/dm-0", "lock -b /dev/sdc1", "power-off -b /dev/sdc"]
log.unlink()
(fake / "busy").touch()
ok, message = sistema.eject("sdb")
assert not ok and "en uso" in message and "power-off" not in log.read_text()
(fake / "busy").unlink(); log.unlink()
print("ok: extraer, cifrado, disco ocupado no se apaga ni se fuerza")

p = subprocess.Popen([sys.executable, str(here / "sistema.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
p.stdin.write(b'basura\n{"op":"ejectAll"}\n'); p.stdin.flush()
data, end = b"", time.time() + 8
while time.time() < end and b'"done"' not in data:
    if select.select([p.stdout], [], [], 0.1)[0]:
        data += os.read(p.stdout.fileno(), 100000)
p.stdin.close(); p.wait(5)
rows = [json.loads(l) for l in data.decode().splitlines()]
assert any("cpu" in r for r in rows) and any("drives" in r for r in rows) and any(r.get("done") for r in rows)
assert [r["eject"]["drive"] for r in rows if r.get("eject", {}).get("state") == "ok"] == ["sdb", "sdc"]
print("ok: puente en vivo y 'extraer todos'")
print("SISTEMA OK")

if len(sys.argv) > 1:
    root = Path(sys.argv[1])
    for rel, fn in parches.ARCHIVOS.items():
        old = (root / rel).read_text() if (root / rel).exists() else ""
        new = fn(old)
        assert parches.quitar(new) == old and fn(new) == new, rel
    print("PARCHES OK", len(parches.ARCHIVOS))
