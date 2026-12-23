#!/usr/bin/env python3
"""Vida de la mascota: hambre, energía y cariño, despensa, casita, personalidad, récords, voz repetida y enlace con el celular.

Datos en ~/.local/share/lalo-widgets/mascota/vida.json. Las mismas reglas están en android/…/Vida.kt y las dos pasan
mascota/prueba-vida.json: si se cambia una regla aquí, se cambia allá.
Cómo se junta lo de dos equipos sin perder nada (`mezclar`):
  - lo que solo crece (comida ganada y gastada, focos, juegos…) se lleva por equipo y gana el número mayor de cada equipo;
  - lo que se reemplaza (barras, adornos, luz) lleva su hora y gana lo más nuevo.
Nunca se muere: las barras no bajan de 10.
"""
import fcntl
import hashlib
import hmac
import json
import os
import random
import secrets
import signal
import socket
import socketserver
import subprocess
import sys
import threading
import time
from array import array
from datetime import datetime, timedelta
from pathlib import Path

DIR = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "lalo-widgets/mascota"
VIDA = DIR / "vida.json"
ENLACE = DIR / "enlace.json"
PUERTO = int(os.environ.get("LALO_PUERTO", 1763))                       # dentro del rango que ya abre PozolPhone (KDE Connect, 1714-1764)

BARRAS = {"comida": 70.0, "energia": 70.0, "carino": 60.0}
BAJA = {"comida": 1.5, "energia": 1.2, "carino": 1.0}      # puntos por hora
DESCANSA = 25.0                                            # energía por hora con la luz apagada
RASGOS = ("dormilon", "chismoso", "jugueton", "grunon")
CUENTAS = ("pendientes", "focos", "habitos", "juegos", "caricias")
JUEGOS = ("atrapar", "columpio")
LUGARES = ("izq", "der", "arriba", "piso")


def _catalogo():
    aqui = Path(__file__).resolve().parent
    for p in (aqui / "mascota-catalogo.json", aqui / "compartido/mascota-catalogo.json"):
        try:
            return json.loads(p.read_text())
        except (OSError, ValueError):
            continue
    return {"comidas": [], "adornos": []}


CAT = _catalogo()
COMIDAS = {c["id"]: c for c in CAT["comidas"]}
ADORNOS = {a["id"]: a for a in CAT["adornos"]}


# ---------- reglas (iguales en Vida.kt) ----------
def nueva(yo):
    return {"yo": yo, "barras": {k: {"v": n, "t": 0} for k, n in BARRAS.items()}, "cuenta": {}, "dias": {},
            "casa": {"izq": {"id": "alga", "t": 0}}, "luz": {"v": True, "t": 0}, "record": {}, "pagados": [], "vistos": ["alga"]}


def nivel(v, k, ahora):
    b = v["barras"][k]
    if not b["t"]:
        return b["v"]               # nadie la ha atendido todavía: espera
    ritmo = DESCANSA if k == "energia" and not v["luz"]["v"] else -BAJA[k]
    return max(10.0, min(100.0, b["v"] + ritmo * max(0, ahora - b["t"]) / 3600))


def mover(v, k, cuanto, ahora):
    v["barras"][k] = {"v": round(max(10.0, min(100.0, nivel(v, k, ahora) + cuanto)), 2), "t": ahora}


def dormida(v, ahora):
    return not v["luz"]["v"] and nivel(v, "energia", ahora) < 100


def despertar(v, ahora):
    """Si ya descansó por completo con la luz apagada, se prende sola."""
    if not v["luz"]["v"] and not dormida(v, ahora):
        mover(v, "energia", 0, ahora)
        v["luz"] = {"v": True, "t": ahora}


def sumar(v, clave, n=1):
    c = v["cuenta"].setdefault(v["yo"], {})
    c[clave] = c.get(clave, 0) + n


def total(v, clave):
    return sum(c.get(clave, 0) for c in v["cuenta"].values())


def despensa(v):
    return {i: n for i in COMIDAS if (n := max(0, total(v, "g:" + i) - total(v, "u:" + i)))}


def rasgo(v, cual, n, hoy):
    d = v["dias"].setdefault(hoy, {}).setdefault(v["yo"], {})
    d[cual] = d.get(cual, 0) + n


def personalidad(v, hoy):
    """Lo que más ha hecho contigo en 14 días; con menos de 6 puntos o empatada, tranquila."""
    desde = (datetime.strptime(hoy, "%Y-%m-%d") - timedelta(days=13)).strftime("%Y-%m-%d")
    s = {r: sum(e.get(r, 0) for d, eq in v["dias"].items() if desde <= d <= hoy for e in eq.values()) for r in RASGOS}
    orden = sorted(s.values(), reverse=True)
    return next(r for r in RASGOS if s[r] == orden[0]) if orden[0] >= 6 and orden[0] > orden[1] else "tranquilo"


def desbloqueados(v):
    return [i for i, a in ADORNOS.items()
            if all((v["record"].get(k, 0) if k in JUEGOS else total(v, k)) >= n for k, n in a["pide"].items())]


def dar_comida(v, n, azar):
    cuales = [azar.choice(list(COMIDAS)) for _ in range(n)]
    for i in cuales:
        sumar(v, "g:" + i)
    return cuales


def ganar(v, tipo, clave, ahora, azar, minutos=25):
    """Premio por pendiente, foco, hábito o día nuevo. Cada cosa paga una sola vez."""
    if clave in v["pagados"]:
        return []
    v["pagados"] = (v["pagados"] + [clave])[-80:]
    if tipo == "foco":
        mover(v, "energia", min(40, 5 + minutos), ahora)
        sumar(v, "focos")
        return dar_comida(v, 2 if minutos >= 25 else 1, azar)
    if tipo == "habito":
        mover(v, "carino", 8, ahora)
        sumar(v, "habitos")
        return dar_comida(v, 1, azar)
    if tipo == "pendiente":
        sumar(v, "pendientes")
        return dar_comida(v, 1, azar)
    return dar_comida(v, 2, azar)               # día nuevo


def alimentar(v, comida, personaje, ahora):
    c = COMIDAS.get(comida)
    if not c or not despensa(v).get(comida):
        return {"ok": False, "animo": "pensando", "texto": "Ya no hay. Termina un pendiente, un foco o juega para ganar comida"}
    if nivel(v, "comida", ahora) >= 96:
        return {"ok": False, "animo": "enojado", "texto": "¡Ya no me cabe nada!"}
    sumar(v, "u:" + comida)
    mover(v, "comida", c["llena"], ahora)
    if personaje in c["gusta"]:
        mover(v, "carino", 8, ahora)
        return {"ok": True, "animo": "comiendo", "favorito": True, "texto": "¡Mi favorito! ♥"}
    return {"ok": True, "animo": "comiendo", "favorito": False, "texto": "¡Qué rico!"}


def caricia(v, ahora):
    if ahora - v["barras"]["carino"]["t"] < 5:
        return False
    mover(v, "carino", 3, ahora)
    sumar(v, "caricias")
    return True


def banar(v, ahora):
    if ahora - v.get("bano", 0) >= 600:
        mover(v, "carino", 12, ahora)
        v["bano"] = ahora


def luz(v, prendida, ahora, hoy):
    despertar(v, ahora)
    if v["luz"]["v"] == prendida:
        return
    mover(v, "energia", 0, ahora)               # guarda el nivel de este momento
    v["luz"] = {"v": prendida, "t": ahora}
    if not prendida:
        rasgo(v, "dormilon", 2, hoy)


def jugar(v, cual, puntos, ahora, hoy, azar):
    despertar(v, ahora)
    antes = v["record"].get(cual, 0)
    v["record"][cual] = max(antes, puntos)
    sumar(v, "juegos")
    rasgo(v, "jugueton", 2, hoy)
    mover(v, "carino", 8, ahora)
    mover(v, "energia", -8, ahora)
    return {"record": puntos > antes, "premio": dar_comida(v, min(3, puntos // (5 if cual == "atrapar" else 40)), azar)}


def adornar(v, lugar, ident, ahora):
    if lugar in LUGARES and (not ident or (ident in desbloqueados(v) and ADORNOS[ident]["lugar"] == lugar)):
        v["casa"][lugar] = {"id": ident, "t": ahora}


def limpiar(d, ahora):
    """Lo que llega de fuera se rearma campo por campo: nada desconocido, ni números raros, ni horas del futuro."""
    def num(x, tope=1e9):
        return max(0, min(tope, x)) if isinstance(x, (int, float)) and not isinstance(x, bool) and x == x else 0

    def hora(x):
        return int(min(num(x, 1e12), ahora))

    def equipo(e):
        return isinstance(e, str) and 0 < len(e) <= 12 and e.isalnum()
    v = nueva("")
    d = d if isinstance(d, dict) else {}

    def sub(k):
        return d.get(k) if isinstance(d.get(k), dict) else {}
    for k in BARRAS:
        b = sub("barras").get(k)
        if isinstance(b, dict):
            v["barras"][k] = {"v": num(b.get("v"), 100), "t": hora(b.get("t"))}
    claves = set(CUENTAS) | {p + i for p in ("g:", "u:") for i in COMIDAS}
    for e, c in list(sub("cuenta").items())[:16]:
        if equipo(e) and isinstance(c, dict):
            v["cuenta"][e] = {k: int(num(n)) for k, n in c.items() if k in claves}
    for dia, eq in sorted(sub("dias").items())[-20:]:
        if isinstance(dia, str) and len(dia) == 10 and isinstance(eq, dict):
            v["dias"][dia] = {e: {r: int(num(n)) for r, n in c.items() if r in RASGOS}
                              for e, c in list(eq.items())[:16] if equipo(e) and isinstance(c, dict)}
    for lugar in LUGARES:
        a = sub("casa").get(lugar)
        if isinstance(a, dict) and (a.get("id") in ADORNOS and ADORNOS[a["id"]]["lugar"] == lugar or a.get("id") == ""):
            v["casa"][lugar] = {"id": a["id"], "t": hora(a.get("t"))}
    if sub("luz"):
        v["luz"] = {"v": sub("luz").get("v") is not False, "t": hora(sub("luz").get("t"))}
    v["record"] = {j: int(num(sub("record")[j], 100000)) for j in JUEGOS if j in sub("record")}
    return v


def mezclar(a, b):
    """Junta b en a. El orden no importa y repetirlo no cambia nada."""
    for k in BARRAS:
        x, y = a["barras"][k], b["barras"][k]
        if (y["t"], y["v"]) > (x["t"], x["v"]):
            a["barras"][k] = dict(y)
    for e, c in b["cuenta"].items():
        m = a["cuenta"].setdefault(e, {})
        for k, n in c.items():
            m[k] = max(m.get(k, 0), n)
    for dia, eq in b["dias"].items():
        for e, c in eq.items():
            m = a["dias"].setdefault(dia, {}).setdefault(e, {})
            for k, n in c.items():
                m[k] = max(m.get(k, 0), n)
    a["dias"] = {d: a["dias"][d] for d in sorted(a["dias"])[-20:]}
    for lugar, y in b["casa"].items():
        x = a["casa"].get(lugar)
        if not x or (y["t"], y["id"]) > (x["t"], x["id"]):
            a["casa"][lugar] = dict(y)
    if (b["luz"]["t"], b["luz"]["v"]) > (a["luz"]["t"], a["luz"]["v"]):
        a["luz"] = dict(b["luz"])
    for j, n in b["record"].items():
        a["record"][j] = max(a["record"].get(j, 0), n)
    return a


def compartible(v):
    return {k: v[k] for k in ("barras", "cuenta", "dias", "casa", "luz", "record")}


# ---------- archivo ----------
def hoy_():
    return datetime.now().strftime("%Y-%m-%d")


def cambiar(f):
    """Lee, aplica f y guarda con candado (también lo toca el servidor del enlace)."""
    DIR.mkdir(parents=True, exist_ok=True)
    with open(DIR / "vida.lock", "w") as candado:
        fcntl.flock(candado, fcntl.LOCK_EX)
        try:
            crudo = json.loads(VIDA.read_text())
            v = limpiar(crudo, int(time.time()))
            v.update(yo=crudo.get("yo") or secrets.token_hex(4), pagados=crudo.get("pagados") or [],
                     vistos=crudo.get("vistos") or [], bano=crudo.get("bano") or 0)
        except (OSError, ValueError, AttributeError):
            v = nueva(secrets.token_hex(4))
        r = f(v)
        libres = desbloqueados(v)
        nuevos = [i for i in libres if i not in v["vistos"]]
        v["vistos"] = libres
        v["resumen"] = {"despensa": despensa(v), "desbloqueados": libres, "personalidad": personalidad(v, hoy_()),
                        "cuentas": {k: total(v, k) for k in CUENTAS}}
        tmp = VIDA.with_suffix(".tmp")
        tmp.write_text(json.dumps(v, ensure_ascii=False, indent=1))
        tmp.replace(VIDA)
    r = r if isinstance(r, dict) else {"ok": True}
    if nuevos:
        r["nuevos"] = [ADORNOS[i]["nombre"] for i in nuevos]
    return r


def premiar(tipo, clave, minutos=25):
    """La llama mascota.py al terminar un pendiente, foco o hábito. Devuelve los nombres de la comida ganada."""
    r = cambiar(lambda v: {"premio": ganar(v, tipo, clave, int(time.time()), random, minutos)})
    return [COMIDAS[i]["nombre"] for i in r["premio"]]


# ---------- voz repetida (el micrófono se abre solo con el botón; nada se guarda) ----------
RITMO = 22050


def volumen(trozo):
    return (sum(x * x for x in trozo) / max(1, len(trozo))) ** 0.5


def eco():
    def di(e):
        print(json.dumps({"eco": e}), flush=True)
    formato = ["--format=s16le", "--channels=1", "--raw"]
    try:
        p = subprocess.Popen(["parec", *formato, f"--rate={RITMO}", "--latency-msec=50"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError:
        return di("sinmicro")
    signal.signal(signal.SIGTERM, lambda *_: (p.kill(), sys.exit(0)))
    di("oyendo")
    paso = RITMO // 20                                     # 50 ms
    fondo, previo, voz, callado = [], [], array("h"), 0
    hablo = False
    try:
        for k in range(20 * 14):
            b = p.stdout.read(paso * 2)
            if len(b) < paso * 2:
                break
            t = array("h", b)
            r = volumen(t)
            if len(fondo) < 6:
                fondo.append(r)
                continue
            fuerte = r > max(300, 2.5 * sorted(fondo)[2])
            if not hablo:
                previo = (previo + [t])[-4:]
                if fuerte:
                    hablo = True
                    for x in previo:
                        voz.extend(x)
                elif k > 20 * 6:
                    break
                continue
            voz.extend(t)
            callado = 0 if fuerte else callado + 1
            if callado >= 16 or len(voz) > RITMO * 8:
                break
    finally:
        p.kill()
    if not hablo:
        return di("silencio")
    di("hablando")
    tope = max(1, max(abs(x) for x in voz))
    ganancia = min(6, 26000 / tope)
    fuera = array("h", (int(x * ganancia) for x in voz))
    subprocess.run(["pacat", *formato, f"--rate={int(RITMO * 1.55)}"], input=fuera.tobytes(), stderr=subprocess.DEVNULL)   # más rápido = más agudo
    di("fin")


# ---------- enlace con el celular ----------
LETRAS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def codigo(nuevo=False):
    try:
        if not nuevo:
            return json.loads(ENLACE.read_text())["codigo"]
    except (OSError, ValueError, KeyError):
        pass
    c = "".join(secrets.choice(LETRAS) for _ in range(10))
    DIR.mkdir(parents=True, exist_ok=True)
    fd = os.open(ENLACE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"codigo": c}, f)
    return c


def firma(cod, *partes):
    return hmac.new(cod.encode(), "|".join(partes).encode(), hashlib.sha256).hexdigest()


def atender(linea, cod):
    """Mensaje del celular → respuesta firmada, o None si la firma no cuadra."""
    try:
        m = json.loads(linea)
        n, d, h = str(m["n"]), str(m["d"]), str(m["h"])
        if not hmac.compare_digest(h, firma(cod, "p", n, d)):
            return None
        otro = json.loads(d)
    except (ValueError, KeyError, TypeError):
        return None
    caja = {}

    def f(v):
        mezclar(v, limpiar(otro, int(time.time())))
        caja["v"] = compartible(v)
    cambiar(f)
    d = json.dumps(caja["v"], ensure_ascii=False)
    return json.dumps({"d": d, "h": firma(cod, "r", n, d)})


def servir():
    cod = codigo()

    class Mano(socketserver.StreamRequestHandler):
        timeout = 5

        def handle(self):
            try:
                r = atender(self.rfile.readline(262144), cod)
                if r:
                    self.wfile.write(r.encode() + b"\n")
                    print(json.dumps({"enlace": int(time.time())}), flush=True)
            except OSError:
                pass

    class Servidor(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    def busca():                                       # el celular pregunta «¿quién tiene este código?» en la red
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        u.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        u.bind(("0.0.0.0", PUERTO))
        while True:
            b, de = u.recvfrom(1024)
            try:
                m = json.loads(b)
                n = str(m["n"])
                if hmac.compare_digest(str(m["h"]), firma(cod, "q", n)):
                    u.sendto(json.dumps({"h": firma(cod, "a", n)}).encode(), de)
            except (ValueError, KeyError, TypeError, OSError):
                continue
    while True:                                        # ocupado: suele ser la copia anterior, que se está cerrando
        try:
            s = Servidor(("0.0.0.0", PUERTO), Mano)
            break
        except OSError:
            print(json.dumps({"ocupado": True}), flush=True)
            time.sleep(5)
    with s:
        threading.Thread(target=busca, daemon=True).start()
        print(json.dumps({"codigo": cod}), flush=True)
        s.serve_forever()


# ---------- órdenes ----------
def main(a):
    """dia | dar COMIDA PERSONAJE | caricia | bano | luz on/off | jugar CUAL PUNTOS | adornar LUGAR [ID] | rasgo CUAL [N]
    | eco | codigo [nuevo] | servir"""
    cmd, ahora, hoy = (a[0] if a else ""), int(time.time()), hoy_()
    x = a[1] if len(a) > 1 else ""
    y = a[2] if len(a) > 2 else ""
    if cmd == "eco":
        return eco()
    if cmd == "servir":
        return servir()
    if cmd == "codigo":
        r = {"codigo": codigo(x == "nuevo")}
    elif cmd == "dia":
        def f(v):
            despertar(v, ahora)
            if v["barras"]["comida"]["t"] and nivel(v, "comida", ahora) < 20 and "dia" + hoy not in v["pagados"]:
                rasgo(v, "grunon", 2, hoy)
            return {"premio": ganar(v, "dia", "dia" + hoy, ahora, random)}
        r = cambiar(f)
    elif cmd == "dar":
        r = cambiar(lambda v: alimentar(v, x, y, ahora))
    elif cmd == "caricia":
        r = cambiar(lambda v: {"ok": caricia(v, ahora)})
    elif cmd == "bano":
        r = cambiar(lambda v: banar(v, ahora))
    elif cmd == "luz":
        r = cambiar(lambda v: luz(v, x == "on", ahora, hoy))
    elif cmd == "jugar" and x in JUEGOS:
        r = cambiar(lambda v: jugar(v, x, int(y), ahora, hoy, random))
    elif cmd == "adornar":
        r = cambiar(lambda v: adornar(v, x, y, ahora))
    elif cmd == "rasgo" and x in RASGOS:
        r = cambiar(lambda v: rasgo(v, x, int(y or 1), hoy))
    else:
        sys.exit(main.__doc__)
    if "premio" in r:
        r["premio"] = [COMIDAS[i]["nombre"] for i in r["premio"]]
    print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
