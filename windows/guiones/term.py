#!/usr/bin/env python3
"""term.py para Windows: mismos mensajes que el de Linux. En vez de tmux, un proceso propio guarda las pestañas de
PowerShell (ConPTY + pyte), así que siguen vivas aunque se cierre la barra lateral; termina al cerrar la interfaz."""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from multiprocessing.connection import Client, Listener
from pathlib import Path

DUENO = os.environ.get("LALO_PID", "0")
TUBO = rf"\\.\pipe\lalo-term-{os.environ.get('USERNAME', 'x')}-{DUENO}"
BOLD, UNDERLINE, INVERSE, DIM, CURSOR, ITALIC = 1, 2, 4, 8, 16, 32
NOMBRES = ["black", "red", "green", "brown", "blue", "magenta", "cyan", "white"]
COLOR = {"default": -1, **{n: i for i, n in enumerate(NOMBRES)}, **{"bright" + n: i + 8 for i, n in enumerate(NOMBRES)}, "brightyellow": 11}
TECLAS = {"Enter": "\r", "BSpace": "\x7f", "Tab": "\t", "BTab": "\x1b[Z", "Escape": "\x1b", "Space": " ", "IC": "\x1b[2~", "DC": "\x1b[3~",
          "PPage": "\x1b[5~", "NPage": "\x1b[6~", "F1": "\x1bOP", "F2": "\x1bOQ", "F3": "\x1bOR", "F4": "\x1bOS",
          **{f"F{n}": f"\x1b[{c}~" for n, c in zip(range(5, 13), (15, 17, 18, 19, 20, 21, 23, 24))}}
FLECHAS = {"Up": "A", "Down": "B", "Right": "C", "Left": "D", "Home": "H", "End": "F"}


def tecla(t, app):
    mods, base = set(), t
    while len(base) > 2 and base[1] == "-":
        mods.add(base[0])
        base = base[2:]
    if base in FLECHAS:
        n = 1 + ("S" in mods) + 2 * ("M" in mods) + 4 * ("C" in mods)
        return f"\x1b[1;{n}{FLECHAS[base]}" if n > 1 else ("\x1bO" if app else "\x1b[") + FLECHAS[base]
    s = TECLAS.get(base, base if len(base) == 1 else "")
    if "C" in mods and len(base) == 1:
        s = chr(ord(base.upper()) & 31)
    elif "C" in mods and base == "Space":
        s = "\0"
    return ("\x1b" if "M" in mods else "") + s


class Pestana:
    N = 0

    def __init__(self, cols, filas):
        import pyte
        from winpty import PtyProcess
        Pestana.N += 1
        self.id, self.candado = f"@{Pestana.N}", threading.Lock()
        self.pantalla = pyte.HistoryScreen(cols, filas, history=5000, ratio=0.5)
        self.flujo = pyte.Stream(self.pantalla)
        self.titulo = ""
        shell = shutil.which("pwsh") or shutil.which("powershell") or "cmd.exe"
        self.p = PtyProcess.spawn([shell, *([] if shell.lower().endswith("cmd.exe") else ["-NoLogo"])], cwd=str(Path.home()), dimensions=(filas, cols))
        threading.Thread(target=self.lee, daemon=True).start()

    def lee(self):
        while True:
            try:
                t = self.p.read(65536)
            except (EOFError, OSError):
                break
            if t:
                with self.candado:
                    self.flujo.feed(t)
            else:
                time.sleep(0.01)

    def escribe(self, t):
        if self.p.isalive():
            self.p.write(t)

    def tam(self, c, f):
        with self.candado:
            self.pantalla.resize(f, c)
        self.p.setwinsize(f, c)

    def nombre(self):
        t = (self.pantalla.title or "").strip()
        return "PowerShell" if not t or re.search(r"powershell|pwsh", t, re.I) else Path(t).stem if re.match(r"^[A-Za-z]:\\", t) else t[:40]


def fila(linea, cols, cursor):
    r = []
    for x in range(cols):
        c = linea[x]
        if c.data == "":
            continue                                        # segunda mitad de un carácter ancho
        fg, bg = (COLOR.get(v, "#" + v if re.fullmatch("[0-9a-fA-F]{6}", v) else -1) for v in (c.fg, c.bg))
        e = [fg, bg, BOLD * c.bold | ITALIC * c.italics | UNDERLINE * c.underscore | INVERSE * c.reverse | (CURSOR if x == cursor else 0)]
        if r and r[-1][1:] == e:
            r[-1][0] += c.data
        else:
            r.append([c.data, *e])
    if r and r[-1][1:] == [-1, -1, 0]:
        r[-1][0] = r[-1][0].rstrip()
        if not r[-1][0]:
            r.pop()
    return r


class Servidor:
    def __init__(self):
        self.cols, self.filas, self.scroll, self.p, self.act = 60, 24, 0, [], None

    def asegura(self):
        vivas = [t for t in self.p if t.p.isalive()]
        if len(vivas) != len(self.p):
            self.p = vivas
        if not self.p:
            self.p = [Pestana(self.cols, self.filas)]
        if self.act not in self.p:
            self.act = self.p[-1]

    def orden(self, m):
        self.asegura()
        op, d = m.get("op"), str(m.get("data", ""))
        una = next((t for t in self.p if t.id == str(m.get("id"))), None)
        if op == "scroll":
            self.scroll = max(0, self.scroll + int(m.get("delta", 0)))
            return
        if op == "resize":
            self.cols, self.filas = max(20, min(300, int(m["cols"]))), max(5, min(100, int(m["rows"])))
            for t in self.p:
                t.tam(self.cols, self.filas)
            return
        self.scroll = 0
        if op == "text":
            self.act.escribe(d)
        elif op == "key":
            self.act.escribe(tecla(d, 1 << 5 in self.act.pantalla.mode))
        elif op == "paste" and d:
            d = d.replace("\r\n", "\r").replace("\n", "\r")
            self.act.escribe(f"\x1b[200~{d}\x1b[201~" if 2004 << 5 in self.act.pantalla.mode else d)
        elif op == "new":
            self.act = Pestana(self.cols, self.filas)
            self.p.append(self.act)
        elif op == "select" and una:
            self.act = una
        elif op in ("close", "clear"):
            t = una if op == "close" else self.act
            if t:
                i = self.p.index(t)
                t.p.terminate(force=True)
                self.p.pop(i)
                if op == "clear":
                    self.p.insert(i, Pestana(self.cols, self.filas))
                self.act = self.p[min(i, len(self.p) - 1)] if self.p else None

    def cuadro(self):
        self.asegura()
        t = self.act
        with t.candado:
            s = t.pantalla
            viejas = list(s.history.top)
            self.scroll = min(self.scroll, len(viejas))
            lineas = (viejas + [s.buffer[y] for y in range(self.filas)])[len(viejas) - self.scroll:][:self.filas]
            ve = not s.cursor.hidden and not self.scroll
            filas = [fila(x, self.cols, min(s.cursor.x, self.cols - 1) if ve and y == s.cursor.y else None) for y, x in enumerate(lineas)]
        return {"tabs": [{"id": x.id, "active": x is t, "title": x.nombre()} for x in self.p], "lines": filas, "scroll": self.scroll}

    def atiende(self, c):
        ult, espera = None, 0.03
        while True:
            if c.poll(espera):
                try:
                    self.orden(json.loads(c.recv()))
                except (ValueError, KeyError, TypeError) as e:
                    print("term:", e, file=sys.stderr)
                espera = 0.015
            q = self.cuadro()
            if q != ult:
                c.send(json.dumps(q))
                ult, espera = q, 0.03
            else:
                espera = min(0.25, espera * 1.4)


def servidor():
    import psutil
    s, oye = Servidor(), Listener(TUBO, "AF_PIPE")

    def vigila():
        while int(DUENO) and psutil.pid_exists(int(DUENO)):
            time.sleep(2)
        for t in s.p:
            t.p.terminate(force=True)
        os._exit(0)
    threading.Thread(target=vigila, daemon=True).start()
    while True:
        c = oye.accept()
        try:
            s.atiende(c)
        except (EOFError, OSError):
            c.close()


def main():
    for i in range(60):
        try:
            c = Client(TUBO, "AF_PIPE")
            break
        except OSError:
            if i == 0:
                subprocess.Popen([sys.executable, os.path.abspath(__file__), "--servidor"], creationflags=0x08000200, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(0.1)
    else:
        print(json.dumps({"error": "No se pudo abrir PowerShell"}), flush=True)
        return

    def entrada():
        for linea in sys.stdin:
            if linea.strip():
                c.send(linea)
        os._exit(0)
    threading.Thread(target=entrada, daemon=True).start()
    while True:
        print(c.recv(), flush=True)


if __name__ == "__main__":
    try:
        servidor() if "--servidor" in sys.argv else main()
    except (EOFError, OSError, KeyboardInterrupt):
        pass
