"""Simulación del menú multimedia (letras de relleno, no reales)."""
import math, random
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "comun"))
import fondo
r = random.Random(3)
rays = "".join(f'<rect x="86.5" y="{22 - h}" width="3" height="{h}" rx="1.5" transform="rotate({i*7.2} 88 88)"/>'
               for i, h in enumerate(4 + r.random() * 18 for _ in range(50)))
wave = "M0 8 " + " ".join(f"L{x} {8 + 4*math.sin(x/7):.1f}" for x in range(1, 151))
bars = "".join(f'<i style="left:{x}px;height:{20 + r.random()*110:.0f}px"></i>' for x in list(range(0, 240, 9)) + list(range(660, 900, 9)))
key = lambda s, w=40, on=False: f'<b class="k{" on" if on else ""}" style="width:{w}px">{s}</b>'
W, H, X, TOP = 760, 264, 70, 40
path = (f"M{X-22} {TOP} Q{X} {TOP} {X} {TOP+22} L{X} {TOP+H-23} Q{X} {TOP+H} {X+23} {TOP+H} L{X+W-23} {TOP+H} "
        f"Q{X+W} {TOP+H} {X+W} {TOP+H-23} L{X+W} {TOP+22} Q{X+W} {TOP} {X+W+22} {TOP}")
html = f'''<meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}} b{{font-weight:500}}
body{{width:900px;height:460px;overflow:hidden;position:relative;font-family:Inter,sans-serif;color:#dee3e4;}}
.bars i{{position:absolute;bottom:0;width:6px;border-radius:3px;background:#f29ac0}}
.bar{{position:absolute;left:0;right:0;top:0;height:40px;background:#0f1a1c}}
.song{{position:absolute;left:350px;top:5px;width:200px;height:30px;border-radius:12px;background:#1f3437;font-size:12px;display:grid;place-items:center}}
#glass{{position:absolute;inset:0;clip-path:path('{path} Z');backdrop-filter:blur(13px) saturate(1.25);background:linear-gradient(#0f1a1c 40px,#0f1a1c80 130px)}}
.abs{{position:absolute}} small{{font-size:11px;color:#8a9fa3}}
.k{{height:40px;border-radius:20px;background:#1f3437;display:grid;place-items:center;font-size:13px}} .k.on{{background:#82d3de;color:#00363c}}
</style><div class="abs" style="left:0;top:0">{fondo.svg("lago", 900, 460)}</div><div class="bar"></div><div class="song">♪ Canción de ejemplo • Banda</div>
<div id="glass"></div><svg class="abs" width="900" height="460" fill="none"><path d="{path}" stroke="#dee3e424"/></svg>
<svg class="abs" style="left:88px;top:58px" width="176" height="176" fill="#82d3de">{rays}<circle cx="88" cy="88" r="62" fill="#1f3437"/>
<text x="88" y="106" text-anchor="middle" font-size="52" fill="#cde7ec">♪</text></svg>
<div class="abs" style="left:282px;top:58px;width:250px">
 <div style="font-size:22px;font-weight:600">Canción de ejemplo</div><div style="color:#82d3de;margin-top:4px">Banda de ejemplo</div>
 <small>Álbum de ejemplo</small>
 <svg width="250" height="30" style="display:block;margin-top:14px" fill="none" stroke-linecap="round">
  <path d="{wave}" transform="translate(0 7)" stroke="#82d3de" stroke-width="4"/><path d="M162 15H250" stroke="#1f3437" stroke-width="4"/><path d="M156 2v26" stroke="#82d3de" stroke-width="3"/></svg>
 <div style="display:flex;justify-content:space-between"><small>1:13</small><small>2:01</small></div>
 <div style="display:flex;gap:6px;justify-content:center;margin-top:10px">{key("⇄")}{key("⏮")}{key("❚❚",76,True)}{key("⏭")}{key("↻")}</div></div>
<div class="abs" style="left:550px;top:58px;width:262px;height:228px">
 <div style="display:flex;font-weight:600"><span style="flex:1;color:#82d3de">≡ <span style="color:#dee3e4">Letras</span></span><span style="letter-spacing:14px">−+</span></div>
 <div style="font-size:13px;line-height:2.5;margin-top:10px;color:#8a9fa399">Aquí va la línea anterior<br>y aquí otra de relleno<br>
 <span style="font-size:16px;font-weight:600;color:#82d3de">Esta es la línea que suena</span><br>después viene la siguiente<br>y una más al final</div>
 <div class="k" style="position:absolute;bottom:0;width:262px;height:30px;font-size:12px">YouTube&nbsp; ⇄</div></div>
<div class="abs" style="right:10px;bottom:8px;font-size:11px;background:#000a;padding:5px 9px;border-radius:8px;color:#fff">SIMULACIÓN</div>'''
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = br.new_page(viewport={"width": 900, "height": 460}, device_scale_factor=2)
    pg.set_content(html)
    pg.screenshot(path="/mnt/user-data/outputs/menu multimedia 2.png")
    br.close()
