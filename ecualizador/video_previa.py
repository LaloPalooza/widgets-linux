"""Simulación en video de la apertura líquida (mismas curvas y trazo que BarEq.qml)."""
import math, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
src = (Path(__file__).parent / "vista_previa.py").read_text().split("with sync_playwright()")[0]
exec(src)

def bez(x1, y1, x2, y2):
    def f(x):
        lo, hi = 0.0, 1.0
        for _ in range(30):
            s = (lo + hi) / 2
            if 3*(1-s)**2*s*x1 + 3*(1-s)*s*s*x2 + s**3 < x: lo = s
            else: hi = s
        return 3*(1-s)**2*s*y1 + 3*(1-s)*s*s*y2 + s**3
    return f
clamp = lambda v: max(0.0, min(1.0, v))
sine_out = lambda x: math.sin(x*math.pi/2)
sine = lambda x: (1-math.cos(math.pi*x))/2
cubic_out = lambda x: 1-(1-x)**3
cubic_io = lambda x: 4*x**3 if x < .5 else 1-(-2*x+2)**3/2

def opening(ms):
    g = bez(.3,1.12,.35,1)(clamp(ms/520)); s = bez(.3,1.08,.35,1)(clamp((ms-40)/520))
    if ms < 190: sag = 14*sine_out(ms/190)
    elif ms < 450: sag = 14-18*sine((ms-190)/260)
    else: sag = -4+4*sine(clamp((ms-450)/220))
    return g, s, sag, cubic_out(clamp((ms-210)/300))

def closing(ms):
    k = clamp((ms-70)/300)
    sag = -7*clamp(ms/170) if ms < 170 else -7+7*clamp((ms-170)/200)
    return 1-cubic_io(k), 1-k**3, sag, 1-clamp(ms/130)

W, H, ICON_X, CENTER, TOP = 400, 0, 1054, 1054, 40

def shape(g, s, sag, H):
    w = 28+(W-28)*s; h = max(0, H*g); cx = ICON_X+(CENTER-ICON_X)*s
    a, b = cx-w/2, cx+w/2
    n = max(0, min(22, h/2)); r = max(0, min(23, h-n, w/2)); sg = sag*min(1, h/40)
    return (f"M{a-n} {TOP} Q{a} {TOP} {a} {TOP+n} L{a} {TOP+h-r} Q{a} {TOP+h} {a+r} {TOP+h} "
            f"Q{cx} {TOP+h+2*sg} {b-r} {TOP+h} Q{b} {TOP+h} {b} {TOP+h-r} L{b} {TOP+n} Q{b} {TOP} {b+n} {TOP}")

frames = [(0,0,0,0)]*10 + [opening(i*1000/30) for i in range(24)] + [(1,1,0,1)]*36 \
       + [closing(i*1000/30) for i in range(13)] + [(0,0,0,0)]*10
out = Path(tempfile.mkdtemp())
html = page("atardecer")
head = html.split('<div class="panel"')[0]
inner = '<div class="panel"' + html.split('<div class="panel"')[2].split('<svg class="cur"')[0]
cursor = '<svg class="cur"' + html.split('<svg class="cur"')[1].split('<div class="tag"')[0]
extra = '''<style>#g{position:absolute;inset:0;backdrop-filter:blur(26px) saturate(1.5);
 background:linear-gradient(180deg,var(--layer) 40px,color-mix(in srgb,var(--layer) 55%,transparent) 130px)}
 #c .panel{background:none!important;border:0!important;backdrop-filter:none!important;left:854px!important;top:40px!important}
 #c{position:absolute;inset:0}</style>'''
body = (head + extra + '<div id="g"></div><svg style="position:absolute;inset:0;fill:none" width="1280" height="720">'
        '<path id="e" style="stroke:var(--text);stroke-opacity:.14"/></svg><div id="c">' + inner + '</div>' + cursor
        + '<div class="tag" style="left:664px;top:690px;font-size:11px">SIMULACIÓN</div>')
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = br.new_page(viewport={"width":1280,"height":720}, device_scale_factor=1.5)
    pg.set_content(body)
    H = pg.evaluate("document.querySelector('#c .panel').offsetHeight")
    for i, (g, s, sag, rev) in enumerate(frames):
        d = shape(g, s, sag, H)
        pg.evaluate("""([d,o,show])=>{const q=document.querySelector('#g');q.style.clipPath=`path('${d} Z')`;
          q.style.display=document.querySelector('#e').style.display=show?'':'none';
          document.querySelector('#e').setAttribute('d',d);
          const c=document.querySelector('#c');c.style.opacity=o;c.style.filter=o<1?`blur(${(1-o)*12}px)`:'none'}""",
          [d, rev, g > .001])
        pg.screenshot(path=str(out/f"{i:03d}.png"), clip={"x":640,"y":0,"width":640,"height":720})
    br.close()
subprocess.run(["ffmpeg","-y","-loglevel","error","-framerate","30","-i",str(out/"%03d.png"),
    "-c:v","libx264","-pix_fmt","yuv420p","-crf","19","-movflags","+faststart",
    "/mnt/user-data/outputs/apertura liquida.mp4"], check=True)
subprocess.run(["ffmpeg","-y","-loglevel","error","-i","/mnt/user-data/outputs/apertura liquida.mp4","-vf",
    "select='eq(n,12)+eq(n,15)+eq(n,19)+eq(n,50)',scale=480:-1,tile=4x1","-frames:v","1",str(Path("/tmp/tira.png"))], check=True)
