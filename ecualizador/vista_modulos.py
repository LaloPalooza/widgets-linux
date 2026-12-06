"""Simulación de los dos módulos (Ecualizador / Compresor)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
exec((Path(__file__).parent / "vista_previa.py").read_text().split("with sync_playwright()")[0])

def top(tab, name):
    base = panel(0, 0, "Vocal")
    a = base.split('<hr>')[0]
    a = a.replace('<span>Spotify</span>', '<span style="flex:1">Spotify</span><b class="hb">▭</b><b class="hb">⏻</b>')
    return a + f'''<hr><div class="mrow"><div class="tabs"><u style="left:{3 + tab * 103}px"></u>
      <b class="{'a' if tab == 0 else ''}">Ecualizador</b><b class="{'a' if tab == 1 else ''}">Compresor</b></div>
      <small>{name}</small><div class="sw"><i></i></div></div>'''

def eq_card():
    rest = panel(0, 0, "Vocal").split('<div class="bands">')[1]
    return top(0, "Vocal") + '<div class="area"><div class="bands">' + rest.rsplit('</div>', 1)[0] + '</div></div>'

def comp_card():
    t, ratio, knee, mk = -20, 3, 4, 4
    def out(x):
        over = x - t; s = 1 / ratio - 1
        y = x + s * over if over >= knee else (x + s * (over + knee) ** 2 / (4 * knee) if over > -knee else x)
        return y + mk
    pts = " ".join(f"{(x+48)/48*368:.1f},{56-(out(x)+48)/48*56:.1f}" for x in [-48 + i / 2 for i in range(97)])
    rows = "".join(f'<div class="ps"><span>{n}</span><div><i style="width:{p}%"></i><u style="left:{p}%"></u></div><em>{v}</em></div>'
        for n, p, v in [("Umbral", 33, "-20 dB"), ("Ratio", 32, "3:1"), ("Ataque", 25, "8 ms"),
                        ("Relajación", 43, "150 ms"), ("Rodilla", 33, "4 dB"), ("Ganancia", 30, "4 dB")])
    chips = "".join(f'<b class="{"sel" if n == "Voz" else ""}">{n}</b>' for n in ["Suave", "Voz", "Noche", "Punch"])
    x = (t + 48) / 48 * 368
    return top(1, "Voz") + f'''<div class="area"><svg width="368" height="56" style="fill:none;overflow:hidden;display:block">
      <path d="M0 56L368 0M{x} 0V56" stroke="var(--border)"/><polyline points="{pts}" stroke="var(--pri)" stroke-width="2"/></svg>
      {rows}<div class="chips">{chips}</div></div></div>'''

css = '''<style>.panel{left:var(--x)!important;top:20px!important}
.hb{width:28px;height:28px;border-radius:14px;background:var(--pri);color:var(--onpri);display:grid;place-items:center;font-size:14px}
.mrow{display:flex;align-items:center;gap:8px}.mrow small{flex:1;text-align:right}
.tabs{position:relative;width:212px;height:30px;border-radius:15px;background:var(--sec);display:flex;padding:0 3px}
.tabs u{position:absolute;top:3px;width:103px;height:24px;border-radius:12px;background:var(--pri)}
.tabs b{position:relative;width:103px;font-size:12px;font-weight:500;display:grid;place-items:center;color:var(--onsec)}
.tabs b.a{color:var(--onpri)}
.area{height:262px;display:flex;flex-direction:column;gap:6px}
.area .bands{height:150px;margin-top:17px;margin-bottom:17px}.area .chips{margin-top:auto}
.ps{display:flex;align-items:center;gap:8px;height:22px;font-size:10px}.ps span{width:62px;color:var(--sub)}
.ps div{flex:1;height:6px;border-radius:3px;background:var(--sec);position:relative}
.ps i{position:absolute;height:6px;border-radius:3px;background:var(--pri);opacity:.6}
.ps u{position:absolute;top:-3px;margin-left:-6px;width:12px;height:12px;border-radius:6px;background:var(--pri)}
.ps em{width:48px;text-align:right}</style>'''
head = page("atardecer").split('<div class="bar">')[0]
body = head + css + '<div style="--x:20px">' + eq_card() + '</div><div style="--x:440px">' + comp_card() + \
    '</div><div class="tag" style="left:20px;top:575px;font-size:11px">SIMULACIÓN</div>'
with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = br.new_page(viewport={"width": 860, "height": 610}, device_scale_factor=2)
    pg.set_content(body)
    pg.screenshot(path="/mnt/user-data/outputs/modulos.png")
    br.close()
