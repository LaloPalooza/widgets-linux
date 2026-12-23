"""Pruebas de la vida de la mascota contra prueba-vida.json (la misma que pasa Android) y del enlace con el celular.
Uso: python3 mascota/prueba.py   (usa una carpeta temporal; no toca los datos reales)"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
tmp = tempfile.TemporaryDirectory()
os.environ["XDG_DATA_HOME"] = tmp.name
sys.path.insert(0, str(AQUI))
os.environ["LALO_PUERTO"] = "17630"          # por si la mascota de verdad ya está usando el suyo
import mascota_vida as V  # noqa: E402

P = json.loads((AQUI / "prueba-vida.json").read_text())


def aplicar(v, o):
    c, t, *x = o
    {"sumar": lambda: V.sumar(v, x[0], x[1]), "dar": lambda: V.alimentar(v, x[0], x[1], t), "mover": lambda: V.mover(v, x[0], x[1], t),
     "caricia": lambda: V.caricia(v, t), "bano": lambda: V.banar(v, t), "luz": lambda: V.luz(v, x[0], t, x[1]),
     "rasgo": lambda: V.rasgo(v, x[0], x[1], x[2]), "record": lambda: v["record"].update({x[0]: x[1]}),
     "adornar": lambda: V.adornar(v, x[0], x[1], t)}[c]()


def revisar(nombre, v, e, t, hoy):
    for k in V.BARRAS:
        assert abs(V.nivel(v, k, t) - e[k]) < 0.02, (nombre, k, V.nivel(v, k, t), e[k])
    assert (V.dormida(v, t), V.despensa(v), V.personalidad(v, hoy), V.desbloqueados(v)) == (
        e["dormida"], e["despensa"], e["personalidad"], e["desbloqueados"]), nombre
    assert {k: a["id"] for k, a in v["casa"].items()} == e["casa"], nombre


for c in P["casos"]:
    v = V.nueva("aa")
    for o in c["ops"]:
        aplicar(v, o)
    revisar(c["nombre"], v, c["espera"], c["ahora"], c["hoy"])
m = P["mezcla"]
for x, y in ((m["a"], m["b"]), (m["b"], m["a"])):
    v = V.mezclar(V.limpiar(x, m["ahora"]), V.limpiar(y, m["ahora"]))
    revisar("mezcla", v, m["espera"], m["ahora"], m["hoy"])
    revisar("mezcla repetida", V.mezclar(v, V.limpiar(y, m["ahora"])), m["espera"], m["ahora"], m["hoy"])
b = P["basura"]
revisar("basura", V.limpiar(b["d"], b["ahora"]), b["espera"], b["ahora"], b["hoy"])
assert V.firma(P["firma"]["codigo"], *P["firma"]["partes"]) == P["firma"]["h"]

# premios: cada cosa paga una vez
import random  # noqa: E402
v = V.nueva("aa")
assert len(V.ganar(v, "foco", "f1", 1000, random, 25)) == 2 and V.ganar(v, "foco", "f1", 1000, random, 25) == []

# enlace: servidor de verdad, buscarlo por UDP y juntar por TCP; con otro código no contesta
s = subprocess.Popen([sys.executable, str(AQUI / "mascota.py"), "vida", "servir"], stdout=subprocess.PIPE, text=True)
try:
    cod = json.loads(s.stdout.readline())["codigo"]
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    u.settimeout(1)
    u.sendto(b'{"n":"x","h":"malo"}', ("127.0.0.1", V.PUERTO))
    u.sendto(json.dumps({"n": "7", "h": V.firma(cod, "q", "7")}).encode(), ("127.0.0.1", V.PUERTO))
    assert json.loads(u.recv(999))["h"] == V.firma(cod, "a", "7")

    def manda(codigo, d):
        with socket.create_connection(("127.0.0.1", V.PUERTO), 3) as c:
            c.sendall((json.dumps({"n": "1", "d": d, "h": V.firma(codigo, "p", "1", d)}) + "\n").encode())
            return c.makefile().readline()
    assert manda("OTROCODIGO", json.dumps(m["a"])) == ""
    r = json.loads(manda(cod, json.dumps(m["a"])))
    assert r["h"] == V.firma(cod, "r", "1", r["d"]) and json.loads(r["d"])["cuenta"]["aa"]["g:taco"] == 5
    assert json.loads(V.VIDA.read_text())["resumen"]["despensa"]["taco"] == 4
finally:
    s.kill()
assert oct(V.ENLACE.stat().st_mode)[-3:] == "600"


def corre(*a):
    return json.loads(subprocess.run([sys.executable, str(AQUI / "mascota.py"), *a], capture_output=True, text=True, check=True).stdout)


assert len(corre("vida", "dia")["premio"]) == 2 and corre("vida", "dia")["premio"] == []
corre("decir", "anota comprar pan")
d = json.loads((V.DIR / "datos.json").read_text())["pendientes"][0]["id"]
assert len(corre("hecho", d)["premio"]) == 1 and corre("hecho", d)["premio"] == [] and corre("hecho", d)["premio"] == []
assert corre("vida", "jugar", "atrapar", "16")["record"] is True
print("MASCOTA OK", len(P["casos"]), "casos, mezcla, enlace y premios")
