#!/usr/bin/env python3
"""Lógica de kali.py en Linux con podman, distrobox y sudo de mentira (nada real se instala)."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
AQUI = Path(__file__).resolve().parent
mal = 0
def ve(ok, t):
    global mal; mal += not ok; print("bien" if ok else "MAL ", t)
with tempfile.TemporaryDirectory() as t:
    t = Path(t); b = t / "bin"; b.mkdir()
    def pon(n, c): (b / n).write_text("#!/bin/sh\n" + c); (b / n).chmod(0o755)
    pon("podman", f'case "$1 $2" in "container exists") test -f {t}/hay;; *) exit 0;; esac\n')
    pon("distrobox", f'echo "$*" >> {t}/log\ncase $1 in create) touch {t}/hay;; rm) rm -f {t}/hay;; enter) exit $(cat {t}/falla 2>/dev/null || echo 0);; esac\n')
    pon("sudo", f'echo "sudo $*" >> {t}/log\n')
    pon("kitty", f'echo "kitty $*" >> {t}/log\n')
    env = {**os.environ, "PATH": f"{b}:{os.environ['PATH']}", "HOME": str(t), "XDG_CONFIG_HOME": str(t / "c"), "XDG_DATA_HOME": str(t / "d")}
    env.pop("LALO_KALI_PRUEBA", None)
    prog = f"""import sys, runpy, collections, shutil
sys.path.insert(0, {str(AQUI)!r}); sys.dont_write_bytecode = True
import kali; kali.libre = lambda: LIBRE
sys.exit(kali.main(sys.argv[1:]))"""
    def k(que, entra="", libre=100):
        r = subprocess.run([sys.executable, "-c", prog.replace("LIBRE", str(libre)), que], input=entra, text=True, capture_output=True, env=env, timeout=30)
        return r.returncode, r.stdout + r.stderr
    def log(): return (t / "log").read_text() if (t / "log").exists() else ""
    def est(): return json.loads(k("estado")[1])
    ve(not est()["instalado"], "al inicio no está")
    k("_instalar", "\n\n"); ve("create" not in log(), "Enter = No: no crea nada")
    k("_instalar", "1\n\n", 40); ve("create" not in log(), "sin espacio para «todo»: no crea nada")
    (t / "falla").write_text("1"); r = k("_instalar", "1\ns\n\n")
    ve(r[0] == 1 and est()["a_medias"], "si la descarga falla queda a medias")
    import base64, re
    guiones = "".join(base64.b64decode(x).decode() for x in re.findall(r"echo (\S+) \| base64", log()))
    ve("kali-linux-everything" in guiones and "docker.io/kalilinux/kali-rolling" in log(), "imagen y metapaquete oficiales")
    (t / "falla").unlink(); r = k("_instalar", "s\ns\n\n")
    ve(r[0] == 0 and est()["instalado"] and log().count("create ") == 1, "continúa sin volver a crear")
    k("_quitar", "\n\n"); ve(est()["instalado"], "quitar: por defecto No")
    k("_quitar", "s\nn\n\n"); ve(not est()["instalado"] and (t / "d/lalo-widgets/kali").exists(), "quitar conserva la carpeta si se dice que no")
    k("ofrecer"); k("ofrecer")
    import time; time.sleep(.5)
    ve(log().count("kitty") == 1, "se ofrece una sola vez")
print(mal, "mal"); sys.exit(bool(mal))
