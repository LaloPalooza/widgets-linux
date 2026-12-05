"""SIMULACIÓN: ajustes con el selector de ventanas y la ayuda abierta (HTML, no es Quickshell)."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "comun"))
import fondo

SHORTCUTS = [(["Super", "Ctrl", "Alt", "V"], "Cambiar de modo (siempre)"), (["Super", "← →"], "Ir a otra columna"),
             (["Super", "Shift", "rueda"], "Deslizar las columnas"), (["3 dedos ↔"], "Deslizar las columnas"),
             (["3 dedos ↕"], "Mover la ventana"), (["Super", ";"], "Columna más angosta"), (["Super", "'"], "Columna más ancha"),
             (["Super", "Alt", "↑ ↓"], "Anchos fijos"), (["Super", "Alt", "← →"], "Intercambiar columnas"),
             (["Super", "Alt", "rueda"], "Ventana a otro workspace")]

def slider(label, value):
    x = value / 90 * 100
    return (f'<div class="z"><div class="l"><span>{label}</span><small>{value}%</small></div><div class="s">'
            f'<i style="width:calc({x}% - 6px)"></i><u style="left:{x}%"></u><b style="left:calc({x}% + 6px)"></b></div></div>')

sliders = slider("Todo", 40) + "<hr>" + "".join(slider(*v) for v in (("Barra de tareas", 0), ("Widgets", 50), ("Barra izquierda", 50), ("Barra derecha", 50), ("Barra de sistema", 50)))
rows = "".join('<div class="k">' + "".join(f"<em>{k}</em>" for k in keys) + f"<small>{text}</small></div>" for keys, text in SHORTCUTS)
window = lambda x, w, title, color, focus="": (f'<div class="win {focus}" style="left:{x}px;width:{w}px"><div class="tb">'
          f'<i style="background:{color}"></i>{title}</div>' + "".join(f'<p style="width:{n}%"></p>' for n in (80, 62, 91, 47, 74, 55, 83, 39)) + "</div>")

page = f'''<meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0;font-style:normal}}
body{{width:1000px;height:900px;overflow:hidden;position:relative;font-family:Inter,sans-serif;color:#f1dfda;font-size:13px}}
body>*{{position:absolute}}
.bar{{left:0;right:0;top:0;height:40px;background:#1d1517d0;backdrop-filter:blur(13px)}}
.ico{{left:802px;top:6px;width:28px;height:28px;border-radius:14px;background:#ffb59a;color:#55200d;display:grid;place-items:center}}
.pill{{position:absolute;top:4px;height:32px;border-radius:12px;background:#3f2d29aa;display:grid;place-items:center;padding:0 16px}}
.win{{top:48px;height:844px;border-radius:18px;background:#1a1113b8;backdrop-filter:blur(13px);border:1px solid #f1dfda24;padding:14px;overflow:hidden}}
.win.f{{border:2px solid #ffb59a}} .tb{{display:flex;gap:8px;align-items:center;margin-bottom:18px;white-space:nowrap}}
.tb i{{width:16px;height:16px;border-radius:5px}} p{{height:9px;border-radius:5px;background:#f1dfda2e;margin-bottom:14px}}
.pop{{left:636px;top:40px;width:360px;padding:16px;border-radius:22px;background:#1a1113b0;backdrop-filter:blur(16px) saturate(1.25);border:1px solid #f1dfda24}}
.h{{display:flex;justify-content:space-between;font-size:17px}} small{{color:#c3aaa3}}
.z{{margin-top:6px}} .l{{display:flex;justify-content:space-between;margin-bottom:2px}}
.s{{position:relative;height:26px}} .s i,.s b{{position:absolute;top:5px;height:16px;border-radius:6px}}
.s i{{left:0;background:#ffb59a}} .s b{{right:0;background:#3f2d29}} .s u{{position:absolute;top:0;width:3px;height:26px;margin-left:-1px;background:#ffb59a}}
hr{{border:0;height:1px;background:#4d3b3d;margin:8px 0}}
.sel{{display:flex;gap:6px;margin:8px 0}} .sel span{{height:34px;border-radius:17px;background:#3f2d29;display:grid;place-items:center;flex:1;font-size:12px}}
.sel span.on{{background:#ffb59a;color:#55200d}} .sel span.q{{flex:0 0 34px;font-size:16px;font-weight:700}}
.k{{display:flex;gap:3px;margin-top:4px;align-items:center}} .k em{{background:#3f2d29;border-radius:6px;height:20px;padding:0 5px;display:grid;place-items:center;font-size:10.5px}}
.k small{{margin-left:auto;font-size:11px}}
.tag{{left:14px;bottom:14px;padding:6px 12px;border-radius:10px;background:#000c;color:#fff;font-weight:600}}
</style>
<div style="left:0;top:0">{fondo.svg("lago", 1000, 900)}</div>
{window(-250, 300, "Archivos", "#b08a3e")}{window(56, 470, "Navegador", "#c2554a", "f")}{window(532, 470, "Editor", "#3d7ea6")}
<div class="bar"><div class="pill" style="left:300px">● ● ● ● ●</div><div class="pill" style="left:470px">13:43</div></div>
<div class="ico">⚙</div>
<div class="pop" data-liquid="#1d1517d0|#1a1113b0"><div class="h"><span>Ajustes</span><span>▭</span></div><small style="display:block;margin-top:6px">Transparencia</small>{sliders}<hr>
<small>Ventanas</small><div class="sel"><span>▦ Clásicas</span><span class="on">▥ Desplazables</span><span class="q on">?</span></div>
<div style="color:#ffb59a;font-size:12px">Atajos del modo Desplazables</div>{rows}</div>
<div class="tag">SIMULACIÓN</div>''' + fondo.LIQUIDO.replace("802", "802")

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 1000, "height": 900}, device_scale_factor=1.6)
    pg.set_content(page)
    print("alto del panel:", pg.evaluate("document.querySelector('.pop').offsetHeight"))
    pg.screenshot(path=sys.argv[1])
    b.close()
