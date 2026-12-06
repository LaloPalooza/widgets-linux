#!/usr/bin/env python3
"""Puente entre la mini terminal (QML) y un servidor tmux propio.

Entrada (stdin) y salida (stdout): un objeto JSON por línea.
Las pestañas son ventanas de tmux, así que siguen vivas aunque se cierre la interfaz.
"""
import json
import os
import re
import select
import subprocess
import sys
import unicodedata
from pathlib import Path

SOCKET = os.environ.get("LALO_TERM_SOCKET", "lalo-term")   # no toca tu tmux normal
SESSION = "lalo"
HOME = str(Path.home())
CONF = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lalo-widgets" / "tmux.conf"
SHELL = os.environ.get("SHELL") or "/bin/sh"
BOLD, UNDERLINE, INVERSE, DIM, CURSOR, ITALIC = 1, 2, 4, 8, 16, 32
KEY = re.compile(r"^(?:[CMS]-)*(?:Enter|BSpace|Tab|BTab|Escape|Up|Down|Left|Right|Home|End|PPage|NPage|IC|DC|Space|F\d{1,2}|[a-z0-9])$")


def tmux(*args, check=False):
    done = subprocess.run(["tmux", "-u", "-L", SOCKET, "-f", str(CONF), *args],
                          capture_output=True, text=True, errors="replace", timeout=5)
    if check and done.returncode:
        raise RuntimeError(done.stderr.strip())
    return done.stdout if done.returncode == 0 else None


class Terminal:
    def __init__(self):
        self.cols, self.rows, self.scroll = 60, 24, 0
        CONF.parent.mkdir(parents=True, exist_ok=True)
        CONF.write_text('set -g status off\nset -g history-limit 5000\nset -sg escape-time 10\n'
                        'set -g default-terminal "tmux-256color"\n'
                        f'set -g default-shell "{SHELL}"\n')

    def ensure(self):
        if tmux("has-session", "-t", SESSION) is None:
            tmux("new-session", "-d", "-s", SESSION, "-x", str(self.cols), "-y", str(self.rows), "-c", HOME, check=True)

    def resize(self):
        for window in (tmux("list-windows", "-t", SESSION, "-F", "#{window_id}") or "").split():
            tmux("resize-window", "-t", window, "-x", str(self.cols), "-y", str(self.rows))

    def command(self, msg):
        self.ensure()
        op, target = msg.get("op"), f"{SESSION}:"
        window = str(msg.get("id", ""))
        if not re.fullmatch(r"@\d+", window):
            window = None
        if op == "scroll":
            self.scroll = max(0, self.scroll + int(msg.get("delta", 0)))
            return
        if op == "resize":
            self.cols = max(20, min(300, int(msg["cols"])))
            self.rows = max(5, min(100, int(msg["rows"])))
            self.resize()
            return
        self.scroll = 0
        if op == "text":
            data = str(msg.get("data", "")).encode()
            for i in range(0, len(data), 256):
                tmux("send-keys", "-t", target, "-H", *[f"{b:02x}" for b in data[i:i + 256]])
        elif op == "key" and KEY.match(str(msg.get("data", ""))):
            tmux("send-keys", "-t", target, msg["data"])
        elif op == "paste" and msg.get("data"):
            tmux("set-buffer", "-b", "lalo", "--", str(msg["data"]))
            tmux("paste-buffer", "-p", "-d", "-b", "lalo", "-t", target)
        elif op == "new":
            tmux("new-window", "-t", target, "-c", HOME)
            self.resize()
        elif op == "select" and window:
            tmux("select-window", "-t", window)
        elif op == "close" and window:
            tmux("kill-window", "-t", window)
            self.ensure()
        elif op == "clear":   # shell nueva y sin historial
            tmux("respawn-pane", "-k", "-t", target, "-c", HOME)
            tmux("clear-history", "-t", target)

    def frame(self):
        self.ensure()
        # Una sola llamada a tmux por cuadro
        info = tmux("display-message", "-p", "-t", f"{SESSION}:",
                    "#{cursor_x} #{cursor_y} #{cursor_flag} #{history_size}")
        if info is None:
            return None
        cx, cy, visible, history = (int(v or 0) for v in info.split())
        self.scroll = min(self.scroll, history)
        out = tmux("list-windows", "-t", SESSION, "-F",
                   "#{window_id}\t#{window_active}\t#{pane_current_command}\t#{b:pane_current_path}",
                   ";", "capture-pane", "-p", "-e", "-t", f"{SESSION}:",
                   "-S", str(-self.scroll), "-E", str(self.rows - 1 - self.scroll))
        if out is None:
            return None
        rows = out.split("\n")
        tabs = []
        while rows and re.match(r"^@\d+\t", rows[0]):
            wid, active, command, folder = (rows.pop(0).split("\t") + [""] * 3)[:4]
            shell = command == Path(SHELL).name
            tabs.append({"id": wid, "active": active == "1", "title": folder if shell else command})
        if rows and rows[-1] == "":
            rows.pop()
        rows += [""] * (self.rows - len(rows))
        cursor = (cx, cy) if visible and not self.scroll else None
        state = [-1, -1, 0]
        lines = [parse(row, state, cursor[0] if cursor and cursor[1] == y else None)
                 for y, row in enumerate(rows[:self.rows])]
        return {"tabs": tabs, "lines": lines, "scroll": self.scroll}


def cube(n):
    """Color 0-255: los 16 primeros usan el tema; el resto se convierte a #rrggbb."""
    if n < 16:
        return n
    if n >= 232:
        v = 8 + (n - 232) * 10
        return f"#{v:02x}{v:02x}{v:02x}"
    n -= 16
    steps = [0, 95, 135, 175, 215, 255]
    return "#%02x%02x%02x" % (steps[n // 36], steps[n // 6 % 6], steps[n % 6])


def sgr(params, state):
    codes = [int(p) if p.isdigit() else 0 for p in re.split("[;:]", params)] if params else [0]
    i = 0
    on = {1: BOLD, 2: DIM, 3: ITALIC, 4: UNDERLINE, 7: INVERSE}
    off = {22: BOLD | DIM, 23: ITALIC, 24: UNDERLINE, 27: INVERSE}
    while i < len(codes):
        c = codes[i]
        if c == 0:
            state[:] = [-1, -1, 0]
        elif c in on:
            state[2] |= on[c]
        elif c in off:
            state[2] &= ~off[c]
        elif 30 <= c <= 37 or 90 <= c <= 97:
            state[0] = c - 30 if c < 40 else c - 82
        elif 40 <= c <= 47 or 100 <= c <= 107:
            state[1] = c - 40 if c < 50 else c - 92
        elif c in (39, 49):
            state[c == 49] = -1
        elif c in (38, 48) and i + 1 < len(codes):
            slot = c == 48
            if codes[i + 1] == 5 and i + 2 < len(codes):
                state[slot] = cube(codes[i + 2] & 255)
                i += 2
            elif codes[i + 1] == 2 and i + 4 < len(codes):
                state[slot] = "#%02x%02x%02x" % tuple(v & 255 for v in codes[i + 2:i + 5])
                i += 4
        i += 1


TOKEN = re.compile(r"\x1b\[([0-9;:]*)m|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]|\x1b.|(.)", re.S)


def parse(row, state, cursor):
    """Convierte una línea con códigos ANSI en tramos [texto, color, fondo, estilo]."""
    runs, column = [], 0

    def add(char, extra=0):
        style = [state[0], state[1], state[2] | extra]
        if runs and runs[-1][1:] == style:
            runs[-1][0] += char
        else:
            runs.append([char, *style])

    for match in TOKEN.finditer(row):
        if match.group(1) is not None:
            sgr(match.group(1), state)
        elif match.group(2) is not None and match.group(2) >= " ":
            char = match.group(2)
            width = 0 if unicodedata.combining(char) else 2 if unicodedata.east_asian_width(char) in "WF" else 1
            add(char, CURSOR if cursor is not None and column == cursor and width else 0)
            column += width
    if cursor is not None and cursor >= column:
        saved = list(state)
        state[:] = [-1, -1, 0]
        if cursor > column:
            add(" " * (cursor - column))
        add(" ", CURSOR)
        state[:] = saved
    return runs


def main():
    term, last, wait, pending = Terminal(), None, 0.03, b""
    fd = sys.stdin.fileno()
    while True:
        if select.select([fd], [], [], wait)[0]:
            chunk = os.read(fd, 65536)
            if not chunk:
                return          # la interfaz se cerró; tmux sigue vivo
            *messages, pending = (pending + chunk).split(b"\n")
            for raw in messages:
                try:
                    term.command(json.loads(raw))
                except (ValueError, KeyError, TypeError, AttributeError, RuntimeError, subprocess.SubprocessError) as error:
                    print(f"term: {error}", file=sys.stderr)
            wait = 0.015
        frame = term.frame()
        if frame and frame != last:
            print(json.dumps(frame), flush=True)
            last, wait = frame, 0.03
        else:
            wait = min(0.25, wait * 1.4)


if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError:
        print(json.dumps({"error": "Falta tmux: sudo pacman -S tmux"}), flush=True)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
