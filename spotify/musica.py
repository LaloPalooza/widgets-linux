#!/usr/bin/env python3
"""Reproductor «Música»: busca en Spotify, YouTube Music, YouTube y SoundCloud; detrás pone el video oficial (YouTube).

Spotify suena en su app (oculta, como en el desplegable de la barra; ver spotify.py). YouTube Music, YouTube y
SoundCloud suenan en un mpv sin ventana (socket en $XDG_RUNTIME_DIR/lalo-musica-mpv.sock, con MPRIS si está
mpv-mpris). El video de fondo se busca en YouTube Music (tipo «video oficial») y se reproduce mudo en la app.

Uso (cada orden imprime un JSON):
  buscar TEXTO [todos|spotify|ytmusic|youtube|soundcloud] | reproducir URI | encolar URI | fila | video ARTISTA TITULO [MS]
  mpv pausa|reanudar|siguiente|anterior|detener | actualizar
URIs: spotify:…, ytm:ID, yt:ID, sc:URL.
Dependencias: ytmusicapi y yt-dlp en un entorno propio (VENV, lo crea el instalador; sin sudo) + mpv y deno (pacman).
"""
import concurrent.futures
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import unicodedata
import urllib.parse
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DATOS = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "lalo-widgets/musica"
VENV = DATOS / "venv"
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lalo-widgets/musica"
MODO = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "lalo-widgets/modo"
SOCK = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp") / "lalo-musica-mpv.sock"
FILA = CACHE / "fila.json"
VIDEOS = CACHE / "videos.json"
ORIGENES = ("spotify", "ytmusic", "youtube", "soundcloud")
POR_ORIGEN = 10

# Las bibliotecas del entorno propio (ytmusicapi) se cargan sin activar nada
for sitio in sorted(VENV.glob("lib/python3*/site-packages")):
    sys.path.insert(0, str(sitio))


class Error(Exception):
    pass


def ytdlp():
    propio = VENV / "bin/yt-dlp"
    if propio.exists():
        return str(propio)
    if shutil.which("yt-dlp"):
        return "yt-dlp"
    raise Error("Falta yt-dlp: reinstala el módulo Spotify desde el instalador")


def optimizado():
    try:
        return MODO.read_text().strip() == "optimizado"
    except OSError:
        return False


def plegar(t):
    """minúsculas, sin acentos, sin «(feat. …)» ni signos: para comparar títulos."""
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[\(\[][^\)\]]*[\)\]]", " ", t)
    t = re.sub(r"\b(feat|ft|con|with)\b.*$", " ", t)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def ms_de(texto):
    """«3:38» → 218000"""
    try:
        partes = [int(x) for x in str(texto).split(":")]
    except ValueError:
        return 0
    s = 0
    for p in partes:
        s = s * 60 + p
    return s * 1000


def mejor_miniatura(lista):
    lista = [t for t in (lista or []) if t.get("url")]
    if not lista:
        return ""
    lista.sort(key=lambda t: t.get("width") or 0)
    url = next((t["url"] for t in lista if (t.get("width") or 0) >= 200), lista[-1]["url"])
    # YouTube Music da portadas de 60 px; el mismo enlace sirve en grande cambiando el tamaño pedido
    return re.sub(r"=w\d+-h\d+(-[a-z0-9-]+)?$", "=w544-h544-l90-rj", url) if "googleusercontent" in url else url


# ---------------------------------------------------------------- búsqueda

def yt_music():
    try:
        from ytmusicapi import YTMusic
    except ImportError:
        raise Error("Falta ytmusicapi: reinstala el módulo Spotify desde el instalador") from None
    return YTMusic()                   # en inglés: en otros idiomas falla el análisis de «canciones»


def buscar_spotify(texto):
    sys.path.insert(0, str(AQUI))
    import spotify                      # noqa: E402  (mismo directorio: ~/.config/lalo-widgets)
    try:
        r = spotify.buscar(texto)
    except spotify.Error as e:
        raise Error({"sin_sesion": "Conecta tu cuenta en Ajustes → Spotify"}.get(str(e), str(e))) from None
    return [dict(c, origen="spotify") for c in r["canciones"] if not c.get("local")]


def buscar_ytmusic(texto):
    r = []
    for x in yt_music().search(texto, filter="songs", limit=POR_ORIGEN)[:POR_ORIGEN]:
        if not x.get("videoId"):
            continue
        r.append({"origen": "ytmusic", "uri": "ytm:" + x["videoId"], "titulo": x.get("title", ""),
                  "artista": ", ".join(a["name"] for a in x.get("artists") or []),
                  "album": (x.get("album") or {}).get("name", ""), "imagen": mejor_miniatura(x.get("thumbnails")),
                  "ms": x.get("duration_seconds", 0) * 1000 or ms_de(x.get("duration"))})
    return r


def _ytdlp_busqueda(prefijo, texto):
    p = subprocess.run([ytdlp(), "--flat-playlist", "-j", "--no-warnings", f"{prefijo}{POR_ORIGEN}:{texto}"],
                       capture_output=True, text=True, timeout=40)
    r = []
    for linea in p.stdout.splitlines():
        try:
            r.append(json.loads(linea))
        except ValueError:
            pass
    if not r and p.returncode != 0:
        raise Error((p.stderr.strip().splitlines() or ["yt-dlp falló"])[-1][:200])
    return r


def buscar_youtube(texto):
    r = []
    for x in _ytdlp_busqueda("ytsearch", texto):
        if not x.get("id") or x.get("live_status") == "is_live":
            continue
        r.append({"origen": "youtube", "uri": "yt:" + x["id"], "titulo": x.get("title", ""),
                  "artista": x.get("channel") or x.get("uploader") or "", "album": "",
                  "imagen": f"https://i.ytimg.com/vi/{x['id']}/mqdefault.jpg", "ms": int((x.get("duration") or 0) * 1000)})
    return r


def buscar_soundcloud(texto):
    r = []
    for x in _ytdlp_busqueda("scsearch", texto):
        url = x.get("webpage_url") or x.get("url")
        if not url:
            continue
        ms = int((x.get("duration") or 0) * 1000)
        r.append({"origen": "soundcloud", "uri": "sc:" + url, "titulo": x.get("title", ""),
                  "artista": ", ".join(x.get("artists") or []) or x.get("uploader") or "", "album": "",
                  "imagen": mejor_miniatura(x.get("thumbnails")), "ms": ms,
                  # canciones de disquera: SoundCloud solo deja oír 30 s sin suscripción
                  "avance": 29000 <= ms <= 31000})
    return r


BUSCADORES = {"spotify": buscar_spotify, "ytmusic": buscar_ytmusic, "youtube": buscar_youtube,
              "soundcloud": buscar_soundcloud}


def buscar(texto, origen="todos"):
    texto = texto.strip()
    origenes = ORIGENES if origen == "todos" else (origen,)
    if origen != "todos" and origen not in BUSCADORES:
        raise Error("Origen desconocido: " + origen)
    resultados, errores = {o: [] for o in origenes}, {}
    if not texto:
        return {"resultados": resultados, "errores": errores, "texto": texto}
    with concurrent.futures.ThreadPoolExecutor(len(origenes)) as ex:
        tareas = {ex.submit(BUSCADORES[o], texto): o for o in origenes}
        for t in concurrent.futures.as_completed(tareas):
            o = tareas[t]
            try:
                resultados[o] = t.result()
            except Error as e:
                errores[o] = str(e)
            except Exception as e:      # noqa: BLE001  un origen caído no tumba los demás
                errores[o] = f"{type(e).__name__}: {e}"[:200]
    return {"resultados": resultados, "errores": errores, "texto": texto}


# ---------------------------------------------------------------- mpv (YouTube Music, YouTube, SoundCloud)

def url_de(uri):
    if uri.startswith("ytm:"):
        return "https://music.youtube.com/watch?v=" + uri[4:]
    if uri.startswith("yt:"):
        return "https://www.youtube.com/watch?v=" + uri[3:]
    if uri.startswith("sc:"):
        return uri[3:]
    raise Error("No sé reproducir " + uri)


def mpv_orden(*orden, respuesta=True):
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(3)
    try:
        s.connect(str(SOCK))
        s.sendall((json.dumps({"command": list(orden)}) + "\n").encode())
        if not respuesta:
            return None
        datos = b""
        while True:
            parte = s.recv(65536)
            if not parte:
                break
            datos += parte
            for linea in datos.split(b"\n"):
                try:
                    m = json.loads(linea)
                except ValueError:
                    continue
                if "error" in m and "event" not in m:
                    return m.get("data")
    finally:
        s.close()


def mpv_vivo():
    try:
        mpv_orden("get_property", "idle-active")
        return True
    except OSError:
        return False


def mpv_arrancar():
    if mpv_vivo():
        return
    if not shutil.which("mpv"):
        raise Error("Falta mpv: sudo pacman -S --needed mpv mpv-mpris")
    SOCK.unlink(missing_ok=True)
    orden = ["mpv", "--idle=yes", "--no-video", "--force-window=no", "--no-terminal", "--title=lalo-musica",
             f"--input-ipc-server={SOCK}", "--ytdl-format=bestaudio/best", "--volume=100",
             f"--script-opts=ytdl_hook-ytdl_path={ytdlp()}"]
    for mpris in ("/usr/lib/mpv-mpris/mpris.so", "/usr/lib/mpv/mpris.so", "/etc/mpv/scripts/mpris.so"):
        if Path(mpris).exists():
            orden.append("--script=" + mpris)
            break
    subprocess.Popen(orden, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    for _ in range(50):
        time.sleep(0.1)
        if mpv_vivo():
            return
    raise Error("mpv no arrancó")


def pausar_spotify():
    subprocess.run(["playerctl", "-p", "spotify", "pause"], capture_output=True)


def pausar_mpv():
    if mpv_vivo():
        mpv_orden("set_property", "pause", True)


def guardar_fila(fila, actual=0):
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = FILA.with_suffix(".tmp")
    tmp.write_text(json.dumps({"fila": fila, "actual": actual}, ensure_ascii=False))
    tmp.replace(FILA)


def radio(cancion):
    """Canciones que siguen (radio de YouTube Music a partir de la elegida)."""
    try:
        r = yt_music().get_watch_playlist(cancion["uri"].split(":", 1)[1], limit=25)
    except Exception:                   # noqa: BLE001  sin radio: solo la canción
        return []
    sig = []
    for t in r.get("tracks", [])[1:]:
        if t.get("videoId"):
            sig.append({"origen": "ytmusic", "uri": "ytm:" + t["videoId"], "titulo": t.get("title", ""),
                        "artista": ", ".join(a["name"] for a in t.get("artists") or []),
                        "album": (t.get("album") or {}).get("name", ""),
                        "imagen": mejor_miniatura(t.get("thumbnail") or t.get("thumbnails")),
                        "ms": ms_de(t.get("length"))})
    return sig


def reproducir(uri, datos="{}"):
    """datos: la canción tal como vino de la búsqueda (JSON), para mostrarla en la fila sin volver a pedirla."""
    if uri.startswith("spotify:"):
        pausar_mpv()
        sys.path.insert(0, str(AQUI))
        import spotify                  # noqa: E402
        try:
            return dict(spotify.reproducir(uri), via="spotify")
        except spotify.Error as e:
            raise Error(str(e)) from None
    try:
        cancion = json.loads(datos) or {}
    except ValueError:
        cancion = {}
    cancion = dict({"uri": uri, "titulo": "", "artista": "", "imagen": "", "ms": 0}, **cancion)
    pausar_spotify()
    mpv_arrancar()
    mpv_orden("loadfile", url_de(uri), "replace")
    mpv_orden("set_property", "pause", False)
    fila = [cancion]
    if uri.startswith(("ytm:", "yt:")):
        for c in radio(cancion):
            mpv_orden("loadfile", url_de(c["uri"]), "append")
            fila.append(c)
    guardar_fila(fila, 0)
    return {"ok": True, "via": "mpv", "fila": fila}


def encolar(uri, datos="{}"):
    if uri.startswith("spotify:"):
        sys.path.insert(0, str(AQUI))
        import spotify                  # noqa: E402
        try:
            return spotify.encolar(uri)
        except spotify.Error as e:
            raise Error({"premium": "Encolar en Spotify requiere Premium"}.get(str(e), str(e))) from None
    try:
        cancion = json.loads(datos) or {}
    except ValueError:
        cancion = {}
    if not mpv_vivo():
        return reproducir(uri, datos)
    mpv_orden("loadfile", url_de(uri), "append-play")
    f = fila()
    f["fila"].append(dict({"uri": uri}, **cancion))
    guardar_fila(f["fila"], f["actual"])
    return {"ok": True}


def fila():
    try:
        f = json.loads(FILA.read_text())
    except (OSError, ValueError):
        f = {"fila": [], "actual": 0}
    if mpv_vivo():
        pos = mpv_orden("get_property", "playlist-pos")
        if isinstance(pos, int) and pos >= 0:
            f["actual"] = pos
        f["pausa"] = bool(mpv_orden("get_property", "pause"))
        f["mpv"] = True
    else:
        f["mpv"] = False
    return f


def mpv(accion, n="0"):
    if not mpv_vivo():
        return {"ok": False}
    ordenes = {"pausa": ("set_property", "pause", True), "reanudar": ("set_property", "pause", False),
               "alternar": ("cycle", "pause"), "siguiente": ("playlist-next",), "anterior": ("playlist-prev",),
               "detener": ("stop",), "ir": ("set_property", "playlist-pos", int(n)),
               "volumen": ("set_property", "volume", max(0, min(100, int(n))))}
    if accion not in ordenes:
        raise Error("Acción desconocida: " + accion)
    if accion in ("reanudar", "alternar"):
        pausar_spotify()
    mpv_orden(*ordenes[accion])
    return {"ok": True}


# ---------------------------------------------------------------- video oficial

def _leer_videos():
    try:
        return json.loads(VIDEOS.read_text())
    except (OSError, ValueError):
        return {}


def elegir_video(artista, titulo, ms=0):
    """Busca el video oficial en YouTube Music (tipo OMV = «Official Music Video»)."""
    t, artistas = plegar(titulo), [plegar(a) for a in re.split(r",|&| x |;", artista) if plegar(a)]
    y = yt_music()
    titulo = re.sub(r"\s*[\(\[][^\)\]]*[\)\]]|\s+-\s+.*(remaster|version|versión|en vivo|live).*$", "", titulo,
                    flags=re.I).strip() or titulo
    artista = re.split(r",|&|;| feat\.? | ft\.? ", artista)[0].strip()
    candidatos = []
    for consulta in (f"{artista} {titulo}", f"{artista} {titulo} video oficial"):
        try:
            candidatos += y.search(consulta, filter="videos", limit=10)[:10]
        except Exception:               # noqa: BLE001
            continue
    vistos, mejor, puntos_mejor = set(), None, 0
    for c in candidatos:
        vid = c.get("videoId")
        if not vid or vid in vistos:
            continue
        vistos.add(vid)
        ct = plegar(c.get("title"))
        canal = " ".join(plegar(a.get("name")) for a in c.get("artists") or [])
        if not t or t not in ct:
            continue                    # el título de la canción tiene que estar en el del video
        if artistas and not any(a in canal for a in artistas):
            continue                    # subido por otro (covers, versiones infantiles, fans…)
        puntos = 3
        if c.get("videoType") == "MUSIC_VIDEO_TYPE_OMV":
            puntos += 4
        if re.search(r"official|oficial", (c.get("title") or "").lower()):
            puntos += 1
        if ct == t or any(ct in (f"{a} {t}", f"{t} {a}") for a in artistas):
            puntos += 2
        if re.search(r"lyric|letra|karaoke|cover|live|en vivo|reaccion|reaction|8d|slowed|sped|kids|famil|official audio|audio oficial|instrumental|acoustic|acustic|remix|teaser|trailer|behind|making of", (c.get("title") or "").lower() + " " + ct):
            puntos -= 4
        dur = c.get("duration_seconds") or ms_de(c.get("duration")) // 1000
        if ms and dur and abs(dur - ms / 1000) > 120:
            puntos -= 2
        if puntos > puntos_mejor:
            mejor, puntos_mejor = c, puntos
    if not mejor or puntos_mejor < 5:   # sin uno oficial (o del mismo artista): mejor la portada
        return None
    return {"id": mejor["videoId"], "titulo": mejor.get("title", ""),
            "oficial": mejor.get("videoType") == "MUSIC_VIDEO_TYPE_OMV"}


def flujo(vid):
    """URL directa del video (sin audio) para la app. Caduca en unas horas: se guarda con su vencimiento."""
    alto = 480 if optimizado() else 1080
    formato = (f"bv*[height<={alto}][vcodec^=avc1]/bv*[height<={alto}][vcodec^=vp09]/bv*[height<={alto}]"
               f"/b[height<={alto}]")
    p = subprocess.run([ytdlp(), "-g", "--no-warnings", "-f", formato, "https://www.youtube.com/watch?v=" + vid],
                       capture_output=True, text=True, timeout=60)
    url = next((l for l in p.stdout.splitlines() if l.startswith("http")), "")
    if not url:
        raise Error((p.stderr.strip().splitlines() or ["yt-dlp no dio el video"])[-1][:200])
    try:
        vence = int(urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("expire", ["0"])[0])
    except ValueError:
        vence = 0
    return url, vence or int(time.time()) + 3 * 3600


def video(artista, titulo, ms="0", uri=""):
    clave = plegar(artista) + "|" + plegar(titulo)
    guardados = _leer_videos()
    v = guardados.get(clave)
    if v is None:
        if uri.startswith("yt:"):       # ya es un video de YouTube: se usa ese mismo (va sincronizado)
            v = {"id": uri[3:], "titulo": titulo, "oficial": False}
        else:
            v = elegir_video(artista, titulo, int(ms or 0)) or {"id": ""}
        v["fecha"] = int(time.time())
    if not v.get("id"):
        if time.time() - v.get("fecha", 0) > 7 * 86400:     # «sin video» se vuelve a buscar cada semana
            guardados.pop(clave, None)
        return {"id": "", "url": "", "clave": clave}
    error = ""
    if v.get("vence", 0) - 600 < time.time() or v.get("alto") != (480 if optimizado() else 1080):
        try:
            v["url"], v["vence"] = flujo(v["id"])
            v["alto"] = 480 if optimizado() else 1080
        except Error as e:              # se guarda cuál es el video aunque YouTube no lo dé ahora
            v["url"], v["vence"], error = "", 0, str(e)
    guardados[clave] = v
    if len(guardados) > 500:            # la caché no crece sin fin: se quedan los 500 más recientes
        guardados = dict(sorted(guardados.items(), key=lambda kv: kv[1].get("fecha", 0))[-500:])
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = VIDEOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(guardados, ensure_ascii=False))
    tmp.replace(VIDEOS)
    r = {"id": v["id"], "url": v["url"], "titulo": v.get("titulo", ""), "oficial": v.get("oficial", False),
         "clave": clave}
    return dict(r, error=error) if error else r


def actualizar():
    """yt-dlp y ytmusicapi cambian seguido (YouTube cambia cosas): se actualizan en su entorno, sin sudo."""
    pip = VENV / "bin/pip"
    if not pip.exists():
        raise Error("No hay entorno propio: reinstala el módulo Spotify")
    p = subprocess.run([str(pip), "install", "-q", "-U", "yt-dlp[default]", "ytmusicapi"],
                       capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        raise Error((p.stderr.strip().splitlines() or ["pip falló"])[-1][:200])
    return {"ok": True}


ORDENES = {"buscar": buscar, "reproducir": reproducir, "encolar": encolar, "fila": fila, "mpv": mpv,
           "video": video, "actualizar": actualizar}


def main(argv):
    if not argv or argv[0] not in ORDENES:
        print(__doc__)
        return 2
    try:
        r = ORDENES[argv[0]](*argv[1:])
    except TypeError as e:
        r = {"error": f"Datos incompletos para «{argv[0]}»: {e}"}
    except Error as e:
        r = {"error": str(e)}
    except Exception as e:              # noqa: BLE001  nunca salir sin JSON
        r = {"error": f"Error en musica.py ({argv[0]}): {type(e).__name__}: {e}"[:300]}
    print(json.dumps(dict(r, orden=argv[0]), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
