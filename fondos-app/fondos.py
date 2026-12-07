#!/usr/bin/env python3
"""Motor de la app Fondos (fondos animados). Solo lee y descarga; no toca la configuración.

  fondos.py buscar FUENTE "texto" [página]   {"resultados": [...], "pagina": n, "hay_mas": bool}
       FUENTE: motionbgs (videos 1080p; anime, juegos, paisajes) | commons (Wikimedia Commons, licencias libres)
  fondos.py instalar ID                      descarga el video: {"ruta": "..."}
  fondos.py locales                          {"locales": [{"ruta", "nombre", "peso"}]}
  fondos.py vigilar                          una línea JSON por cambio: {"PANTALLA": fracción tapada por ventanas}
       (Hyprland por su socket de eventos; sway con swaymsg, solo para pruebas). Sin ninguno, termina.

Cada resultado: {"id", "titulo", "miniatura", "previa" (video corto o ""), "fuente", "info"}.
Los videos se guardan en ~/Vídeos/Fondos animados (carpeta de videos de XDG).
"""
import html
import json
import os
import re
import socket
import threading
import time
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

AGENTE = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) lalo-widgets-fondos/2.0"}
VIDEO = (".mp4", ".webm", ".mkv", ".mov", ".ogv")
MB = "https://motionbgs.com"
WC = "https://commons.wikimedia.org/w/api.php"


def carpeta():
    try:
        base = subprocess.run(["xdg-user-dir", "VIDEOS"], capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        base = ""
    if not base or base == str(Path.home()):
        base = next((str(Path.home() / d) for d in ("Vídeos", "Videos") if (Path.home() / d).is_dir()),
                    str(Path.home() / "Vídeos"))
    return Path(base) / "Fondos animados"


def pedir(url, timeout=25):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENTE), timeout=timeout) as r:
        return r.read()


# ---------------------------------------------------------------- MotionBGs
def buscar_motionbgs(texto, pagina):
    texto = texto.strip()
    if texto:
        url = f"{MB}/search?q={urllib.parse.quote(texto)}"        # una sola página de resultados
    else:
        url = f"{MB}/" if pagina <= 1 else f"{MB}/{pagina}/"
    t = pedir(url).decode("utf-8", "ignore")
    resultados = []
    enlaces = list(re.finditer(r'<a title="([^"]+?)(?: live wallpaper)?" href=/([a-z0-9-]+)>', t))
    for k, m in enumerate(enlaces):                  # cada tarjeta va desde su enlace hasta el siguiente
        bloque = t[m.end():enlaces[k + 1].start() if k + 1 < len(enlaces) else len(t)]
        img = re.search(r"/i/c/(?:546x308|364x205)/media/(\d+)/([^ >\"]+?\.(?:jpg|png))", bloque)
        if not img:
            continue
        ident, slug = img.group(1), m.group(2)
        resultados.append({"id": f"mb-{ident}-{slug}", "titulo": html.unescape(m.group(1)),
                           "miniatura": f"{MB}/i/c/546x308/media/{ident}/{img.group(2)}",
                           "previa": f"{MB}/media/{ident}/{slug}.960x540.mp4",
                           "fuente": "MotionBGs", "info": "Video 1920x1080 · uso personal"})
    return {"resultados": resultados, "pagina": pagina, "hay_mas": not texto and bool(resultados)}


def url_motionbgs(ident):
    m = re.fullmatch(r"mb-(\d+)-([a-z0-9-]+)", ident)
    if not m:
        raise ValueError("Identificador no válido")
    return f"{MB}/dl/hd/{m.group(1)}/", ".mp4"


# ---------------------------------------------------------------- Wikimedia Commons
def consulta_commons(params):
    base = {"action": "query", "format": "json", "prop": "videoinfo",
            "viprop": "url|size|mime|dimensions|derivatives|extmetadata", "viurlwidth": "546"}
    return json.loads(pedir(f"{WC}?{urllib.parse.urlencode(base | params)}"))


def mejor_derivado(v):
    """El webm transcodificado más grande hasta 1080p; si no hay, el original."""
    mejores = []
    for d in v.get("derivatives", []):
        m = re.match(r"(\d+)p\.vp9\.webm$", d.get("transcodekey", ""))
        if m and int(m.group(1)) <= 1080:
            mejores.append((int(m.group(1)), d["src"]))
    return max(mejores)[1] if mejores else v["url"]


def buscar_commons(texto, pagina):
    consulta = f"filetype:video {texto.strip() or 'timelapse'}"
    d = consulta_commons({"generator": "search", "gsrnamespace": "6", "gsrsearch": consulta,
                          "gsrlimit": "30", "gsroffset": str((pagina - 1) * 30)})
    resultados = []
    for p in sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0)):
        v = (p.get("videoinfo") or [{}])[0]
        if v.get("width", 0) < 1280 or v.get("width", 0) <= v.get("height", 0) or not v.get("thumburl"):
            continue                                      # solo horizontales y al menos 720p
        previa = next((x["src"] for x in v.get("derivatives", []) if x.get("transcodekey") == "480p.vp9.webm"), "")
        licencia = ((v.get("extmetadata") or {}).get("LicenseShortName") or {}).get("value", "licencia libre")
        resultados.append({"id": "wc-" + p["title"].removeprefix("File:"), "titulo": p["title"].removeprefix("File:"),
                           "miniatura": v["thumburl"], "previa": previa, "fuente": "Wikimedia Commons",
                           "info": f"Video {v['width']}x{v['height']} · {licencia}"})
    return {"resultados": resultados, "pagina": pagina, "hay_mas": "continue" in d}


def url_commons(ident):
    titulo = "File:" + ident.removeprefix("wc-")
    d = consulta_commons({"titles": titulo})
    v = next(iter(d["query"]["pages"].values()))["videoinfo"][0]
    url = mejor_derivado(v)
    if not url.startswith("https://upload.wikimedia.org/"):
        raise ValueError("Dirección inesperada")
    return url, Path(urllib.parse.urlparse(url).path).suffix.lower() or ".webm"


# ---------------------------------------------------------------- comandos
def buscar(fuente, texto, pagina):
    if fuente == "motionbgs":
        return buscar_motionbgs(texto, pagina)
    if fuente == "commons":
        return buscar_commons(texto, pagina)
    raise ValueError(f"Fuente desconocida: {fuente}")


def nombre_archivo(ident, ext):
    limpio = re.sub(r"[^A-Za-z0-9._-]+", "-", ident).strip("-.")[:120]
    return limpio + (ext if ext in VIDEO else ".webm")


def instalar(ident):
    url, ext = url_motionbgs(ident) if ident.startswith("mb-") else url_commons(ident) if ident.startswith("wc-") \
        else (None, None)
    if not url:
        return {"error": "Identificador no válido"}
    destino = carpeta() / nombre_archivo(ident.removesuffix(ext), ext)
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        parcial = destino.with_name(destino.name + ".part")
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENTE), timeout=60) as r, open(parcial, "wb") as f:
            while bloque := r.read(1 << 20):
                f.write(bloque)
        parcial.replace(destino)
    return {"ruta": str(destino)}


def locales():
    c = carpeta()
    archivos = sorted((p for p in c.glob("*") if p.suffix.lower() in VIDEO), key=lambda p: p.stat().st_mtime,
                      reverse=True) if c.is_dir() else []
    return {"locales": [{"ruta": str(p), "nombre": p.stem, "peso": p.stat().st_size} for p in archivos],
            "carpeta": str(c)}


# ---------------------------------------------------------------- ¿cuánto del escritorio se ve?
REJILLA = 48                                          # muestras por lado para medir lo tapado


def tapado(pantalla, ventanas):
    """Fracción de la pantalla (x, y, an, al) cubierta por la unión de los rectángulos de ventanas."""
    x0, y0, an, al = pantalla
    if an <= 0 or al <= 0:
        return 0.0
    n = 0
    for i in range(REJILLA):
        px = x0 + (i + 0.5) * an / REJILLA
        for j in range(REJILLA):
            py = y0 + (j + 0.5) * al / REJILLA
            n += any(vx <= px < vx + va and vy <= py < vy + vl for vx, vy, va, vl in ventanas)
    return round(n / REJILLA ** 2, 2)


def json_de(cmd):
    return json.loads(subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout or "null")


def medir_hyprland():
    r = {}
    clientes = json_de(["hyprctl", "-j", "clients"]) or []
    for m in json_de(["hyprctl", "-j", "monitors"]) or []:
        esc = m.get("scale") or 1
        an, al = m["width"] / esc, m["height"] / esc
        if m.get("transform", 0) % 2:
            an, al = al, an
        visibles = {m["activeWorkspace"]["id"], (m.get("specialWorkspace") or {}).get("id")}
        ventanas = [(*c["at"], *c["size"]) for c in clientes
                    if c.get("mapped", True) and not c.get("hidden") and
                    (c["workspace"]["id"] in visibles or (c.get("pinned") and c.get("monitor") == m["id"]))]
        r[m["name"]] = tapado((m["x"], m["y"], an, al), ventanas)
    return r


def medir_sway():
    r = {}

    def vistas(nodo):
        for h in nodo.get("nodes", []) + nodo.get("floating_nodes", []):
            if h.get("pid") and h.get("visible"):
                yield h["rect"]
            yield from vistas(h)
    for salida in (json_de(["swaymsg", "-t", "get_tree"]) or {}).get("nodes", []):
        if salida.get("name", "").startswith("__"):
            continue
        q = salida["rect"]
        r[salida["name"]] = tapado((q["x"], q["y"], q["width"], q["height"]),
                                   [(v["x"], v["y"], v["width"], v["height"]) for v in vistas(salida)])
    return r


def eventos_hyprland():
    ruta = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "hypr", os.environ["HYPRLAND_INSTANCE_SIGNATURE"],
                ".socket2.sock")
    s = socket.socket(socket.AF_UNIX)
    s.connect(str(ruta))
    for linea in s.makefile("r", errors="ignore"):
        yield linea


def eventos_sway():
    p = subprocess.Popen(["swaymsg", "-m", "-t", "subscribe", '["window","workspace","output"]'],
                         stdout=subprocess.PIPE, text=True)
    yield from p.stdout


def vigilar():
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        medir, eventos = medir_hyprland, eventos_hyprland
    elif os.environ.get("SWAYSOCK"):
        medir, eventos = medir_sway, eventos_sway
    else:
        return 0
    pendiente = threading.Event()
    escribir = threading.Lock()

    def avisar(dato):
        with escribir:
            print(json.dumps(dato), flush=True)

    def escuchar():
        try:
            for linea in eventos():
                # El fondo de end-4 está en la misma capa (Bottom): si se crea después que el nuestro, lo tapa
                # (al iniciar sesión, al reiniciar end-4 o al reconectar la pantalla). Hay que volver a montarlo.
                if linea.startswith("openlayer>>quickshell:background"):
                    avisar("encima")
                pendiente.set()
        finally:
            os._exit(0)                               # sin compositor no hay nada que vigilar
    threading.Thread(target=escuchar, daemon=True).start()
    ultimo = None
    while True:
        try:
            actual = medir()
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            actual = ultimo
        if actual != ultimo:
            avisar(actual)
            ultimo = actual
        pendiente.wait(30)                            # además de los eventos, una medida cada 30 s
        time.sleep(0.25)                              # agrupar ráfagas de eventos (animaciones, arrastres)
        pendiente.clear()


def main(argv):
    if argv[:1] == ["vigilar"]:
        return vigilar()
    try:
        if argv[:1] == ["buscar"] and len(argv) >= 2:
            r = buscar(argv[1], argv[2] if len(argv) > 2 else "", int(argv[3]) if len(argv) > 3 else 1)
        elif argv[:1] == ["instalar"] and len(argv) == 2:
            r = instalar(argv[1])
        elif argv[:1] == ["locales"]:
            r = locales()
        else:
            r = {"error": "Uso: fondos.py buscar FUENTE texto [página] | instalar ID | locales"}
    except OSError as e:
        r = {"error": f"Sin conexión ({e.__class__.__name__})"}
    except (ValueError, KeyError, TypeError, StopIteration) as e:
        r = {"error": str(e) or e.__class__.__name__}
    print(json.dumps(r), flush=True)
    return 1 if "error" in r else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
