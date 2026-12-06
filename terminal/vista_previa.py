"""SIMULACIÓN en HTML de la barra lateral. El texto sale del motor real (term.py + tmux)."""
import colorsys, html, json, os, select, subprocess, sys, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "comun"))
import fondo

here = Path(__file__).parent
COLS, ROWS = 54, 27
PAL = {
 "atardecer": dict(bg="linear-gradient(180deg,#2b1d3a,#7a3b52 45%,#e08a55 68%,#2a1a1c 69%,#120c10)", back="#1a1113",
   layer="#1d1517", border="#4d3b3d", pri="#ffb59a", onpri="#55200d", sec="#3f2d29", onsec="#ffdbce", text="#f1dfda", line="#a08c86"),
 "lago": dict(bg="linear-gradient(180deg,#0b2230,#1d5560 48%,#6fb5a8 66%,#0f2f36 67%,#071419)", back="#0e1415",
   layer="#0f1a1c", border="#2f464a", pri="#82d3de", onpri="#00363c", sec="#1f3437", onsec="#cde7ec", text="#dee3e4", line="#899394"),
}

def session():
    home = tempfile.mkdtemp() + "/eduardoo"
    for d in ("Descargas", "Documentos", "Imágenes", "Música", "proyectos"):
        os.makedirs(f"{home}/{d}")
    Path(home, "notas.txt").write_text("1. terminar widgets\n2. juntar el instalador\n3. correr los sudo al final\n")
    Path(home, ".bash_profile").write_text("PS1='\\[\\e[36;1m\\]\\W\\[\\e[0m\\] \\[\\e[32m\\]❯\\[\\e[0m\\] '\n")
    env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home + "/.cfg", SHELL="/bin/bash",
               LANG="C.UTF-8", LC_ALL="C.UTF-8", LALO_TERM_SOCKET=f"vista-{os.getpid()}")
    p = subprocess.Popen([sys.executable, str(here / "term.py")], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    data = b""
    def send(op, wait=0.5, **kw):
        nonlocal data
        p.stdin.write((json.dumps(dict(op=op, **kw)) + "\n").encode()); p.stdin.flush()
        end = time.time() + wait
        while time.time() < end:
            if select.select([p.stdout], [], [], 0.05)[0]:
                data += os.read(p.stdout.fileno(), 200000)
    def run(c):
        send("text", 0.1, data=c); send("key", data="Enter")
    try:
        send("resize", 1, cols=COLS, rows=ROWS)
        send("new"); run("cd proyectos"); send("new"); run("sleep 99")
        tabs = json.loads(data.split(b"\n")[-2])["tabs"]
        send("select", id=tabs[0]["id"]); run("clear")
        run("ls --color=always -p"); run("cat notas.txt")
        run("printf '\\033[33m●\\033[0m batería  \\033[32m●\\033[0m red  \\033[31m●\\033[0m 2 avisos\\n'")
        run("echo $((1920*1080))")
        send("text", data="sudo pacman -Syu")
        return json.loads(data.split(b"\n")[-2])
    finally:
        p.kill()
        subprocess.run(["tmux", "-L", env["LALO_TERM_SOCKET"], "kill-server"], capture_output=True, env=env)

def colors(p):
    def tone(h, bright):
        base = colorsys.hls_to_rgb(h, 0.80 if bright else 0.70, 0.7)
        pri = [int(p["pri"][i:i+2], 16) / 255 for i in (1, 3, 5)]
        return "#" + "".join(f"{round((0.8*a + 0.2*b) * 255):02x}" for a, b in zip(base, pri))
    hues = (0.99, 0.33, 0.12, 0.60, 0.83, 0.50)
    return [p["border"], *[tone(h, False) for h in hues], p["text"], p["line"], *[tone(h, True) for h in hues], p["text"]]

def screen(frame, p):
    c = colors(p)
    pick = lambda v, d: d if v == -1 else c[v] if isinstance(v, int) else v
    out = []
    for line in frame["lines"]:
        row = ""
        for text, fg, bg, flags in line:
            color, fill = pick(fg, p["text"]), pick(bg, "")
            if flags & 4: color, fill = fill or p["back"], color
            if flags & 16: color, fill = p["back"], p["pri"]
            style = f"color:{color};" + (f"background:{fill};" if fill else "") + ("font-weight:700;" if flags & 1 else "")
            row += f'<span style="{style}">{html.escape(text)}</span>'
        out.append(row)
    return "\n".join(out)

ICON = {"add": "M11 5h2v6h6v2h-6v6h-2v-6H5v-2h6z", "close": "M6.4 5 12 10.6 17.6 5 19 6.4 13.4 12 19 17.6 17.6 19 12 13.4 6.4 19 5 17.6 10.6 12 5 6.4z",
        "clean": "M3 6h9v2H3zM3 11h7v2H3zM3 16h5v2H3zM14 9h7l-1 11h-5zM15 5h5v2h-5z",
        "desk": "M3 4h18v13H3zm2 2v9h14V6zM8 19h8v2H8z"}
svg = lambda n, s=17: f'<svg width="{s}" height="{s}" viewBox="0 0 24 24"><path d="{ICON[n]}"/></svg>'

def side(frame, p, name):
    titles = [t["title"] for t in frame["tabs"]]
    pills = "".join(f'<div class="b on"><span>{html.escape("~" if t["title"] == "eduardoo" else t["title"])}</span>{svg("close",14)}</div>'
                    if t["active"] else f'<div class="b">{i+1}</div>' for i, t in enumerate(frame["tabs"]))
    v = ";".join(f"--{k}:{x}" for k, x in p.items() if k != "bg")
    return f'''<div class="screen" style="{v}">{fondo.svg(name, 700, 600)}<div class="side">
    <div class="nav"><b>❯_ Terminal</b><i>Monitor</i><i>Traductor</i></div>
    <div class="box"><div class="head">{pills}<div class="b">{svg("add")}</div><div class="grow"></div><div class="b">{svg("clean")}</div><div class="b">{svg("desk")}</div></div>
    <div class="term"><pre>{screen(frame, p)}</pre></div></div></div><div class="tag">SIMULACIÓN · tema {name}</div></div>'''

CSS = '''body{margin:0;display:flex;flex-direction:column;gap:16px;padding:16px;background:#0a0a0a;font-family:"Google Sans Flex",Rubik,"DejaVu Sans",sans-serif;width:max-content}
.screen{position:relative;width:700px;height:600px;border-radius:14px;overflow:hidden}
.side{position:absolute;left:12px;top:12px;width:445px;height:544px;background:color-mix(in srgb,var(--back) 50%,transparent);backdrop-filter:blur(13px) saturate(1.25);border:1px solid var(--border);border-radius:18px;padding:10px;box-sizing:border-box;display:flex;flex-direction:column;gap:8px;color:var(--text);}
.box{flex:1;display:flex;flex-direction:column;gap:8px;padding:8px;min-height:0}
.nav{display:flex;justify-content:center;gap:6px;font-size:13px}.nav>*{padding:7px 14px;border-radius:20px;font-style:normal}.nav b{background:var(--sec);color:var(--onsec)}.nav i{opacity:.65}
.head{display:flex;gap:6px;align-items:center}.grow{flex:1}
.b{height:28px;min-width:28px;border-radius:14px;background:var(--sec);color:var(--onsec);display:flex;align-items:center;justify-content:center;font-size:12px}
.b svg{fill:currentColor}.b.on{width:112px;background:var(--pri);color:var(--onpri);justify-content:space-between;padding:0 7px 0 11px;box-sizing:border-box}
.term{flex:1;border:1px solid var(--pri);border-radius:14px;background:color-mix(in srgb,var(--back) 20%,transparent);padding:8px 10px;overflow:hidden}
pre{margin:0;font:12px/16px "JetBrains Mono","DejaVu Sans Mono",monospace}
.tag{position:absolute;right:10px;bottom:10px;font-size:11px;color:#fff;background:#0009;padding:3px 8px;border-radius:8px}'''

frame = session()
page_html = f"<meta charset=utf-8><style>{CSS}</style>" + "".join(side(frame, p, n) for n, p in PAL.items())
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = b.new_page(viewport={"width": 732, "height": 1248}, device_scale_factor=2)
    pg.set_content(page_html)
    pg.screenshot(path=sys.argv[1], full_page=True)
    b.close()
