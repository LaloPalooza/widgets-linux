#!/usr/bin/env python3
"""Lógica de seguridad.py en Linux con pacman y sudo de mentira (nada se instala)."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
AQUI = Path(__file__).resolve().parent
mal = 0
def ve(ok, t):
    global mal; mal += not ok; print("bien" if ok else "MAL ", t)
PACMAN = r'''#!/usr/bin/env python3
import sys, os, pathlib
T = pathlib.Path(os.environ["FALSO"]); a = sys.argv[1:]; hay = T / "hay"; hay.touch(); H = hay.read_text().split()
ROTO, CHOCA = "nikto", "yara"
if a[0] == "-Qq": print("\n".join(H))
elif a[0] == "-Slq":
    ba = (T / "ba").exists()
    if a[1:] == ["blackarch"]: print("amass" if ba else "", end="")
    else: print("\n".join(["nmap", "sqlmap", "hashcat", "nikto", "yara"] + (["amass"] if ba else [])))
elif a[0] == "-Sp":
    if "nikto" in a: sys.exit(1)
    if "%s" in a: print(1000)
    elif "%r/%n" in a: print("\n".join("extra/" + x for x in a[4:]))
elif a[0] == "-Si": print("Installed Size  : 1.00 MiB")
elif a[0] == "-S":
    l = [x for x in a[1:] if x[0] != "-"]
    if "yara" in l: sys.exit(1)
    hay.write_text("\n".join(H + l))
elif a[0] == "-Rs": hay.write_text("\n".join(x for x in H if x not in a))
'''
with tempfile.TemporaryDirectory() as t:
    t = Path(t); b = t / "bin"; b.mkdir()
    def pon(n, c): (b / n).write_text(c); (b / n).chmod(0o755)
    pon("pacman", PACMAN)
    pon("sudo", f'#!/bin/sh\necho "sudo $*" >> {t}/log\ncase $1 in -v) exit 0;; sh) touch {t}/ba; exit 0;; esac\nexec "$@"\n')
    pon("kitty", f'#!/bin/sh\necho "kitty $*" >> {t}/log\n')
    pon("distrobox", f'#!/bin/sh\necho "distrobox $*" >> {t}/log\n')
    pon("podman", "#!/bin/sh\nexit 1\n")
    env = {**os.environ, "PATH": f"{b}:{os.environ['PATH']}", "HOME": str(t), "XDG_CONFIG_HOME": str(t / "c"), "FALSO": str(t)}
    prog = f"""import sys, collections, io
sys.path.insert(0, {str(AQUI)!r}); sys.dont_write_bytecode = True
import seguridad as s
U = collections.namedtuple("U", "total used free"); s.shutil.disk_usage = lambda p: U(1, 1, LIBRE * 10**9)
s.urllib.request.urlopen = lambda *a, **k: io.BytesIO(b"strap")
s.STRAP_SHA = SHA or s.hashlib.sha256(b"strap").hexdigest()
sys.exit(s.main(sys.argv[1:]))"""
    def k(*que, entra="", libre=100, sha=""):
        r = subprocess.run([sys.executable, "-c", prog.replace("LIBRE", str(libre)).replace("SHA or", repr(sha) + " or"), *que], input=entra, text=True, capture_output=True, env=env, timeout=30)
        return r.returncode, r.stdout + r.stderr
    def log(): return (t / "log").read_text() if (t / "log").exists() else ""
    def est(): return json.loads(k("estado")[1])
    def hay(): return (t / "hay").read_text().split()
    (t / "hay").write_text("sqlmap")
    e = est(); ns = [h["n"] for c in e["categorias"] for h in c["h"]]
    ve(len(e["categorias"]) == 9 and len(ns) == len(set(ns)) > 450, f"catálogo sin repetidas ({len(ns)})")
    k("_instalar", entra="\n\n"); ve("sudo" not in log(), "Enter en el menú = no hace nada")
    k("_instalar", "nmap", entra="\n\n"); ve("pacman" not in log(), "Enter al actualizar = No: no instala")
    k("_instalar", "nmap", entra="s\n\n\n"); ve(hay() == ["sqlmap"], "Enter al confirmar = No: no instala")
    k("_instalar", "nmap", entra="s\ns\n\n", libre=4); ve(hay() == ["sqlmap"], "sin espacio no instala")
    r = k("_instalar", "nmap,sqlmap,hashcat,nikto,yara,dalfox", entra="n\ns\ns\n\n")
    ve(sorted(hay()) == ["hashcat", "nmap", "sqlmap"] and "nikto" in r[1] and "yara" in r[1] and "sudo sh" not in log(), "sin BlackArch instala lo demás y avisa de las que fallan")
    k("_instalar", "amass", entra="s\ns\ns\n\n", sha="otro"); ve("sudo sh" not in log(), "BlackArch con huella distinta no se ejecuta")
    k("_instalar", "amass", entra="s\ns\ns\n\n"); ve("sudo sh" in log() and "amass" in hay(), "BlackArch con permiso: lo agrega e instala")
    ve(est()["propias"] == 3, "sqlmap ya estaba: no cuenta como propia")
    k("_quitar", entra="\n\n"); ve("nmap" in hay(), "quitar: por defecto No")
    k("_quitar", entra="s\n\n"); ve(hay() == ["sqlmap"] and est()["propias"] == 0, "quitar solo quita lo propio")
    d = t / "c/lalo-widgets"
    ve(not e["kali_viejo"], "sin Kali aparte no se ofrece quitarlo")
    (d / "kali.json").write_text('{"propio": true}'); ve(est()["kali_viejo"], "detecta el Kali aparte")
    k("_quitar-kali", entra="\n\n"); ve("distrobox" not in log(), "Kali aparte: por defecto No")
    k("_quitar-kali", entra="s\n\n"); ve("distrobox rm --force lalo-kali" in log() and not est()["kali_viejo"], "Kali aparte: lo quita con permiso")
    k("ofrecer"); k("ofrecer"); time.sleep(.5)
    ve(log().count("kitty") == 1, "se ofrece una sola vez")
print("TODO BIEN" if not mal else f"{mal} mal"); sys.exit(bool(mal))
