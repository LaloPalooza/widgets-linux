"""SIMULACIÓN: menús propios de end-4 convertidos a líquido."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "comun"))
import fondo

row = lambda a, b: f'<div class="r"><span>{a}</span><b>{b}</b></div>'
page = f'''<meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0;font-style:normal}}
body{{width:760px;height:380px;overflow:hidden;position:relative;font-family:Inter,sans-serif;color:#f1dfda;font-size:13px}}
body>*{{position:absolute}}
.bar{{left:0;right:0;top:0;height:40px;background:#1d1517}}
.pill{{position:absolute;top:4px;height:32px;border-radius:12px;background:#3f2d29;display:flex;align-items:center;justify-content:center}}
.pop{{top:40px;padding:14px}} .r{{display:flex;justify-content:space-between;gap:16px;line-height:2}} h3{{color:#ffb59a;font-size:13px;margin-bottom:4px}} b{{font-weight:500}}
.cols{{display:flex;gap:22px}} .cols>div{{width:110px}}
.m{{padding:9px 8px;border-radius:10px}} .m.on{{background:#3f2d29}}
.tag{{left:12px;bottom:12px;padding:6px 12px;border-radius:10px;background:#000b;color:#fff;font-weight:600}}
</style>
<div style="left:0;top:0">{fondo.svg("atardecer", 760, 380)}</div>
<div class="bar"><div class="pill" style="left:110px;width:190px">CPU 18% · RAM 24%</div>
<div class="pill" style="left:350px;width:100px">12:43</div><div class="pill" style="left:540px;width:130px">◆ &nbsp; ● &nbsp; ▲</div></div>
<div class="pop" data-liquid="#1d1517|#1a111380" style="left:70px;width:270px"><div class="cols">
<div><h3>Memoria</h3>{row("En uso", "15.3 GB")}{row("Libre", "47.2 GB")}{row("Total", "62.5 GB")}</div>
<div><h3>Procesador</h3>{row("Carga", "18%")}{row("Núcleos", "12")}</div></div></div>
<div class="pop" data-liquid="#1d1517|#1a111380" style="left:525px;width:170px;padding:8px">
<div class="m">Fijar</div><div class="m on">Abrir</div><div class="m">Ajustes</div><div class="m">Salir</div></div>
<div class="tag">SIMULACIÓN · menús de end-4</div>''' + fondo.LIQUIDO

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    pg = b.new_page(viewport={"width": 760, "height": 380}, device_scale_factor=2)
    pg.set_content(page)
    pg.screenshot(path=sys.argv[1])
    b.close()
