#!/usr/bin/env python3
"""Fondos de pantalla: busca en Wallhaven (solo contenido apto, sin cuenta) y descarga a ~/Imágenes/Wallpapers (carpeta de end-4).

  fondos.py buscar "texto" [página]   una línea JSON: {"resultados": [...], "pagina": n, "ultima": n}
  fondos.py instalar ID               descarga el original: {"ruta": "..."}
  fondos.py locales                   {"locales": [{"ruta", "nombre", "peso"}]}

Aplicar el fondo lo hace la interfaz con el servicio Wallpapers de end-4 (switchwall.sh), así cambian los colores.
"""
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://wallhaven.cc/api/v1"
AGENTE = {"User-Agent": "lalo-widgets-fondos/1.0"}
EXT = (".jpg", ".jpeg", ".png", ".webp")


def carpeta():
    try:
        base = subprocess.run(["xdg-user-dir", "PICTURES"], capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        base = ""
    if not base or base == str(Path.home()):
        base = next((str(Path.home() / d) for d in ("Imágenes", "Pictures") if (Path.home() / d).is_dir()),
                    str(Path.home() / "Imágenes"))
    return Path(base) / "Wallpapers"          # la misma carpeta que usa el selector de end-4


def pedir(url, timeout=20):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENTE), timeout=timeout) as r:
        return r.read()


def buscar(texto, pagina=1):
    q = {"q": texto.strip(), "categories": "110", "purity": "100", "atleast": "1920x1080", "page": max(1, pagina),
         "sorting": "relevance" if texto.strip() else "toplist"}
    d = json.loads(pedir(f"{API}/search?{urllib.parse.urlencode(q)}"))
    resultados = [{"id": w["id"], "miniatura": w["thumbs"]["large"], "res": w["resolution"],
                   "peso": w["file_size"], "colores": w.get("colors", [])} for w in d.get("data", [])]
    meta = d.get("meta") or {}
    return {"resultados": resultados, "pagina": meta.get("current_page", 1), "ultima": meta.get("last_page", 1)}


def instalar(ident):
    if not re.fullmatch(r"[a-z0-9]{4,12}", ident):
        return {"error": "Identificador no válido"}
    info = json.loads(pedir(f"{API}/w/{ident}"))["data"]
    url = info["path"]
    if not url.startswith("https://w.wallhaven.cc/"):
        return {"error": "Dirección inesperada"}
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower()
    if ext not in EXT:
        return {"error": f"Formato no admitido: {ext}"}
    destino = carpeta() / f"wallhaven-{ident}{ext}"
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        parcial = destino.with_name(destino.name + ".part")
        parcial.write_bytes(pedir(url, timeout=120))
        parcial.replace(destino)
    return {"ruta": str(destino)}


def locales():
    c = carpeta()
    archivos = sorted((p for p in c.glob("*") if p.suffix.lower() in EXT), key=lambda p: p.stat().st_mtime, reverse=True) \
        if c.is_dir() else []
    return {"locales": [{"ruta": str(p), "nombre": p.stem, "peso": p.stat().st_size} for p in archivos]}


def main(argv):
    try:
        if argv[:1] == ["buscar"]:
            r = buscar(argv[1] if len(argv) > 1 else "", int(argv[2]) if len(argv) > 2 else 1)
        elif argv[:1] == ["instalar"] and len(argv) == 2:
            r = instalar(argv[1])
        elif argv[:1] == ["locales"]:
            r = locales()
        else:
            r = {"error": "Uso: fondos.py buscar|instalar|locales"}
    except (OSError, ValueError, KeyError, TypeError) as e:
        r = {"error": f"Sin conexión con Wallhaven ({e.__class__.__name__})" if isinstance(e, OSError) else str(e)}
    print(json.dumps(r), flush=True)
    return 1 if "error" in r else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
