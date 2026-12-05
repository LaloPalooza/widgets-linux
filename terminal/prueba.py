"""Prueba real con tmux (en un socket aparte que se cierra al terminar) y parches."""
import json, os, select, subprocess, sys, tempfile, time
from pathlib import Path

here = Path(__file__).parent
sys.path.insert(0, str(here))
sys.path.insert(0, str(here.parent))
home = tempfile.mkdtemp()
env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home + "/.config", LALO_TERM_SOCKET=f"prueba-{os.getpid()}",
           SHELL="/bin/bash", LANG="C.UTF-8", LC_ALL="C.UTF-8")
Path(home, ".bash_profile").write_text("PS1='$ '\n")

class Bridge:
    def __init__(self):
        self.p = subprocess.Popen([sys.executable, str(here / "term.py")], env=env, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True, bufsize=1)
        self.frame, self.buffer = None, ""
    def send(self, op, **data):
        self.p.stdin.write(json.dumps(dict(op=op, **data)) + "\n")
    def until(self, condition, label):
        end = time.time() + 8
        while time.time() < end:
            if select.select([self.p.stdout], [], [], 0.1)[0]:
                self.buffer += os.read(self.p.stdout.fileno(), 200000).decode(errors="replace")
                *full, self.buffer = self.buffer.split("\n")
                for line in full:
                    self.frame = json.loads(line)
            if self.frame and condition(self.frame):
                print("ok:", label)
                return self.frame
        raise AssertionError(f"{label}\n{self.text(self.frame) if self.frame else 'sin cuadros'}")
    def run(self, command):
        self.send("text", data=command)
        self.send("key", data="Enter")
    @staticmethod
    def text(frame):
        return "\n".join("".join(r[0] for r in line) for line in frame["lines"])
    def close(self):
        self.p.stdin.close()
        self.p.wait(5)

try:
    b = Bridge()
    b.send("resize", cols=50, rows=12)
    b.until(lambda f: "$" in b.text(f) and len(f["lines"]) == 12, "arranca la shell")
    b.run("stty size")
    b.until(lambda f: "\n12 50" in b.text(f), "tamaño real de la terminal")
    b.send("resize", cols=70, rows=16)
    time.sleep(0.6)          # tmux aplica el tamaño con un pequeño retardo
    b.run("stty size")
    b.until(lambda f: "\n16 70" in b.text(f) and len(f["lines"]) == 16, "cambiar tamaño")
    b.send("resize", cols=50, rows=12)
    b.run("clear")
    b.until(lambda f: "stty" not in b.text(f), "shell lista")
    b.run("echo canción-ñandú-$((6*7))")
    b.until(lambda f: "canción-ñandú-42" in b.text(f), "texto con acentos y Enter")
    b.run("printf '\\033[31mROJO\\033[0m \\033[38;5;208mNARANJA\\033[0m\\n'")
    b.until(lambda f: any(r[0] == "ROJO" and r[1] == 1 for l in f["lines"] for r in l)
            and any(r[0] == "NARANJA" and r[1] == "#ff8700" for l in f["lines"] for r in l), "colores")
    assert any(r[3] & 16 for l in b.frame["lines"] for r in l), "cursor"
    b.send("new")
    f = b.until(lambda f: len(f["tabs"]) == 2 and f["tabs"][1]["active"] and "canción" not in b.text(f), "pestaña nueva")
    first = f["tabs"][0]["id"]
    b.run("sleep 30")
    b.until(lambda f: f["tabs"][1]["title"] == "sleep", "título según el programa")
    b.send("key", data="C-c")
    b.until(lambda f: f["tabs"][1]["title"] != "sleep", "Ctrl+C")
    b.send("select", id=first)
    b.until(lambda f: "canción-ñandú-42" in b.text(f), "volver a la primera")
    b.close()                       # equivale a cerrar la barra
    b = Bridge()
    b.send("resize", cols=50, rows=12)
    b.until(lambda f: len(f["tabs"]) == 2 and "canción-ñandú-42" in b.text(f), "MEMORIA: todo sigue al reabrir")
    b.run("seq 1 60")
    b.until(lambda f: "\n60\n" in b.text(f), "salida larga")
    b.send("scroll", delta=40)
    b.until(lambda f: f["scroll"] == 40 and "\n20\n" in b.text(f), "historial")
    b.send("paste", data="echo pegado-ok")
    b.send("key", data="Enter")
    b.until(lambda f: "\npegado-ok" in b.text(f), "pegar")
    b.send("clear")
    b.until(lambda f: "$" in b.text(f) and "pegado" not in b.text(f) and "canción" not in b.text(f), "limpiar")
    b.send("scroll", delta=100)
    time.sleep(0.4)
    b.until(lambda f: f["scroll"] == 0, "historial borrado")
    b.send("key", data="Enter; kill-server")     # debe ignorarse
    b.send("select", id="; kill-server")
    b.p.stdin.write("basura\n")
    b.send("close", id=first)
    b.until(lambda f: len(f["tabs"]) == 1, "cerrar pestaña")
    b.send("close", id=b.frame["tabs"][0]["id"])
    b.until(lambda f: len(f["tabs"]) == 1 and "$" in b.text(f), "al cerrar la última se abre una nueva")
    b.close()
finally:
    subprocess.run(["tmux", "-L", env["LALO_TERM_SOCKET"], "kill-server"], capture_output=True)
print("TERMINAL OK")

# Parches sobre end-4, también con una pestaña extra en las mismas líneas (como el monitor)
import parches
root = Path(sys.argv[1])
for rel, fn in parches.ARCHIVOS.items():
    original = (root / rel).read_text()
    new = fn(original)
    assert new != original and fn(new) == new and parches.quitar(new) == original, rel
    print("parche ok:", rel)
side = (root / "quickshell/ii/modules/ii/sidebarLeft/SidebarLeftContent.qml").read_text()
with_monitor = side.replace('...(root.translatorEnabled ? [{"icon"', '{"icon": "thermostat", "name": "Monitor"},\n        ...(root.translatorEnabled ? [{"icon"')
with_monitor = with_monitor.replace("contentChildren: [", "contentChildren: [\n                    monitor.createObject(),")
patched = parches.lateral(with_monitor)
assert "thermostat" in patched and "monitor.createObject()" in patched and parches.quitar(patched) == with_monitor
print([l.strip() for l in patched.splitlines() if "// lalo" in l])
print("PARCHES OK")
