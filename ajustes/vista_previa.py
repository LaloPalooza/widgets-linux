"""SIMULACIÓN del panel de ajustes y las zonas que controla."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "comun"))
import fondo

T = {"Barra de tareas": 35, "Widgets": 50, "Barra izquierda": 65, "Barra derecha": 50}   # valores de ejemplo
bar, wid, izq, der = (1 - v / 100 for v in T.values())
bg = lambda a, base="#1a1113": f"{base}{round(a * 255):02x}"

def slider(label, value):
    x = value / 90 * 100
    return (f'<div class="z"><div class="l"><span>{label}</span><small>{value}%</small></div>'
            f'<div class="s"><i style="width:calc({x}% - 6px)"></i><u style="left:{x}%"></u><b style="left:calc({x}% + 6px)"></b></div></div>')

todo = round(sum(T.values()) / 4)
sliders = slider("Todo", todo) + "<hr>" + "".join(slider(k, v) for k, v in T.items())
tune = '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M3 17v2h6v-2zM3 5v2h10V5zm10 16v-2h8v-2h-8v-2h-2v6zM7 9v2H3v2h4v2h2V9zm14 4v-2H11v2zm-6-4h2V7h4V5h-4V3h-2z"/></svg>'
page = f'''<meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0;font-style:normal}}
body{{width:1280px;height:720px;overflow:hidden;position:relative;font-family:Inter,sans-serif;color:#f1dfda;font-size:13px}}
body>*{{position:absolute}}
.glass{{backdrop-filter:blur(13px) saturate(1.25);border:1px solid #f1dfda24;border-radius:22px}}
.bar{{left:0;right:0;top:0;height:40px;background:{bg(bar, "#1d1517")};backdrop-filter:blur(13px) saturate(1.25)}}
.pill{{top:4px;height:32px;border-radius:12px;background:#3f2d29{round((1 - T["Barra de tareas"]/100*.6)*255):02x};display:flex;align-items:center;justify-content:center;gap:10px;position:absolute}}
.ico{{position:absolute;left:766px;top:6px;width:28px;height:28px;border-radius:14px;background:#ffb59a;color:#55200d;display:grid;place-items:center}}
.pop{{left:600px;top:40px;width:360px;padding:16px;background:{bg(wid)}}}
.h{{display:flex;justify-content:space-between;font-size:17px;align-items:center}} small{{color:#b0968f}}
.z{{margin-top:10px}} .l{{display:flex;justify-content:space-between;margin-bottom:6px}}
.s{{position:relative;height:30px}} .s i,.s b{{position:absolute;top:6px;height:18px;border-radius:6px}}
.s i{{left:0;background:#ffb59a}} .s b{{right:0;background:#3f2d29}} .s u{{position:absolute;top:0;width:3px;height:30px;margin-left:-1px;background:#ffb59a;border-radius:2px}}
hr{{border:0;height:1px;background:#4d3b3d;margin-top:10px}}
.side{{top:48px;height:660px;width:300px;padding:10px;display:flex;flex-direction:column;gap:10px}}
.tabs{{display:flex;gap:6px;justify-content:center}} .tabs span{{padding:6px 12px;border-radius:16px}} .on{{background:#3f2d29}}
.box{{border-radius:16px;padding:12px}} .term{{flex:1;background:{bg(0.4 * izq)};border:1px solid #ffb59a;font:12px/18px "DejaVu Sans Mono",monospace;white-space:pre}}
.r{{background:#271d1f{round((1 - T["Barra derecha"]/100*.6)*255):02x}}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}} .grid i{{height:44px;border-radius:14px;background:#3f2d29}} .grid i.p{{background:#ffb59a}}
.note{{background:#3f2d29aa;border-radius:12px;padding:10px;margin-top:8px}}
.tag{{left:50%;transform:translateX(-50%);bottom:14px;padding:6px 12px;border-radius:10px;background:#000b;color:#fff;font-weight:600}}
</style>
<div style="left:0;top:0">{fondo.svg("atardecer", 1280, 720)}</div>
<div class="bar">
 <div class="pill" style="left:330px;width:130px">CPU 18%</div>
 <div class="pill" style="left:470px;width:180px">● ● ● ● ●</div>
 <div class="pill" style="left:660px;width:90px">12:27</div>
 <div class="ico">{tune}</div>
 <div class="pill" style="left:810px;width:130px">Wi‑Fi&nbsp; BT</div>
</div>
<div class="glass side" style="left:10px;background:{bg(izq)}">
 <div class="tabs"><span class="on">❯_ Terminal</span><span>Monitor</span><span>Traductor</span></div>
 <div class="box term">~ ❯ cat notas.txt
1. terminar widgets
2. juntar el instalador
~ ❯ ▍</div></div>
<div class="glass side" style="left:970px;background:{bg(der, "#1d1517")}">
 <div class="box r grid"><i class="p"></i><i class="p"></i><i></i><i></i><i></i><i></i><i class="p"></i><i></i></div>
 <div class="box r" style="flex:1">Notificaciones<div class="note">Descarga completa</div><div class="note">Batería cargada</div></div>
 <div class="box r" style="height:200px">Calendario<br><br><small>lu&nbsp; ma&nbsp; mi&nbsp; ju&nbsp; vi&nbsp; sá&nbsp; do<br><br>30&nbsp; &nbsp;1&nbsp; &nbsp;2&nbsp; &nbsp;3&nbsp; &nbsp;4&nbsp; &nbsp;<b style="color:#ffb59a">5</b>&nbsp; &nbsp;6</small></div></div>
<div class="glass pop" data-liquid="{bg(bar, "#1d1517")}|{bg(wid)}"><div class="h"><span>Ajustes</span><span class="on" style="width:28px;height:28px;border-radius:14px;display:grid;place-items:center;font-size:12px">▭</span></div>
 <small style="display:block;margin-top:8px">Transparencia</small>{sliders}</div>
<div class="tag">SIMULACIÓN · valores de ejemplo</div>''' + fondo.LIQUIDO

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
    pg.set_content(page)
    pg.screenshot(path=sys.argv[1])
    b.close()
