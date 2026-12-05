"""SIMULACIÓN de la barra de sistema (HTML, no es Quickshell). Uso: vista_previa.py foto.png video.mp4"""
import subprocess, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "comun"))
import fondo

PAGE = """<meta charset="utf-8"><style>
*{box-sizing:border-box;margin:0;padding:0;font-style:normal}
body{overflow:hidden;position:relative;font-family:Inter,sans-serif;color:#f1dfda;font-size:13px;width:__W__px;height:__H__px}
.wp{position:absolute;left:0;top:0}
.panel{position:absolute;width:445px;border-radius:19px;background:#1a111380;border:1px solid #f1dfda24;
 backdrop-filter:blur(14px) saturate(1.25);padding:12px;overflow:hidden;transform-origin:bottom left}
.in{display:flex;flex-direction:column;height:100%;font-size:13px}
.gap{flex:1;min-height:8px}
svg.i{width:18px;height:18px;fill:currentColor;flex:none}
small{color:#c3aaa3}
.head{display:flex;align-items:center;justify-content:space-between;font-size:18px}
.desk{width:28px;height:28px;border-radius:14px;background:#3f2d29;display:grid;place-items:center}
.title{display:flex;align-items:center;gap:6px;margin-bottom:6px} .title svg.i{color:#ffb59a}
.bat{display:flex;gap:10px;align-items:center}
.cards{flex:1;display:grid;grid-template-columns:1fr 1fr;gap:8px}
.card{background:#3f2d29;border-radius:14px;padding:8px 9px;height:52px;white-space:nowrap;font-size:12px} .card small{display:block;font-size:11px}
.cpu{display:flex;gap:8px;align-items:center}
.threads{flex:1;display:flex;justify-content:space-between;text-align:center;font-size:9.5px;color:#c3aaa3}
.col i{display:block;width:11px;height:54px;border-radius:6px;background:#3f2d29;position:relative;margin:2px auto}
.col i b{position:absolute;left:0;right:0;bottom:0;border-radius:6px;background:#ffb59a}
.temps{display:grid;grid-template-columns:1fr 1fr 1fr;gap:4px 10px;margin-top:8px;font-size:11.5px}
.temps div>span{display:flex;justify-content:space-between;white-space:nowrap} .temps i{display:block;height:3px;border-radius:2px;background:#3f2d29;overflow:hidden;margin-top:1px}
.temps i b{display:block;height:3px;background:#ffb59a}
.btn{display:inline-flex;align-items:center;gap:4px;height:24px;padding:0 9px;border-radius:12px;background:#ffb59a;color:#55200d;font-size:11.5px}
.btn svg.i{width:14px;height:14px}
.row{display:flex;align-items:center;gap:6px;justify-content:space-between}
.disk{background:#3f2d29;border-radius:14px;padding:5px 8px 6px 10px;margin-top:5px}
.vol{margin-top:2px;font-size:11px} .vol u{display:block;height:4px;border-radius:2px;background:#5b4540;margin-top:1px;overflow:hidden}
.vol u b{display:block;height:4px;background:#ffb59a}
.apps{display:flex;margin:4px 0 0} .app{background:#3f2d29;border-radius:12px;height:62px;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:10.5px;white-space:nowrap;overflow:hidden}
.app i{width:26px;height:26px;border-radius:8px;display:grid;place-items:center;color:#fff;font-weight:700;font-size:14px}
.bar{position:absolute;left:0;right:0;top:0;height:40px;background:#1d1517a8;backdrop-filter:blur(13px);display:flex;align-items:center;justify-content:center;gap:10px}
.bar span{background:#3f2d29aa;border-radius:12px;padding:6px 16px}
.tag{position:absolute;right:12px;bottom:12px;padding:6px 12px;border-radius:10px;background:#000b;color:#fff;font-weight:600}
</style>
<div class="wp">__FONDO__</div><div class="bar"><span>● ● ● ● ●</span><span>13:05</span><span>Wi‑Fi&nbsp; BT</span></div><div id="root"></div><div class="tag">SIMULACIÓN</div>
<script>
const P={bolt:"M11 21h-1l1-7H7.500c-.9 0-.3-.8-.3-.8C8.5 10.9 10.4 7.5 13 3h1l-1 7h3.500c.5 0 .6.3.5.5C13.1 17.8 11 21 11 21z",
bat:"M15.7 4H14V2h-4v2H8.3C7.6 4 7 4.6 7 5.3v15.4c0 .7.6 1.3 1.3 1.3h7.4c.7 0 1.3-.6 1.3-1.3V5.3C17 4.6 16.4 4 15.7 4z",
cpu:"M7 7h10v10H7zM9 2h2v3H9zm4 0h2v3h-2zM9 19h2v3H9zm4 0h2v3h-2zM2 9h3v2H2zm0 4h3v2H2zm17-4h3v2h-3zm0 4h3v2h-3z",
hdd:"M4 4h16v16H4zm8 3a5 5 0 100 10 5 5 0 000-10zm0 4a1 1 0 110 2 1 1 0 010-2z",
apps:"M4 4h4v4H4zm6 0h4v4h-4zm6 0h4v4h-4zM4 10h4v4H4zm6 0h4v4h-4zm6 0h4v4h-4zM4 16h4v4H4zm6 0h4v4h-4zm6 0h4v4h-4z",
eject:"M5 17h14v2H5zm7-12L5.3 15h13.4z", usb:"M11 3L8 7h2v7H8v-3H7v-3H4v3h1v3c0 .6.4 1 1 1h4v2.3a2.500 2.500 0 102 0V12h3c.6 0 1-.4 1-1V9h1V6h-3v3h1v1h-2V7h2z",
desk:"M3 4h18v12H3zm2 2v8h14V6zm4 12h6v2H9z"};
const icon=(n,s='')=>`<svg class="i" style="${s}" viewBox="0 0 24 24"><path d="${P[n]}"/></svg>`;
const wave=n=>Math.sin(n*12.9898)*43758.5453%1;

function ring(size,thick,frac){const r=(size-thick)/2,c=2*Math.PI*r;
 return `<circle cx="${size/2}" cy="${size/2}" r="${r}" fill="none" stroke="#3f2d29" stroke-width="${thick}"/>
 <circle cx="${size/2}" cy="${size/2}" r="${r}" fill="none" stroke="#ffb59a" stroke-width="${thick}" stroke-linecap="round" stroke-dasharray="${c*frac} ${c}" transform="rotate(-90 ${size/2} ${size/2})"/>`}

function bateria(t){
 const k=1-Math.pow(1-Math.min(1,t/1.1),3), level=.63*k, phase=t*3.3;
 let bolts='';
 for(let i=0;i<8;i++){const u=((t-i*.16)%1.28+1.28)%1.28; const g=u<.45?Math.sin(u/.45*Math.PI/2):Math.max(0,1-(u-.45)/.7);
  const a=i*45+t*20, s=(i%2?16:22)*(.7+.45*g);
  bolts+=`<g transform="rotate(${a} 130 130) translate(130 15) scale(${s/24}) translate(-12 -12)" opacity="${.2+.8*g}"><path fill="#ffb59a" d="${P.bolt}"/></g>`}
 const path=(shift)=>{let d='M42 218';const base=42+176*(1-level);for(let x=0;x<=176;x+=4)d+=`L${42+x} ${base+7*Math.sin(Math.PI*Math.max(.03,level))*Math.sin(x/26+phase+shift)}`;return d+'L218 218Z'};
 return `<div class="bat"><svg width="156" height="156" viewBox="0 0 260 260">${bolts}<g transform="translate(28 28)">${ring(204,9,level)}</g>
 <clipPath id="c${__ID__}"><circle cx="130" cy="130" r="88"/></clipPath><g clip-path="url(#c${__ID__})" fill="#ffb59a"><path opacity=".22" d="${path(2.2)}"/><path opacity=".42" d="${path(0)}"/></g>
 <text x="130" y="134" text-anchor="middle" font-size="45" fill="#fff">${Math.round(level*100)}%</text><text x="130" y="160" text-anchor="middle" font-size="17" fill="#ead6d0">Cargando</text></svg>
 <div class="cards">${[["Salud","84% · 76 Wh"],["Ciclos","212"],["Para llenarse","0 h 48 min"],["Potencia","30 W"]].map(([a,b])=>`<div class="card"><small>${a}</small><div>${b}</div></div>`).join('')}</div></div>`}

function cpu(t){
 const k=1-Math.pow(1-Math.min(1,t/.8),3), step=Math.floor(t/1.5);
 const uses=[...Array(12)].map((_,i)=>{const v=n=>8+Math.abs(wave(i*7+n*3+1))*62;const f=Math.min(1,(t%1.5)/.6);return (v(step)+(v(step+1)-v(step))*f)*k});
 const total=uses.reduce((a,b)=>a+b)/12;
 const g=(v,a,b)=>`<svg width="88" height="88" style="flex:none" viewBox="0 0 130 130">${ring(130,10,v/100)}<text x="65" y="64" text-anchor="middle" font-size="26" fill="#fff">${Math.round(v)}%</text><text x="65" y="83" text-anchor="middle" font-size="15" fill="#c3aaa3">${a}</text><text x="65" y="100" text-anchor="middle" font-size="14" fill="#c3aaa3">${b}</text></svg>`;
 const temps=[["CPU total",58],["Núcleo 0",55],["Núcleo 1",57],["Núcleo 2",54],["Núcleo 3",72],["Núcleo 4",53],["Núcleo 5",56],["SSD NVMe",41],["Chipset",47],["Wi-Fi",39],["Placa",44],["GPU en reposo",null]];
 return `<div class="cpu">${g(total,"CPU","3.4 GHz")}${g(25*k,"RAM","15.7 GB")}<div class="threads">${uses.map((u,i)=>`<div class="col">${Math.round(u)}<i><b style="height:${Math.max(11,u*.54)}px"></b></i>${i}</div>`).join('')}</div></div>
 <div class="temps">${temps.map(([n,c])=>`<div><span>${n}<em style="${c>=70?'color:#e7c58f':''}">${c?c+'°':'—'}</em></span><i><b style="width:${(c||0)*k}%;${c>=70?'background:#e7c58f':''}"></b></i></div>`).join('')}</div>`}

function discos(t){
 const working=t>1.3&&t<3.0, done=t>=3.0, k=1;
 const spin=`<svg class="i" viewBox="0 0 24 24" style="transform:rotate(${t*400}deg)"><circle cx="12" cy="12" r="8" fill="none" stroke="currentColor" stroke-width="3" stroke-dasharray="34 17"/></svg>`;
 const disk=(name,sub,ext,vols,busy)=>`<div class="disk"><div class="row">${icon(ext?'usb':'hdd','width:17px;height:17px;color:#ffb59a')}<span style="flex:1">${name}</span><small style="font-size:10.5px">${sub}</small>${ext?`<span class="btn" ${name==='USB de ejemplo'?'data-eject':''}>${busy?spin:icon('eject')} Extraer</span>`:''}</div>
 ${vols.map(([n,v,f])=>`<div class="vol"><div class="row"><span>${n}</span><small>${v}</small></div>${f===null?'':`<u><b style="width:${f*k}%"></b></u>`}</div>`).join('')}</div>`;
 return `<div class="row">${icon('hdd','color:#ffb59a')}<span>Discos</span><small style="flex:1">${done?'1 externo':'2 externos'}</small><span class="btn" style="opacity:${working?.5:1}">${icon('eject')} Extraer todos</span></div>
 ${working?'<div style="color:#ffb59a;font-size:11.5px;margin-top:4px">USB de ejemplo: Extrayendo…</div>':done?'<div style="color:#ffb59a;font-size:11.5px;margin-top:4px">USB de ejemplo: Ya puedes desconectarlo</div>':''}
 ${done?'':disk("USB de ejemplo","58.6 GB",1,[["DATOS · exfat","21.0 GB de 58.6 GB",36]],working)}
 ${disk("Disco externo","931 GB",1,[["Respaldo · ntfs","612 GB de 931 GB",66]],false)}
 ${disk("SSD NVMe","477 GB · sistema",0,[["root · btrfs","148 GB de 475 GB",31]])}
 ${disk("SSD SATA","477 GB · interno",0,[["Windows · ntfs","sin montar",null]])}
 ${disk("HDD compartido","932 GB · interno",0,[["compartido · ntfs","880 GB de 932 GB",94]])}`}

function apps(t){
 const names=[["Navegador","#c2554a","3 h 12 min"],["Terminal","#4a4a68","2 h 05 min"],["Editor","#3d7ea6","1 h 40 min"],["Música","#3f8f6b","58 min"],["Archivos","#b08a3e","31 min"],["Chat","#7a5ba6","22 min"]];
 const card=([n,c,note],i,showNote)=>{const u=Math.max(0,Math.min(1,(t-i*.045)/.32)),s=.85+.15*(u+Math.sin(u*Math.PI)*.35);
  return `<div class="app" style="width:${showNote?65.8:100.7}px;opacity:${u};transform:scale(${s})"><i style="background:${c}">${n[0]}</i>${n}${showNote?`<small style="font-size:9.5px">${note}</small>`:''}</div>`};
 return `<small>Recientes</small><div class="apps" style="gap:6px">${[1,0,4,5].map((n,i)=>card(names[n],i,0)).join('')}</div>
 <div style="margin-top:8px"><small>Más usadas</small><div class="apps" style="gap:5px">${names.map((a,i)=>card(a,i+4,1)).join('')}</div></div>`}

let __ID__=0;
// at = segundos desde que salió la barra; d = segundos desde que se pulsa "Extraer"
function panel(at,d,style){__ID__++;
 const enter=(o)=>{const u=Math.max(0,Math.min(1,(at-o*.07)/.34));return `opacity:${u};transform:translateY(${16*Math.pow(1-u,3)}px)`};
 const sec=(o,body)=>`<div class="gap"></div><div style="${enter(o)}">${body}</div>`;
 return `<div class="panel" style="${style}"><div class="in"><div class="head">Sistema<div class="desk">${icon('desk')}</div></div>
 ${sec(0,bateria(at))}${sec(1,`<div class="title">${icon('cpu')}CPU y temperaturas</div>`+cpu(at))}${sec(2,discos(d))}${sec(3,apps(Math.max(0,at-.2)))}</div></div>`}

const ease=u=>{u=Math.max(0,Math.min(1,u));return u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2};
function still(){root.innerHTML=panel(3.35,.5,`left:5px;top:45px;height:${innerHeight-50}px`)}
function frame(t){
 // 0-1 s: el mouse va a la esquina; 1.15 s: sale la barra; luego se extrae una USB
 const H=innerHeight, m=ease(t/1.0); let cx=540+(2-540)*m, cy=600+(H-3-600)*m;
 const go=(a,b,x1,y1,x2,y2)=>{if(t>=a){const u=ease((t-a)/(b-a));cx=x1+(x2-x1)*u;cy=y1+(y2-y1)*u}};
 const btn=root.querySelector('[data-eject]');
 if(!window.target&&btn&&t>=3){const r=btn.getBoundingClientRect();window.target=[r.left+r.width/2,r.top+r.height/2]}
 const [bx,by]=window.target||[390,600];
 go(4.2,5.2,2,H-3,bx,by);
 let html='';
 if(t>=1.15){const u=Math.min(1,(t-1.15)/.38), p=1+2.4*Math.pow(u-1,3)+1.4*Math.pow(u-1,2);
  html=panel(t-1.15,t<5.4?0:t-4.1,`left:5px;top:45px;height:${H-50}px;opacity:${Math.min(1,p)};transform:scale(${.7+.3*p})`)}
 root.innerHTML=html+`<svg style="position:absolute;left:${cx}px;top:${cy-(cy>H-30?18:0)}px" width="18" height="24"><path d="M1 1l0 18 5-5 3 8 4-2-3-7h7z" fill="#fff" stroke="#000"/></svg>`;
}
</script>"""

def page(w, h):
    return PAGE.replace("__W__", str(w)).replace("__H__", str(h)).replace("__FONDO__", fondo.svg("atardecer", w, h))

photo, video = sys.argv[1], sys.argv[2]
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    errors = []
    p = browser.new_page(viewport={"width": 600, "height": 1080}, device_scale_factor=2)
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_content(page(600, 1080))
    p.evaluate("still()")
    print("alto del contenido / disponible:", p.evaluate("(()=>{const i=document.querySelector('.in'),g=[...i.querySelectorAll('.gap')];return [i.offsetHeight-g.reduce((s,e)=>s+e.offsetHeight-8,0), i.offsetHeight]})()"))
    p.screenshot(path=photo)
    p = browser.new_page(viewport={"width": 600, "height": 1080})
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_content(page(600, 1080))
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(int(10 * 20)):
            p.evaluate(f"frame({i / 20})")
            p.screenshot(path=f"{tmp}/{i:04}.jpg", quality=92, type="jpeg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "20", "-i", f"{tmp}/%04d.jpg",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", video], check=True)
    browser.close()
    assert not errors, errors
