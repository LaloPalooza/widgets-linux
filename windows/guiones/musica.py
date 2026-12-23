#!/usr/bin/env python3
"""musica.py en Windows: el de Linux, con el reproductor que va dentro de la interfaz (nucleo/musica.py) en lugar de mpv."""
import subprocess
import sys

import tubo

m = tubo.original("lalo-widgets/musica.py")
m.ytdlp = lambda: "yt-dlp"
m.mpv_orden = lambda *o, respuesta=True: tubo.pide(op="mpv", orden=list(o))
m.mpv_vivo = lambda: True
m.mpv_arrancar = lambda: None
m.pausar_spotify = lambda: tubo.pide(op="orden", cmd=["playerctl", "-p", "spotify", "pause"])
corre = subprocess.run


def run(cmd, **k):
    if cmd and cmd[0] == "yt-dlp":
        cmd = [sys.executable, "-m", "yt_dlp", *cmd[1:]]
    return corre(cmd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), **({"encoding": "utf-8", "errors": "replace"} if k.get("text") else {}), **k)


def actualizar():
    p = run([sys.executable, "-m", "pip", "install", "-q", "-U", "yt-dlp", "yt-dlp-ejs", "ytmusicapi"], capture_output=True, text=True, timeout=300)
    if p.returncode:
        raise m.Error((p.stderr.strip().splitlines() or ["pip falló"])[-1][:200])
    return {"ok": True}


m.subprocess.run = run
m.ORDENES["actualizar"] = actualizar
if __name__ == "__main__":
    sys.exit(m.main(sys.argv[1:]))
