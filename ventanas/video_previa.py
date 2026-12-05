"""SIMULACIÓN en video: modo clásico y desplazable, con el atajo de cada paso. Uso: video_previa.py salida.mp4"""
import json, subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "comun"))
import fondo

X, Y, W, H, G = 5, 45, 1270, 670, 8
steps = []      # cada paso: lo que se ve después de pulsar
t = 0.0

def add(seconds, keys, text, mode, rects, focus, tape=None, move=0.45, toast=""):
    global t
    steps.append(dict(t=t, keys=keys, text=text, mode=mode, rects=rects, focus=focus, tape=tape, move=move, toast=toast))
    t += seconds

# ---------- Clásicas (dwindle) ----------
C = "Clásicas"
full = [X, Y, W, H]
half = (W - G) / 2
left, right = [X, Y, half, H], [X + half + G, Y, half, H]
hh = (H - G) / 2
tr, br = [right[0], Y, half, hh], [right[0], Y + hh + G, half, hh]
q = (half - G) / 2
bl, brr = [br[0], br[1], q, hh], [br[0] + q + G, br[1], q, hh]

add(1.6, [], "Modo clásico: cada ventana nueva divide el espacio", C, {}, "")
add(1.8, ["Super", "Enter"], "Abrir terminal", C, {"term": full}, "term")
add(1.8, ["Super", "W"], "Abrir navegador", C, {"term": left, "web": right}, "web")
add(1.8, ["Super", "E"], "Abrir archivos", C, {"term": left, "web": tr, "files": br}, "files")
add(2.4, ["Super", "C"], "Abrir editor: las ventanas se van encogiendo", C, {"term": left, "web": tr, "files": bl, "code": brr}, "code")
add(1.7, ["Super", "←"], "Cambiar el foco", C, {"term": left, "web": tr, "files": bl, "code": brr}, "files")
wide = (half - G) * 0.6
add(1.9, ["Super", "'"], "Ajustar la división", C,
    {"term": left, "web": tr, "files": [br[0], br[1], wide, hh], "code": [br[0] + wide + G, br[1], half - G - wide, hh]}, "files")
add(2.0, ["Super", "Q"], "Cerrar la ventana", C, {"term": left, "web": tr, "code": br}, "code")

# ---------- Desplazables ----------
D = "Desplazables"
order, widths, offset = ["term", "web", "code"], {}, 0.0

def tape(focus, new_offset=None):
    """Rectángulos de las columnas; sin new_offset la vista se mueve lo mínimo para ver el foco."""
    global offset
    px, positions, x = {}, {}, 0.0
    for name in order:
        px[name] = widths.get(name, 0.5) * (W + G) - G
        positions[name] = x
        x += px[name] + G
    total = x - G
    if new_offset is None:
        a, b = positions[focus], positions[focus] + px[focus]
        if a < offset: offset = a
        elif b > offset + W: offset = b - W
    else:
        offset = new_offset
    offset = max(0.0, min(offset, max(0.0, total - W)))
    rects = {n: [X + positions[n] - offset, Y, px[n], H] for n in order}
    return rects, dict(cols=[[n, positions[n], px[n]] for n in order], offset=offset, total=total)

def step(seconds, keys, text, focus, new_offset=None, **extra):
    rects, info = tape(focus, new_offset)
    add(seconds, keys, text, D, rects, focus, info, **extra)

column = half + G
step(2.8, ["Super", "Ctrl", "Alt", "V"], "Cambiar a Desplazables: las mismas ventanas pasan a columnas", "code",
     move=0.8, toast="Ventanas · Modo desplazables")
step(1.5, ["Super", "←"], "Ir a la columna de la izquierda", "web")
step(2.0, ["Super", "←"], "La vista se desliza hasta la ventana", "term", move=0.6)
order.insert(1, "files")
step(2.2, ["Super", "E"], "Abrir archivos: nueva columna, nada se encoge", "files")
order.insert(2, "music")
step(2.4, ["Super", "W"], "Abrir otra ventana: la cinta sigue creciendo", "music", move=0.6)
step(1.5, ["Super", "Shift", "rueda ↓"], "Deslizar a la columna siguiente", "web", offset + column, move=0.55)
step(2.0, ["Super", "Shift", "rueda ↓"], "Otra columna más", "code", offset + column, move=0.55)
step(2.8, ["3 dedos →"], "Deslizar con el touchpad hasta el principio", "term", 0.0, move=1.6)
widths["term"] = 0.6
step(1.5, ["Super", "'"], "Columna más ancha", "term")
widths["term"] = 0.5
step(1.5, ["Super", ";"], "Columna más angosta", "term")
widths["term"] = 0.667
step(1.6, ["Super", "Alt", "↑"], "Siguiente ancho fijo (⅔)", "term")
widths["term"] = 1.0
step(1.8, ["Super", "Alt", "↑"], "Siguiente ancho fijo (pantalla completa)", "term")
widths["term"] = 0.667
step(1.2, ["Super", "Alt", "↓"], "Ancho fijo anterior", "term")
widths["term"] = 0.5
step(1.5, ["Super", "Alt", "↓"], "Ancho fijo anterior (½)", "term")
order[0], order[1] = order[1], order[0]
step(2.2, ["Super", "Alt", "→"], "Intercambiar con la columna de la derecha", "term", move=0.55)
order.remove("term")
step(2.0, ["Super", "Q"], "Cerrar: las columnas se recorren", "music")

# ---------- Regreso ----------
add(2.6, ["Super", "Ctrl", "Alt", "V"], "Volver a Clásicas", C,
    {"files": left, "music": tr, "web": bl, "code": brr}, "music", move=0.8, toast="Ventanas · Modo clásicas")
add(2.2, [], "El mismo botón está en Ajustes → Ventanas", C,
    {"files": left, "music": tr, "web": bl, "code": brr}, "music")

PAGE = """<meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0;font-style:normal}
body{width:1280px;height:720px;overflow:hidden;position:relative;font-family:Inter,sans-serif;color:#f1dfda;font-size:13px}
body>div{position:absolute} #root{inset:0}
.bar{left:0;right:0;top:0;height:40px;background:#1d1517e0;display:flex;align-items:center;justify-content:center;gap:10px;z-index:5}
.bar span{background:#3f2d29;border-radius:12px;padding:6px 16px} .bar span.m{background:#ffb59a;color:#55200d;font-weight:700}
.win{position:absolute;border-radius:18px;background:#1a1113d6;border:1px solid #f1dfda2a;overflow:hidden;backdrop-filter:blur(12px)}
.win.f{border:2px solid #ffb59a}
.tb{display:flex;gap:8px;align-items:center;padding:12px 14px;font-weight:600;white-space:nowrap} .tb i{width:16px;height:16px;border-radius:5px;flex:none}
.body{padding:0 14px;white-space:nowrap}
.mono{font:13px/22px "DejaVu Sans Mono",monospace;white-space:pre}
.url{height:30px;border-radius:15px;background:#3f2d29;margin-bottom:12px;padding:6px 14px;color:#c3aaa3}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:10px} .cards b{height:96px;border-radius:12px;background:#3f2d29}
.folders{display:grid;grid-template-columns:repeat(auto-fill,minmax(86px,1fr));gap:14px;text-align:center;font-size:11px}
.folders i{display:block;width:52px;height:38px;margin:0 auto 5px;border-radius:7px;background:#ffb59a;opacity:.85}
.code u{display:block;height:9px;border-radius:5px;margin-bottom:12px;text-decoration:none}
.album{width:150px;height:150px;border-radius:18px;margin:20px auto;background:linear-gradient(135deg,#4ecdc4,#6d2f6b)}
.keys{left:50%;bottom:20px;transform:translateX(-50%);background:#0d0809f2;border:1px solid #ffb59a88;border-radius:18px;padding:12px 18px;
 display:flex;gap:7px;align-items:center;white-space:nowrap;z-index:6;box-shadow:0 8px 30px #000a}
.keys em{background:#ffb59a;color:#40180a;border-radius:8px;padding:5px 11px;font-weight:800;font-size:16px;box-shadow:0 3px 0 #a8664f}
.keys span{font-size:16px;margin-left:8px}
.map{left:50%;bottom:84px;transform:translateX(-50%);background:#0d0809e8;border-radius:12px;padding:8px 12px;z-index:6;text-align:center;font-size:10px;color:#c3aaa3}
.toast{right:14px;top:50px;background:#0d0809f2;border:1px solid #f1dfda33;border-radius:14px;padding:12px 18px;font-weight:600;z-index:7}
.tag{right:12px;bottom:12px;padding:5px 10px;border-radius:9px;background:#000c;color:#fff;font-weight:600;z-index:8;font-size:12px}
</style><div style="left:0;top:0">__FONDO__</div><div id="root"></div><div class="tag">SIMULACIÓN</div>
<script>
const STEPS=__STEPS__;
const APPS={term:["Terminal","#4a4a68"],web:["Navegador","#c2554a"],files:["Archivos","#b08a3e"],code:["Editor","#3d7ea6"],music:["Navegador 2","#3f8f6b"]};
const lines=(n,f)=>[...Array(n)].map((_,i)=>f(i)).join('');
const BODY={
 term:'<div class="mono">~ ❯ ls\\nDocumentos  Descargas  Música\\n~ ❯ git status\\nEn la rama main\\nnada para hacer commit\\n~ ❯ ▍</div>',
 web:'<div class="url">ejemplo.local</div><div class="cards">'+lines(9,()=>'<b></b>')+'</div>',
 files:'<div class="folders">'+['Documentos','Descargas','Imágenes','Música','Videos','Proyectos','Fotos','Respaldos'].map(n=>`<div><i></i>${n}</div>`).join('')+'</div>',
 code:'<div class="code">'+lines(24,i=>`<u style="margin-left:${(i*7)%4*18}px;width:${90+(i*53)%210}px;background:${['#ffb59a','#4ecdc4','#ffd166','#f1dfda55'][i%4]}"></u>`)+'</div>',
 music:'<div class="url">otra.pagina.local</div><div class="album"></div><div class="cards">'+lines(4,()=>'<b></b>')+'</div>'};
const ease=u=>{u=Math.max(0,Math.min(1,u));return u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2};
const mix=(a,b,u)=>a+(b-a)*u;
function frame(t){
 let i=0; while(i+1<STEPS.length&&STEPS[i+1].t<=t)i++;
 const s=STEPS[i], p=STEPS[i-1]||s, dt=t-s.t, delay=s.keys.length?.35:0;   // primero se ve la tecla
 const u=ease((dt-delay)/s.move), shown=dt>=delay?s:p;
 let html=`<div class="bar" style="position:absolute"><span>● ● ● ● ●</span><span>13:48</span><span class="m">Ventanas: ${shown.mode}</span></div>`;
 const ids=new Set([...Object.keys(p.rects),...Object.keys(s.rects)]);
 for(const id of ids){
  const a=p.rects[id], b=s.rects[id]; let r, op=1, sc=1;
  if(a&&b) r=a.map((v,k)=>mix(v,b[k],u));
  else if(b){ if(dt<delay)continue; r=b; op=u; sc=.86+.14*u }
  else { if(u>=1)continue; r=a; op=1-u; sc=1-.12*u }
  if(r[0]>1280||r[0]+r[2]<0)continue;
  html+=`<div class="win ${shown.focus===id?'f':''}" style="left:${r[0]}px;top:${r[1]}px;width:${r[2]}px;height:${r[3]}px;opacity:${op};transform:scale(${sc})">
   <div class="tb"><i style="background:${APPS[id][1]}"></i>${APPS[id][0]}</div><div class="body">${BODY[id]}</div></div>`;
 }
 if(s.tape){
  const from=p.tape||s.tape, off=mix(from.offset,s.tape.offset,u), k=300/Math.max(s.tape.total,2548);
  html+=`<div class="map" style="position:absolute"><svg width="${s.tape.total*k+8}" height="34">
   ${s.tape.cols.map(([n,x,w])=>`<rect x="${4+x*k}" y="4" width="${w*k-2}" height="26" rx="4" fill="${APPS[n][1]}"/>`).join('')}
   <rect x="${4+off*k-2}" y="1" width="${1270*k+2}" height="32" rx="6" fill="none" stroke="#fff" stroke-width="2"/></svg><br>guía del video: el marco blanco es tu pantalla</div>`;
 }
 const pop=1+.12*Math.max(0,1-dt/.3);
 html+=`<div class="keys" style="position:absolute;transform:translateX(-50%) scale(${s.keys.length?pop:1})">${s.keys.map(k=>`<em>${k}</em>`).join('<b>+</b>')}<span>${s.text}</span></div>`;
 if(s.toast&&dt>delay) html+=`<div class="toast" style="position:absolute;opacity:${Math.min(1,(dt-delay)/.25)}">${s.toast}</div>`;
 root.innerHTML=html;
}
</script>"""

if __name__ == "__main__":
    page = PAGE.replace("__FONDO__", fondo.svg("atardecer", 1280, 720)).replace("__STEPS__", json.dumps(steps))
    fps = 24
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        p = browser.new_page(viewport={"width": 1280, "height": 720})
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_content(page)
        for i in range(int(t * fps)):
            p.evaluate(f"frame({i / fps})")
            p.screenshot(path=f"{tmp}/{i:05}.jpg", quality=92, type="jpeg")
        browser.close()
        assert not errors, errors
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/%05d.jpg",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21", "-movflags", "+faststart", sys.argv[1]], check=True)
    print(f"{len(steps)} pasos, {t:.1f} s")
