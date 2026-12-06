from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "comun"))
import fondo

PAL = {
 "atardecer": dict(bg="linear-gradient(180deg,#2b1d3a 0%,#7a3b52 45%,#e08a55 68%,#2a1a1c 69%,#120c10 100%)",
   layer="#1d1517", border="#4d3b3d", pri="#ffb59a", onpri="#55200d", sec="#3f2d29", onsec="#ffdbce", text="#f1dfda", sub="#b0968f"),
 "lago": dict(bg="linear-gradient(180deg,#0b2230 0%,#1d5560 48%,#6fb5a8 66%,#0f2f36 67%,#071419 100%)",
   layer="#0f1a1c", border="#2f464a", pri="#82d3de", onpri="#00363c", sec="#1f3437", onsec="#cde7ec", text="#dee3e4", sub="#8a9fa3"),
}
ICON = {
 "prev":'<svg viewBox="0 0 24 24"><path d="M6 6h2v12H6zM9.5 12 18 6v12z"/></svg>',
 "next":'<svg viewBox="0 0 24 24"><path d="M16 6h2v12h-2zM6 6l8.5 6L6 18z"/></svg>',
 "pause":'<svg viewBox="0 0 24 24"><path d="M6 5h4v14H6zM14 5h4v14h-4z"/></svg>',
 "eq":'<svg viewBox="0 0 24 24"><path d="M10 20h4V4h-4zM4 20h4v-8H4zM16 9v11h4V9z"/></svg>',
 "note":'<svg viewBox="0 0 24 24"><path d="M12 3v10.55A4 4 0 1 0 14 17V7h4V3z"/></svg>',
}
FREQ=["31","63","125","250","500","1k","2k","4k","8k","16k"]
PRE={"Vocal":[-4,-3,-1,1,3,4,3,2,0,-1],"Bass":[6,5,4,2,0,0,0,0,0,0]}

def panel(x,y,preset,gota=''):
    slot=368/10; H=130
    pts=[(i*slot+slot/2, 7+(12-g)/24*(H-14)) for i,g in enumerate(PRE[preset])]
    path=f"M{pts[0][0]},{pts[0][1]}"
    for (ax,ay),(bx,by) in zip(pts,pts[1:]):
        m=(ax+bx)/2; path+=f" C{m},{ay} {m},{by} {bx},{by}"
    bands="".join(f'''<div class="band" style="left:{i*slot}px;width:{slot}px">
      <i class="tr"></i><i class="fill" style="top:{p[1]}px;height:{H-p[1]}px"></i><i class="knob" style="top:{p[1]-7}px"></i>
      <span>{FREQ[i]}</span></div>''' for i,p in enumerate(pts))
    chips="".join(f'<b class="{"sel" if n==preset else ""}">{n}</b>' for n in ["Flat","Bass","Treble","Vocal","Pop","Rock","Jazz","Classic"])
    return f'''<div class="panel" {gota} style="left:{x}px;top:{y}px">
    <div class="app">{ICON["note"]}<span>Spotify</span></div>
    <div class="row"><div class="disc"><em></em></div>
      <div class="meta"><strong>Camino a Bernal</strong><small>Canción de ejemplo</small></div>
      <div class="btn">{ICON["prev"]}</div><div class="btn main">{ICON["pause"]}</div><div class="btn">{ICON["next"]}</div></div>
    <div class="prog"><small>0:51</small><div class="line"><i></i><u></u></div><small>2:15</small></div>
    <hr><div class="head"><strong>Ecualizador</strong><small>{preset}</small><div class="sw"><i></i></div></div>
    <div class="bands">{bands}<svg width="368" height="{H}"><path d="{path}"/></svg></div>
    <div class="chips">{chips}</div></div>'''

def scene(p):
    return f'<div style="position:absolute;inset:0">{fondo.svg(p, 1280, 720)}</div>'

def page(p):
    c=PAL[p]
    v="".join(f"--{k}:{c[k]};" for k in c if k!="bg")
    return f'''<meta charset="utf-8"><style>
:root{{{v}}} *{{box-sizing:border-box;margin:0;padding:0;font-style:normal}}
body{{width:1280px;height:720px;overflow:hidden;font-family:Inter,sans-serif;color:var(--text);position:relative}}
.panel svg,.eqb svg{{fill:currentColor}}
.bar{{position:absolute;inset:0 0 auto 0;height:40px;background:var(--layer)}}
.g{{position:absolute;top:4px;height:32px;border-radius:12px;background:var(--sec);display:flex;align-items:center;justify-content:center;font-size:13px;gap:10px}}
.ws i{{width:8px;height:8px;border-radius:4px;background:var(--sub)}} .ws i.on{{width:24px;background:var(--pri)}}
.eqb{{position:absolute;left:1040px;top:6px;width:28px;height:28px;border-radius:14px;background:var(--sec);color:var(--onsec);padding:5px}}
.eqb svg,.app svg{{width:18px;height:18px}}
.cur{{position:absolute;left:1056px;top:24px;z-index:9}}
.panel{{position:absolute;width:400px;padding:16px;border-radius:23px;background:color-mix(in srgb,var(--layer) 50%,transparent);backdrop-filter:blur(13px) saturate(1.25);border:1px solid color-mix(in srgb,var(--text) 14%,transparent)}}
.panel>*+*{{margin-top:12px}}
.app,.row,.prog,.head{{display:flex;align-items:center;gap:8px}}
.app{{color:var(--pri);gap:6px}} .app span,small{{color:var(--sub);font-size:12px}}
.disc{{width:64px;height:64px;border-radius:32px;background:conic-gradient(var(--pri),var(--sec),var(--pri),var(--sec),var(--pri));display:grid;place-items:center;flex:none;margin-right:4px}}
.disc em{{width:18px;height:18px;border-radius:9px;background:var(--layer)}}
.meta{{flex:1;display:flex;flex-direction:column}} .meta strong{{font-size:15px}}
.btn{{width:34px;height:34px;display:grid;place-items:center}} .btn svg{{width:22px;height:22px}}
.btn.main{{width:46px;height:46px;border-radius:23px;background:var(--pri);color:var(--onpri)}}
.prog small{{font-size:10px}} .line{{flex:1;height:4px;border-radius:2px;background:var(--sec);position:relative}}
.line i{{position:absolute;left:0;top:0;height:4px;width:38%;background:var(--pri)}} .line u{{position:absolute;left:calc(38% - 5px);top:-3px;width:10px;height:10px;border-radius:5px;background:var(--pri)}}
hr{{border:0;height:1px;background:var(--border)}}
.head strong{{flex:1;font-size:15px}} .sw{{width:39px;height:24px;border-radius:12px;background:var(--pri);position:relative}}
.sw i{{position:absolute;right:3px;top:3px;width:18px;height:18px;border-radius:9px;background:var(--onpri)}}
.bands{{position:relative;height:150px}} .bands>svg{{position:absolute;left:0;top:0;fill:none;stroke:var(--pri);stroke-width:2}}
.band{{position:absolute;top:0;height:150px}} .band i{{position:absolute;left:50%;transform:translateX(-50%);width:8px;border-radius:4px}}
.band .tr{{top:0;height:130px;background:var(--sec)}} .band .fill{{background:var(--pri);opacity:.55}}
.band .knob{{width:14px;height:14px;border-radius:7px;background:var(--pri);z-index:2}}
.band span{{position:absolute;bottom:0;width:100%;text-align:center;font-size:10px;color:var(--sub)}}
.chips{{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}}
.chips b{{height:30px;border-radius:12px;background:var(--sec);color:var(--onsec);font-weight:500;font-size:12px;display:grid;place-items:center}}
.chips b.sel{{background:var(--pri);color:var(--onpri)}}
.tag{{position:absolute;font-size:14px;font-weight:600;padding:6px 12px;border-radius:10px;background:#000a;color:#fff}}
</style>
{scene(p)}
<div class="bar">
 <div class="g" style="left:300px;width:220px">CPU 18%&nbsp;&nbsp;RAM 24%</div>
 <div class="g ws" style="left:524px;width:232px"><i class="on"></i><i></i><i></i><i></i><i></i><i></i></div>
 <div class="g" style="left:760px;width:220px">11:28 · sáb, 05/12</div>
 <div class="eqb">{ICON["eq"]}</div>
 <div class="g" style="left:1150px;width:116px">Wi‑Fi&nbsp;&nbsp;BT</div>
</div>
{panel(50,150,"Vocal")}
{panel(854,40,"Vocal",'data-liquid="' + c["layer"] + '|' + c["layer"] + '80"')}
<svg class="cur" width="20" height="24" viewBox="0 0 20 24"><path d="M2 2l14 11H9l-4 7z" fill="#fff" stroke="#000"/></svg>
<div class="tag" style="left:50px;top:108px">Widget fijo en el escritorio</div>
<div class="tag" style="left:560px;top:58px">Ventana al pasar el mouse →</div>
<div class="tag" style="right:16px;bottom:14px">SIMULACIÓN · fondo {p}</div>''' + fondo.LIQUIDO

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    pg=b.new_page(viewport={"width":1280,"height":720},device_scale_factor=2)
    for p in PAL:
        pg.set_content(page(p)); pg.screenshot(path=f"/mnt/user-data/outputs/vista ecualizador 3 {p}.png")
    b.close()
