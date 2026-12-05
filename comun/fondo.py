"""Fondo de pantalla con mucho detalle, para juzgar transparencia y desenfoque en las vistas previas."""
import random

TEMAS = {
 "atardecer": dict(cielo=["#1d1440", "#6d2f6b", "#e4626f", "#ffc07a"], sol="#ffe3a1", montes=["#8a4a78", "#5b2f62", "#37204a", "#1d1230"],
                   agua=["#c25d6c", "#2a1638"], globos=["#ff5d73", "#ffd166", "#4ecdc4", "#f4f1de"]),
 "lago": dict(cielo=["#041a2f", "#0d4a63", "#2f9c95", "#bff0d4"], sol="#f2fff1", montes=["#3f8f8a", "#23666b", "#12444f", "#082a35"],
              agua=["#4fb3a9", "#06202b"], globos=["#f77f00", "#fcbf49", "#e63946", "#eae2b7"]),
}

def svg(tema, w, h, seed=7):
    t, r = TEMAS[tema], random.Random(seed)
    horizon = int(h * 0.70)
    c = t["cielo"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
           f'<defs><linearGradient id="c-{tema}" x1="0" y1="0" x2="0" y2="1">' +
           "".join(f'<stop offset="{i/3}" stop-color="{v}"/>' for i, v in enumerate(c)) + "</linearGradient>",
           f'<linearGradient id="a-{tema}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{t["agua"][0]}"/>'
           f'<stop offset="1" stop-color="{t["agua"][1]}"/></linearGradient></defs>',
           f'<rect width="{w}" height="{horizon}" fill="url(#c-{tema})"/>']
    out += [f'<circle cx="{r.uniform(0,w):.0f}" cy="{r.uniform(0,h*.4):.0f}" r="{r.choice([.7,1,1.4,2])}" fill="#fff" opacity="{r.uniform(.3,1):.2f}"/>' for _ in range(220)]
    sx, sy = w * 0.64, h * 0.40
    out += [f'<circle cx="{sx}" cy="{sy}" r="{rad}" fill="{t["sol"]}" opacity="{op}"/>' for rad, op in ((120, .12), (90, .2), (62, 1))]
    for _ in range(26):
        x, y = r.uniform(0, w), r.uniform(h*.12, h*.46)
        out.append(f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{r.uniform(25,90):.0f}" ry="{r.uniform(2,7):.0f}" fill="{c[3]}" opacity="{r.uniform(.15,.5):.2f}"/>')
    for i, color in enumerate(t["montes"]):
        base, x, pts = h * (0.50 + i * 0.06), -20, [f"-20,{horizon}"]
        while x < w + 40:
            pts.append(f"{x:.0f},{base + r.uniform(-60, 35) * (1 - i * .15):.0f}")
            x += r.uniform(18, 52)
        out.append(f'<polygon points="{" ".join(pts)} {w+40},{horizon}" fill="{color}"/>')
    out.append(f'<rect y="{horizon}" width="{w}" height="{h-horizon}" fill="url(#a-{tema})"/>')
    for _ in range(170):
        y = r.uniform(horizon + 3, h)
        x = sx + r.uniform(-55, 55) if r.random() < .35 else r.uniform(0, w)
        out.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{r.uniform(8,48):.0f}" height="2" rx="1" fill="{t["sol"]}" opacity="{r.uniform(.15,.7):.2f}"/>')
    for side in (0, 1):
        for _ in range(34):
            x = r.uniform(0, w*.30) if side == 0 else r.uniform(w*.74, w)
            y, s = r.uniform(horizon - 4, horizon + 30), r.uniform(20, 70)
            out.append(f'<path d="M{x:.0f},{y-s:.0f} l{s*.2:.0f},{s*.4:.0f} h{-s*.08:.0f} l{s*.2:.0f},{s*.35:.0f} h{-s*.1:.0f} l{s*.18:.0f},{s*.3:.0f} h{-s*.8:.0f} l{s*.18:.0f},{-s*.3:.0f} h{-s*.1:.0f} l{s*.2:.0f},{-s*.35:.0f} h{-s*.08:.0f}z" fill="{t["montes"][3]}"/>')
    # Globos aerostáticos: detrás del panel y fuera de él, para comparar
    for x, y, s, k in ((.17, .23, 46, 0), (.43, .55, 34, 1), (.66, .17, 40, 2), (.87, .33, 54, 0), (.36, .09, 22, 3), (.80, .57, 26, 1)):
        x, y, color, band = w*x, h*y, t["globos"][k], t["globos"][(k+1) % 4]
        out.append(f'<g><path d="M{x},{y+s*1.2} C{x-s*1.4},{y+s*.1} {x-s},{y-s} {x},{y-s} C{x+s},{y-s} {x+s*1.4},{y+s*.1} {x},{y+s*1.2}z" fill="{color}"/>'
                   f'<path d="M{x},{y+s*1.2} C{x-s*.6},{y+s*.1} {x-s*.45},{y-s} {x},{y-s} C{x+s*.45},{y-s} {x+s*.6},{y+s*.1} {x},{y+s*1.2}z" fill="{band}"/>'
                   f'<path d="M{x-s*.12},{y+s*1.1} L{x-s*.15},{y+s*1.5} M{x+s*.12},{y+s*1.1} L{x+s*.15},{y+s*1.5}" stroke="#222" fill="none"/>'
                   f'<rect x="{x-s*.2}" y="{y+s*1.48}" width="{s*.4}" height="{s*.28}" fill="#3a2418"/></g>')
    return "".join(out) + "</svg>"

# Dibuja los elementos con data-liquid="colorBarra|colorVidrio" como gota pegada a la barra
# (misma forma que comun/LiquidPopup.qml). Va al final del HTML de la vista previa.
LIQUIDO = """<script>
for (const el of document.querySelectorAll('[data-liquid]')) {
  const [bar, glass] = el.dataset.liquid.split('|'), w = el.offsetWidth, h = el.offsetHeight, n = 22, r = 23;
  const d = `M0 0 Q${n} 0 ${n} ${n} L${n} ${h-r} Q${n} ${h} ${n+r} ${h} L${n+w-r} ${h} Q${n+w} ${h} ${n+w} ${h-r} L${n+w} ${n} Q${n+w} 0 ${w+2*n} 0`;
  const place = `position:absolute;left:${el.offsetLeft-n}px;top:${el.offsetTop}px;width:${w+2*n}px;height:${h}px;`;
  const drop = document.createElement('div');
  drop.style.cssText = place + `clip-path:path('${d} Z');backdrop-filter:blur(13px) saturate(1.25);background:linear-gradient(${bar} 0,${glass} 90px)`;
  const line = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  line.style.cssText = place + 'overflow:visible';
  line.innerHTML = `<path d="${d}" fill="none" stroke="#ffffff1f"/>`;
  el.before(drop, line);
  Object.assign(el.style, {background: 'transparent', border: '0', backdropFilter: 'none'});
}
</script>"""
