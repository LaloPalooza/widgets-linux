#!/usr/bin/env python3
"""Actualizador de Lalo: actualiza el sistema cada 15 días sin romper la interfaz.

Corre como root desde systemd (lalo-actualizador@MODO.service):
  auto     → lo lanza el temporizador cada día; solo actúa si ya pasaron los días y hay cargador.
  revisar  → revisa sin cambiar nada (botón «Revisar» de la barra).
  ahora    → revisa y, si no hay conflicto, actualiza (botón «Actualizar» de la barra).

Pasos: noticias de Arch → lista de actualizaciones (en una base de datos aparte, sin tocar la real) →
prueba en seco de pacman → una IA pequeña local (Ollama) lee noticias y lista y dice si hay conflicto →
punto de restauración (snapper, si existe) → pacman -Syu dejando fijas las piezas de la interfaz.
La IA solo puede frenar la actualización, nunca saltarse una regla. Si la IA no responde, deciden las reglas.
El estado queda en /var/lib/lalo-actualizador/estado.json (la barra lo lee).
"""
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

DIR = Path(os.environ.get("LALO_ACT_DIR", "/var/lib/lalo-actualizador"))
ESTADO = DIR / "estado.json"
REGISTRO = Path(os.environ.get("LALO_ACT_LOG", "/var/log/lalo-actualizador.log"))
AJUSTES = Path(os.environ.get("LALO_ACT_AJUSTES", "/etc/lalo-actualizador.json"))
PACMAN = os.environ.get("LALO_ACT_PACMAN", "pacman")
DEFECTO = {
    "dias": 15,
    "solo_con_cargador": True,
    "modelo": "qwen2.5:1.5b",
    "ollama": "http://127.0.0.1:11434",
    "noticias": ["https://archlinux.org/feeds/news/"],
}
# Piezas de la interfaz: quedan fijas (se actualizan con el instalador cuando la colección esté probada con ellas)
FIJOS = re.compile(r"^(hypr.*|aquamarine|xdg-desktop-portal-hyprland|quickshell.*|illogical-impulse-.*)$")
# Un Qt nuevo obliga a recompilar Quickshell: no se actualiza a medias, se avisa
QT = {"qt6-base", "qt6-declarative"}
CLAVES = re.compile(r"manual intervention|intervención manual|requires? (manual|user)|before upgrading|"
                    r"--overwrite|must be (removed|replaced)|will (break|fail)", re.I)


def ahora():
    return dt.datetime.now().astimezone()


def log(texto):
    linea = f"{ahora():%Y-%m-%d %H:%M} {texto}"
    print(linea, flush=True)
    try:
        with REGISTRO.open("a") as f:
            f.write(linea + "\n")
    except OSError:
        pass


def ajustes():
    a = dict(DEFECTO)
    try:
        a.update(json.loads(AJUSTES.read_text()))
    except (OSError, ValueError):
        pass
    return a


def leer_estado():
    try:
        return json.loads(ESTADO.read_text())
    except (OSError, ValueError):
        return {}


def guardar(datos, **cambios):
    datos.update(cambios)
    DIR.mkdir(parents=True, exist_ok=True)
    tmp = ESTADO.with_suffix(".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=1))
    os.chmod(tmp, 0o644)
    tmp.replace(ESTADO)


def fecha(texto):
    try:
        return dt.datetime.fromisoformat(texto)
    except (TypeError, ValueError):
        return None


def con_cargador():
    fuentes = list(Path("/sys/class/power_supply").glob("*"))
    redes = [p for p in fuentes if (p / "type").exists() and (p / "type").read_text().strip() == "Mains"]
    if not redes:
        return True                      # escritorio o sin información: no hay batería que cuidar
    return any((p / "online").read_text().strip() == "1" for p in redes if (p / "online").exists())


def pac(*args, **kw):
    return subprocess.run([PACMAN, *args], capture_output=True, text=True, **kw)


# ---------- Revisión (sin tocar el sistema) ----------

def base_temporal():
    """Copia de las bases de datos de pacman sincronizadas aparte (como checkupdates): la real no cambia."""
    tmp = Path(tempfile.mkdtemp(prefix="lalo-act-"))
    local = Path(os.environ.get("LALO_ACT_DBPATH", "/var/lib/pacman"))
    (tmp / "local").symlink_to(local / "local")
    if (local / "sync").is_dir():
        shutil.copytree(local / "sync", tmp / "sync")
    (tmp / "sync").mkdir(exist_ok=True)
    os.chmod(tmp, 0o755)
    try:                                 # pacman 7 descarga como el usuario «alpm»
        shutil.chown(tmp / "sync", "alpm", "alpm")
    except (LookupError, PermissionError):
        pass
    r = pac("-Sy", "--dbpath", str(tmp), "--logfile", "/dev/null")
    if r.returncode:
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError("no pude descargar la lista de paquetes (¿sin internet?): " + (r.stderr.strip()[-200:]))
    return tmp


def pendientes(db, ignorar=()):
    """[(nombre, versión instalada, versión nueva)] y el error de pacman si la prueba en seco falla."""
    args = ["-Su", "--print", "--print-format", "%n %v", "--dbpath", str(db), "--logfile", "/dev/null", "--noconfirm"]
    if ignorar:
        args += ["--ignore", ",".join(ignorar)]
    r = pac(*args)
    instalados = dict(l.split(" ", 1) for l in pac("-Q").stdout.splitlines() if " " in l)
    lista = []
    for linea in r.stdout.splitlines():
        partes = linea.split()
        if len(partes) == 2 and not linea.startswith(("::", "warning", "error")):
            lista.append((partes[0], instalados.get(partes[0], ""), partes[1]))
    error = "" if r.returncode == 0 else (r.stderr.strip() or r.stdout.strip())[-400:]
    return lista, error


def noticias(fuentes, desde):
    """Noticias publicadas desde la última actualización. Lanza error si ninguna fuente responde."""
    items, fallos = [], 0
    for url in fuentes:
        try:
            if url.startswith(("/", "file:")):
                datos = Path(url.removeprefix("file://")).read_bytes()
            else:
                pedido = urllib.request.Request(url, headers={"User-Agent": "lalo-actualizador"})
                datos = urllib.request.urlopen(pedido, timeout=20).read()
            for it in ET.fromstring(datos).iter("item"):
                cuando = dt.datetime.strptime(it.findtext("pubDate", "").strip(), "%a, %d %b %Y %H:%M:%S %z")
                if cuando >= desde:
                    texto = re.sub(r"<[^>]+>", " ", it.findtext("description", ""))
                    items.append({"titulo": it.findtext("title", "").strip(), "fecha": cuando.isoformat(),
                                  "url": it.findtext("link", "").strip(), "texto": re.sub(r"\s+", " ", texto)[:1500]})
        except (OSError, ValueError, ET.ParseError) as e:
            fallos += 1
            log(f"noticias: {url}: {e}")
    if fallos == len(fuentes):
        raise RuntimeError("no pude leer las noticias de Arch")
    return items


def preguntar_ia(cfg, avisos, lista, error_prueba):
    """IA local (Ollama). Devuelve {"conflicto": bool, "motivo": str} o None si no está disponible."""
    if not shutil.which("ollama") and "LALO_ACT_OLLAMA" not in os.environ:
        return None
    url = os.environ.get("LALO_ACT_OLLAMA", cfg["ollama"])
    encendi = False
    if "LALO_ACT_OLLAMA" not in os.environ and subprocess.run(["systemctl", "is-active", "--quiet", "ollama"]).returncode:
        encendi = subprocess.run(["systemctl", "start", "ollama"]).returncode == 0
    try:
        resumen = "\n".join(f"- {n}: {a} -> {b}" for n, a, b in lista[:150]) or "(ninguno)"
        textos = "\n\n".join(f"### {n['titulo']} ({n['fecha'][:10]})\n{n['texto']}" for n in avisos) or "(sin noticias nuevas)"
        prompt = (
            "Eres un revisor de actualizaciones de Arch Linux. Responde SOLO con JSON: "
            '{"conflicto": true|false, "motivo": "frase corta en español"}.\n'
            "Marca conflicto=true si alguna noticia pide intervención manual que afecte a paquetes de la lista, "
            "si la prueba de pacman dio error, o si un paquete importante cambia de forma peligrosa "
            "(reemplazos, cambios de versión mayor de linux, glibc, systemd, mesa o pipewire con aviso en las noticias). "
            "Si no hay nada de eso, conflicto=false.\n\n"
            f"Noticias desde la última actualización:\n{textos}\n\n"
            f"Paquetes a actualizar:\n{resumen}\n\n"
            f"Prueba en seco de pacman: {error_prueba or 'sin errores'}\n")
        cuerpo = json.dumps({"model": cfg["modelo"], "prompt": prompt, "format": "json", "stream": False,
                             "options": {"temperature": 0, "num_ctx": 4096}}).encode()
        pedido = urllib.request.Request(url + "/api/generate", data=cuerpo, headers={"Content-Type": "application/json"})
        for intento in range(10):        # Ollama tarda unos segundos en abrir el puerto al encenderse
            try:
                respuesta = json.loads(urllib.request.urlopen(pedido, timeout=300).read())
                break
            except urllib.error.URLError as e:
                if intento == 9 or "refused" not in str(e):
                    raise
                time.sleep(2)
        veredicto = json.loads(respuesta.get("response", "{}"))
        return {"conflicto": bool(veredicto.get("conflicto")), "motivo": str(veredicto.get("motivo", ""))[:300],
                "modelo": cfg["modelo"]}
    except (OSError, ValueError) as e:
        log(f"IA no disponible: {e}")
        return None
    finally:
        if encendi:
            subprocess.run(["systemctl", "stop", "ollama"])


def revisar(cfg, estado):
    """Devuelve (lista, retenidos, motivos, ia, avisos). No cambia nada del sistema."""
    ultima = fecha(estado.get("ultima")) or ahora() - dt.timedelta(days=30)
    db = base_temporal()
    try:
        todo, _ = pendientes(db)
        fijos = sorted(n for n, _, _ in todo if FIJOS.match(n))
        lista, error = pendientes(db, fijos)
    finally:
        shutil.rmtree(db, ignore_errors=True)
    motivos = []
    if QT & {n for n, _, _ in todo}:
        motivos.append("Llegó un Qt nuevo: la barra (Quickshell) necesita recompilarse. Lo hace Lalo con el instalador.")
    if error:
        motivos.append("pacman no puede actualizar sin ayuda: " + error.splitlines()[-1])
    avisos = noticias(cfg["noticias"], ultima - dt.timedelta(days=2))
    for n in avisos:
        if CLAVES.search(n["titulo"] + " " + n["texto"]):
            motivos.append(f"Noticia de Arch con pasos a mano: «{n['titulo']}»")
    ia = preguntar_ia(cfg, avisos, lista, error) if lista else None
    return lista, fijos, motivos, ia, avisos


# ---------- Actualización ----------

def instantanea():
    if not shutil.which("snapper"):
        return None
    r = subprocess.run(["snapper", "-c", "root", "create", "--description", "lalo-actualizador (antes)",
                        "--cleanup-algorithm", "number", "--print-number"], capture_output=True, text=True)
    return int(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip().isdigit() else None


def actualizar(fijos):
    args = ["-Syu", "--noconfirm"]
    if fijos:
        args += ["--ignore", ",".join(fijos)]
    r = pac(*args)
    salida = r.stdout + r.stderr
    with REGISTRO.open("a") as f:
        f.write(salida)
    pacnew = re.findall(r"installed as (\S+\.pacnew)", salida)
    return r.returncode == 0, pacnew, (r.stderr.strip() or r.stdout.strip())[-400:]


def principal(modo):
    cfg = ajustes()
    estado = leer_estado()
    ultima = fecha(estado.get("ultima"))
    if modo == "auto":
        if ultima and ahora() - ultima < dt.timedelta(days=cfg["dias"]):
            return 0
        if cfg["solo_con_cargador"] and not con_cargador():
            log("auto: sin cargador, se intenta mañana")
            return 0
    if Path("/var/lib/pacman/db.lck").exists() and PACMAN == "pacman":
        guardar(estado, estado="atencion", mensaje="pacman está ocupado (otra instalación en curso). Se reintenta luego.",
                revision=ahora().isoformat())
        return 0
    previo = estado.get("estado", "")
    guardar(estado, estado="revisando", mensaje="Revisando actualizaciones…")
    log(f"--- {modo}: revisando")
    try:
        lista, fijos, motivos, ia, avisos = revisar(cfg, estado)
    except RuntimeError as e:
        log(f"revisión: {e}")
        guardar(estado, estado="error" if modo != "auto" else previo or "error", mensaje=str(e),
                revision=ahora().isoformat())
        return 1
    conflicto = bool(motivos) or bool(ia and ia["conflicto"])
    proxima = (ultima or ahora()) + dt.timedelta(days=cfg["dias"])
    guardar(estado, revision=ahora().isoformat(), proxima=proxima.isoformat(),
            pendientes=[{"n": n, "de": a, "a": b} for n, a, b in lista], retenidos=fijos, reglas=motivos, ia=ia,
            noticias=[{k: n[k] for k in ("titulo", "fecha", "url")} for n in avisos])
    log(f"{len(lista)} paquetes, {len(fijos)} fijos, reglas={motivos}, ia={ia}")
    if not lista:
        guardar(estado, estado="al_dia", mensaje="Todo está al día.", ultima=ahora().isoformat(),
                proxima=(ahora() + dt.timedelta(days=cfg["dias"])).isoformat())
        return 0
    if conflicto:
        motivo = motivos[0] if motivos else f"La IA encontró un posible conflicto: {ia['motivo']}"
        guardar(estado, estado="atencion", mensaje=motivo)
        log("no se actualiza: " + motivo)
        return 0
    if modo == "revisar":
        guardar(estado, estado="pendiente", mensaje=f"{len(lista)} actualizaciones listas, sin conflictos.")
        return 0
    guardar(estado, estado="actualizando", mensaje=f"Actualizando {len(lista)} paquetes…")
    numero = instantanea()
    log(f"punto de restauración: {numero}")
    bien, pacnew, error = actualizar(fijos)
    if not bien:
        guardar(estado, estado="error", instantanea=numero,
                mensaje="pacman falló; no se cambió nada o se puede volver al punto de restauración. " + error.splitlines()[-1])
        log("pacman falló: " + error)
        return 1
    kernel = any(n.startswith("linux") and not n.startswith("linux-firmware") for n, _, _ in lista)
    guardar(estado, estado="al_dia", ultima=ahora().isoformat(), instantanea=numero, pacnew=pacnew, pendientes=[],
            proxima=(ahora() + dt.timedelta(days=cfg["dias"])).isoformat(), reiniciar=kernel,
            mensaje=f"{len(lista)} paquetes actualizados." + (" Reinicia cuando puedas (kernel nuevo)." if kernel else ""))
    log("actualizado")
    return 0


def main():
    modo = sys.argv[1] if len(sys.argv) > 1 else "revisar"
    if modo not in ("auto", "revisar", "ahora"):
        print(__doc__)
        return 2
    os.umask(0o022)
    DIR.mkdir(parents=True, exist_ok=True)
    with open(DIR / "candado", "w") as candado:
        try:
            fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("ya hay una revisión en curso")
            return 0
        try:
            return principal(modo)
        except Exception as e:      # el estado nunca se queda en «revisando»
            guardar(leer_estado(), estado="error", mensaje=f"Error inesperado: {e}")
            raise


if __name__ == "__main__":
    sys.exit(main())
