#!/usr/bin/env python3
"""Noticias de espectáculos y belleza (RSS en español, sin cuentas). Solo lee; guarda una copia en caché.

  noticias.py leer            la copia guardada (o vacía)
  noticias.py actualizar      descarga si la copia tiene más de 30 min (con --ya, siempre)

Salida: {"noticias": [{"titulo","enlace","fecha" (epoch),"fuente","categoria","imagen","resumen"}],
         "actualizado": epoch, "errores": ["fuente", ...]}
Fuentes propias en ~/.config/lalo-widgets/noticias-fuentes.json: [["Nombre", "categoria", "https://…/rss"], …]
"""
import email.utils
import html
import json
import os
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FUENTES = [
    ["Vogue México", "belleza", "https://www.vogue.mx/feed/rss"],
    ["Glamour México", "belleza", "https://www.glamour.mx/feed/rss"],
    ["Elle España", "belleza", "https://www.elle.com/es/rss/all.xml/"],
    ["Cosmopolitan", "belleza", "https://www.cosmopolitan.com/es/rss/all.xml/"],
    ["¡Hola!", "espectaculos", "https://www.hola.com/feeds/rss/any/any/50.xml"],
    ["Quién", "espectaculos", "https://www.quien.com/rss"],
    ["Infobae Teleshow", "espectaculos", "https://www.infobae.com/arc/outboundfeeds/rss/category/teleshow/"],
]
AGENTE = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) lalo-widgets-noticias/1.0"}
CADA = 30 * 60
MAXIMO = 80
CFG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lalo-widgets"
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lalo-widgets" / "noticias.json"
NS = {"media": "http://search.yahoo.com/mrss/", "content": "http://purl.org/rss/1.0/modules/content/",
      "atom": "http://www.w3.org/2005/Atom"}


def fuentes():
    try:
        propias = json.loads((CFG / "noticias-fuentes.json").read_text())
        if isinstance(propias, list) and all(isinstance(f, list) and len(f) == 3 for f in propias):
            return propias
    except (OSError, ValueError):
        pass
    return FUENTES


def texto(nodo):
    return (nodo.text or "").strip() if nodo is not None else ""


def limpiar(t, largo=220):
    t = html.unescape(re.sub(r"<[^>]+>", " ", html.unescape(t or "")))
    t = re.sub(r"\s+", " ", t).strip()
    return t if len(t) <= largo else t[:largo].rsplit(" ", 1)[0] + "…"


def fecha(t):
    if not t:
        return 0
    try:
        return int(email.utils.parsedate_to_datetime(t).timestamp())
    except (TypeError, ValueError):
        pass
    try:                                                   # ISO 8601 (Atom)
        from datetime import datetime
        return int(datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return 0


def imagen(item, cuerpo):
    for etiqueta in ("media:content", "media:thumbnail"):
        for m in item.findall(etiqueta, NS):
            url = m.get("url", "")
            if url and (m.get("medium") in (None, "image") or re.search(r"\.(jpe?g|png|webp)", url, re.I)):
                return url
    for e in item.findall("enclosure"):
        if e.get("type", "").startswith("image") and e.get("url"):
            return e.get("url")
    m = re.search(r'<img[^>]+src=["\']([^"\']+)', html.unescape(cuerpo or ""))
    return m.group(1) if m else ""


def leer_fuente(f):
    nombre, categoria, url = f
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENTE), timeout=20) as r:
        raiz = ET.fromstring(r.read())
    items = raiz.findall(".//item") or raiz.findall(".//atom:entry", NS)
    salida = []
    for it in items[:25]:
        enlace = texto(it.find("link"))
        if not enlace:
            a = it.find("atom:link", NS)
            enlace = a.get("href", "") if a is not None else ""
        cuerpo = texto(it.find("content:encoded", NS)) or texto(it.find("description")) or texto(it.find("atom:summary", NS))
        titulo = limpiar(texto(it.find("title")) or texto(it.find("atom:title", NS)), 160)
        if not titulo or not enlace.startswith("http"):
            continue
        salida.append({"titulo": titulo, "enlace": enlace, "fuente": nombre, "categoria": categoria,
                       "fecha": fecha(texto(it.find("pubDate")) or texto(it.find("atom:updated", NS))
                                      or texto(it.find("atom:published", NS))),
                       "imagen": imagen(it, cuerpo), "resumen": limpiar(cuerpo)})
    return salida


def leer():
    try:
        return json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {"noticias": [], "actualizado": 0, "errores": []}


def actualizar(forzar=False):
    guardado = leer()
    if not forzar and time.time() - guardado.get("actualizado", 0) < CADA:
        return guardado
    lista = fuentes()
    noticias, errores = [], []
    with ThreadPoolExecutor(max_workers=4) as hilos:
        for f, r in zip(lista, hilos.map(lambda f: _seguro(f), lista)):
            if r is None:
                errores.append(f[0])
            else:
                noticias += r
    if not noticias and guardado["noticias"]:              # sin red: conservar lo anterior
        guardado["errores"] = errores
        return guardado
    vistos, unicas = set(), []
    for n in sorted(noticias, key=lambda n: n["fecha"], reverse=True):
        if n["enlace"] not in vistos:
            vistos.add(n["enlace"])
            unicas.append(n)
    datos = {"noticias": unicas[:MAXIMO], "actualizado": int(time.time()), "errores": errores}
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False))
    tmp.replace(CACHE)
    return datos


def _seguro(f):
    try:
        return leer_fuente(f)
    except (OSError, ET.ParseError, ValueError):
        return None


def main(argv):
    if argv[:1] == ["leer"]:
        r = leer()
    elif argv[:1] == ["actualizar"]:
        r = actualizar("--ya" in argv)
    else:
        r = {"error": "Uso: noticias.py leer | actualizar [--ya]"}
    print(json.dumps(r, ensure_ascii=False), flush=True)
    return 1 if "error" in r else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
