#!/usr/bin/env python3
"""Mascota (ajolote): entiende frases, guarda pendientes, recordatorios y hábitos, y ordena una carpeta.

Datos en ~/.local/share/lalo-widgets/mascota/datos.json (la mascota los lee con FileView).
Uso:
  mascota.py decir TEXTO                    entiende la frase y la aplica (imprime JSON con la respuesta)
  mascota.py entender TEXTO                 solo dice qué entendió, sin guardar (pruebas)
  mascota.py hecho ID | borrar ID           pendiente o recordatorio
  mascota.py disparar ID                    avisa un recordatorio vencido (notificación) y lo reprograma o lo cierra
  mascota.py habito-nuevo NOMBRE META [HH:MM] | habito-sumar ID [+1|-1] | habito-borrar ID
  mascota.py habito-avisar ID               recordatorio del hábito (notificación)
  mascota.py foco MINUTOS [ETIQUETA] | foco-pausa | foco-seguir | foco-cortar | foco-fin
  mascota.py vida …                         cuidados, casita, juegos, voz y enlace con el celular (ver mascota_vida.py)
  mascota.py orden-ver [CARPETA] | orden-hacer [CARPETA] [NOMBRE] | orden-deshacer
Nunca borra archivos: ordenar solo mueve, y deshacer los regresa.
"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import mascota_vida

DATOS_DIR = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "lalo-widgets/mascota"
DATOS = DATOS_DIR / "datos.json"
ORDEN_LOG = DATOS_DIR / "orden-ultimo.json"
LUNA = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / "lalo-luna.sock"

NUMEROS = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
           "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15, "veinte": 20,
           "media": 30, "treinta": 30, "cuarenta": 40, "cuarenta y cinco": 45, "sesenta": 60}
DIAS = {"lunes": 0, "martes": 1, "miercoles": 2, "jueves": 3, "viernes": 4, "sabado": 5, "domingo": 6}


# ---------- datos ----------
def leer():
    try:
        d = json.loads(DATOS.read_text())
    except (OSError, ValueError):
        d = {}
    for k in ("pendientes", "recordatorios", "habitos"):
        d.setdefault(k, [])
    d.setdefault("foco", None)
    d.setdefault("contador", 0)
    return d


def guardar(d):
    DATOS_DIR.mkdir(parents=True, exist_ok=True)
    tmp = DATOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    tmp.replace(DATOS)          # de un jalón: la mascota nunca lee un archivo a medias


def nuevo_id(d, prefijo):
    d["contador"] = d.get("contador", 0) + 1
    return f"{prefijo}{d['contador']}"


def hoy():
    return datetime.now().strftime("%Y-%m-%d")


def avisar(titulo, texto, urgente=False):
    cmd = ["notify-send", "-a", "Ajolote", "-i", "face-smile"]
    if urgente:
        cmd += ["-u", "critical"]
    try:
        subprocess.run(cmd + [titulo, texto], timeout=5, capture_output=True)
    except (OSError, subprocess.SubprocessError):
        pass


def salida(obj):
    print(json.dumps(obj, ensure_ascii=False))


# ---------- entender frases ----------
def plano(t):
    t = unicodedata.normalize("NFD", t.lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn").strip()


def numero(txt):
    txt = txt.strip()
    if txt.isdigit():
        return int(txt)
    return NUMEROS.get(txt)


NUM = r"(\d+|un|una|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|quince|veinte|media|treinta|cuarenta y cinco|cuarenta|sesenta)"


def hora_de(t):
    """'a las 9', 'a las 9:30', 'a las 6 pm', 'a las 7 de la noche', 'al mediodia' → (h, m) o None."""
    if re.search(r"\b(al )?medio ?dia\b", t):
        return 12, 0
    if re.search(r"\bmedia ?noche\b", t):
        return 0, 0
    m = re.search(r"\b(?:a las?|alas|tipo|como a las)\s+(\d{1,2}|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce)"
                  r"(?:[:.](\d{2})| y (media|cuarto))?\s*(am|a\.m\.|pm|p\.m\.|de la manana|de la tarde|de la noche|hrs|horas|h)?\b", t)
    if not m:
        return None
    h = numero(m.group(1))
    mi = int(m.group(2)) if m.group(2) else (30 if m.group(3) == "media" else 15 if m.group(3) == "cuarto" else 0)
    suf = m.group(4) or ""
    if suf.startswith("p") or "tarde" in suf or "noche" in suf:
        if h < 12:
            h += 12
    elif (suf.startswith("a") or "manana" in suf) and h == 12:
        h = 0
    elif not suf and 1 <= h <= 6:          # "a las 6" sin más: casi siempre es de la tarde
        h += 12
    return h % 24, mi


def cuando_de(t, ahora):
    """Devuelve (datetime, repetir, texto_sin_tiempo) o (None, None, t)."""
    repetir = None
    resto = t
    m = re.search(rf"\ben {NUM} (minutos?|mins?|horas?|hrs?|segundos?)\b", t)
    if m:
        n = numero(m.group(1)) or 0
        u = m.group(2)
        delta = timedelta(hours=n) if u.startswith("h") else timedelta(seconds=n) if u.startswith("s") else timedelta(minutes=n)
        return ahora + delta, None, t.replace(m.group(0), " ")
    m = re.search(r"\ben (?:una )?(media hora|hora y media|una hora)\b", t)
    if m:
        minutos = {"media hora": 30, "hora y media": 90, "una hora": 60}[m.group(1)]
        return ahora + timedelta(minutes=minutos), None, t.replace(m.group(0), " ")

    if re.search(r"\b(todos los dias|diario|cada dia|diariamente)\b", t):
        repetir = "diario"
        resto = re.sub(r"\b(todos los dias|diario|cada dia|diariamente)\b", " ", resto)
    dia = ahora.date()
    explicito = False
    if re.search(r"\bpasado manana\b", t):
        dia += timedelta(days=2); explicito = True
        resto = re.sub(r"\bpasado manana\b", " ", resto)
    elif re.search(r"\bmanana\b(?! en la)(?!\s*$)|\bmanana\b$", t) and not re.search(r"\bde la manana\b", t.replace("pasado manana", "")):
        dia += timedelta(days=1); explicito = True
        resto = re.sub(r"\bmanana\b", " ", resto, count=1)
    else:
        m = re.search(r"\b(?:el |este |el proximo )?(lunes|martes|miercoles|jueves|viernes|sabado|domingo)\b", t)
        if m:
            dias = (DIAS[m.group(1)] - ahora.weekday()) % 7 or 7
            dia += timedelta(days=dias); explicito = True
            resto = resto.replace(m.group(0), " ")
        elif re.search(r"\bhoy\b", t):
            resto = re.sub(r"\bhoy\b", " ", resto); explicito = True
    hm = hora_de(t)
    if hm:
        resto = re.sub(r"\b(?:a las?|alas|tipo|como a las)\s+\S+(?:[:.]\d{2}| y (?:media|cuarto))?\s*(am|a\.m\.|pm|p\.m\.|de la manana|de la tarde|"
                       r"de la noche|hrs|horas|h)?\b|\b(al )?medio ?dia\b|\bmedia ?noche\b", " ", resto, count=1)
    elif explicito:
        hm = (9, 0)                       # "mañana" sin hora: a las 9
    else:
        return None, None, t
    cuando = datetime.combine(dia, datetime.min.time()).replace(hour=hm[0], minute=hm[1])
    if cuando <= ahora:
        cuando += timedelta(days=1)       # "a las 9" cuando ya pasaron: mañana
    return cuando, repetir, resto


ORIGINAL = [""]       # frase tal cual la escribió (para conservar mayúsculas y acentos)


def recuperar(texto):
    o = unicodedata.normalize("NFC", ORIGINAL[0])
    if len(plano(o)) == len(o):
        i = plano(o).find(texto)
        if i >= 0:
            return o[i:i + len(texto)]
    return texto


def limpiar(texto):
    texto = re.sub(r"^\s*(que\s+)?(tengo que|hay que|debo|necesito)\s+", "", texto)
    texto = re.sub(r"^\s*(de\s+)?(que\s+)", "", texto)
    texto = recuperar(re.sub(r"\s+", " ", texto).strip(" ,.;:"))
    return texto[:1].upper() + texto[1:] if texto else texto


def entender(frase, ahora=None):
    ahora = ahora or datetime.now()
    t = plano(frase)
    t = re.sub(r"[¿?¡!]", "", t)
    original = frase.strip()
    ORIGINAL[0] = original
    if not t:
        return {"tipo": "nada"}

    # Foco: "foco de 40", "foco 25 estudiar", "concentrarme 50 minutos en la tesis", "pomodoro"
    m = re.match(rf"^(?:inicia(?:r)? |pon(?:me)? |empieza |arranca )?(?:un )?(foco|pomodoro|concentrar(?:me)?|enfocar(?:me)?|estudiar)"
                 rf"(?: de| por| durante)? ?{NUM}? ?(?:minutos?|mins?|min)?(?: (?:en|para|de) (.+))?$", t)
    if m:
        minutos = numero(m.group(2)) if m.group(2) else 25
        etiqueta = (m.group(3) or ("estudiar" if m.group(1) == "estudiar" else "")).strip()
        return {"tipo": "foco", "minutos": max(1, min(minutos, 240)), "etiqueta": etiqueta}
    if re.match(r"^(descanso|pausa|break)(?: de)? ?(\d+)? ?(min|minutos)?$", t):
        n = re.findall(r"\d+", t)
        return {"tipo": "foco", "minutos": int(n[0]) if n else 5, "etiqueta": "descanso"}

    # Orden
    if re.match(r"^(ordena|acomoda|organiza|limpia)(r)?( (mis|las|los|la|el))? ?(descargas|archivos|carpeta|escritorio)?$", t):
        return {"tipo": "orden"}

    # Hábito: "8 vasos de agua", "tomar agua 8 veces", "habito leer 1 a las 10", "meditar todos los dias a las 7"
    m = re.match(rf"^(?:habito |nuevo habito |racha )?{NUM} (vasos? de agua|vasos?|veces? .+|.+?)(?: al dia| diarios?| por dia)?(?: a las? .+)?$", t)
    m2 = re.match(rf"^(?:habito |nuevo habito |racha )?(.+?) {NUM} veces?(?: al dia| por dia| diarias?)?(?: a las? .+)?$", t)
    es_habito = t.startswith(("habito", "nuevo habito", "racha")) or re.search(r"\b(veces|vasos?)\b", t) or \
        re.search(r"\b(al dia|por dia)\b", t)
    if es_habito and (m or m2) and not re.search(r"\brecuerda", t):
        if m2 and (not m or m2.group(1)):
            nombre, meta = m2.group(1), numero(m2.group(2))
        else:
            meta, nombre = numero(m.group(1)), m.group(2)
        nombre = re.sub(r"^(habito|nuevo habito|racha)\s+", "", nombre)
        if re.match(r"^vasos?( de agua)?$", nombre):
            nombre = "tomar agua"
        nombre = re.sub(r"\b(al dia|por dia|diarios?|veces?)\b", "", nombre).strip()
        hm = hora_de(t)
        return {"tipo": "habito", "nombre": limpiar(nombre), "meta": max(1, min(meta or 1, 50)),
                "hora": f"{hm[0]:02d}:{hm[1]:02d}" if hm else ""}
    if t.startswith(("habito ", "nuevo habito ")):
        nombre = re.sub(r"^(nuevo )?habito\s+", "", t)
        hm = hora_de(nombre)
        nombre = re.sub(r"\b(todos los dias|diario|a las? .+)$", "", nombre).strip()
        return {"tipo": "habito", "nombre": limpiar(nombre), "meta": 1, "hora": f"{hm[0]:02d}:{hm[1]:02d}" if hm else ""}

    # Recordatorio: "recuérdame ...", "avísame ...", o cualquier frase con hora
    pide = re.match(r"^(recuerdame|recordame|recuerdeme|acuerdame|avisame|aviseme|recordatorio|no me dejes olvidar)\s*(que\s+|de\s+)?", t)
    cuando, repetir, resto = cuando_de(t, ahora)
    if pide or cuando:
        resto = re.sub(r"^(recuerdame|recordame|recuerdeme|acuerdame|avisame|aviseme|recordatorio|no me dejes olvidar)\s*(que\s+|de\s+)?", "", resto.strip())
        texto = limpiar(resto)
        if not texto:
            return {"tipo": "duda", "respuesta": "¿Qué te recuerdo?"}
        if not cuando:
            if repetir:
                cuando = ahora.replace(hour=9, minute=0, second=0, microsecond=0)
                if cuando <= ahora:
                    cuando += timedelta(days=1)
            else:
                return {"tipo": "duda", "respuesta": f"¿A qué hora te recuerdo «{texto}»? Ej.: «… mañana a las 9» o «… en 20 minutos»."}
        return {"tipo": "recordatorio", "texto": texto, "cuando": int(cuando.timestamp()), "repetir": repetir}

    # Pendiente: "tengo que ...", "anota ...", "pendiente ..."
    m = re.match(r"^(anota(?:me)?|apunta(?:me)?|pendiente|agrega|tengo que|hay que|debo|no olvidar)\s*(que\s+)?(.+)$", t)
    if m:
        return {"tipo": "pendiente", "texto": limpiar(m.group(3))}

    if re.match(r"^(hola|que onda|buenas|buenos dias|buenas tardes|buenas noches|hey)\b", t):
        return {"tipo": "saludo"}
    if re.match(r"^(gracias|grax|muchas gracias)\b", t):
        return {"tipo": "gracias"}
    return {"tipo": "charla", "texto": original}


def fecha_bonita(ts):
    d = datetime.fromtimestamp(ts)
    ahora = datetime.now()
    h = d.strftime("%H:%M")
    if d.date() == ahora.date():
        return f"hoy {h}"
    if d.date() == (ahora + timedelta(days=1)).date():
        return f"mañana {h}"
    dias = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
    if (d.date() - ahora.date()).days < 7:
        return f"{dias[d.weekday()]} {h}"
    return d.strftime("%d/%m %H:%M")


def luna(texto):
    """Lo que la mascota no entiende se lo pasa a Luna (si está instalada y prendida)."""
    if not LUNA.exists():
        return False
    try:
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(2)
        s.connect(str(LUNA))
        s.sendall((json.dumps({"t": "texto", "texto": texto}) + "\n").encode())
        s.close()
        subprocess.Popen(["qs", "-c", "ii", "ipc", "call", "luna", "abrir"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except OSError:
        return False


def decir(frase):
    e = entender(frase)
    d = leer()
    tipo = e["tipo"]
    r = {"tipo": tipo, "animo": "feliz"}
    if tipo == "recordatorio":
        d["recordatorios"].append({"id": nuevo_id(d, "r"), "texto": e["texto"], "cuando": e["cuando"], "repetir": e["repetir"]})
        extra = " (todos los días)" if e["repetir"] else ""
        r["respuesta"] = f"Te lo recuerdo {fecha_bonita(e['cuando'])}{extra}: {e['texto']}"
    elif tipo == "pendiente":
        d["pendientes"].append({"id": nuevo_id(d, "p"), "texto": e["texto"], "creado": int(time.time()), "hecho": False})
        r["respuesta"] = f"Anotado: {e['texto']}"
    elif tipo == "habito":
        d["habitos"].append({"id": nuevo_id(d, "h"), "nombre": e["nombre"], "meta": e["meta"], "hora": e["hora"],
                             "dias": {}, "racha": 0})
        r["respuesta"] = f"Nuevo hábito: {e['nombre']}, {e['meta']} al día" + (f", te aviso a las {e['hora']}" if e["hora"] else "")
    elif tipo == "foco":
        d["foco"] = foco_nuevo(e["minutos"], e["etiqueta"])
        r["respuesta"] = f"Foco de {e['minutos']} min" + (f": {e['etiqueta']}" if e["etiqueta"] else "") + ". ¡Tú puedes!"
        r["animo"] = "concentrado"
    elif tipo == "orden":
        r["respuesta"] = "Abre la pestaña Orden y dale «Ordenar»: así ves antes qué se mueve."
    elif tipo == "duda":
        r["respuesta"] = e["respuesta"]
        r["animo"] = "pensando"
    elif tipo == "saludo":
        r["respuesta"] = "¡Hola! ¿Qué hacemos hoy?"
    elif tipo == "gracias":
        r["respuesta"] = "¡De nada!"
        r["animo"] = "enamorado"
    elif tipo == "charla":
        if luna(e["texto"]):
            r["respuesta"] = "Se lo pasé a Luna"
        else:
            d["pendientes"].append({"id": nuevo_id(d, "p"), "texto": limpiar(e["texto"]), "creado": int(time.time()), "hecho": False})
            r["respuesta"] = "No le entendí bien, lo anoté como pendiente. Para recordatorios: «recuérdame … a las 9»."
            r["animo"] = "pensando"
    else:
        r["respuesta"] = ""
    guardar(d)
    salida(r)


# ---------- foco ----------
def foco_nuevo(minutos, etiqueta):
    ahora = time.time()
    return {"minutos": minutos, "etiqueta": etiqueta, "inicio": int(ahora), "fin": int(ahora + minutos * 60),
            "pausado": None}


def foco(cmd, args):
    d = leer()
    f = d.get("foco")
    r = {"ok": True}
    if cmd == "foco":
        minutos = int(args[0]) if args else 25
        d["foco"] = foco_nuevo(minutos, " ".join(args[1:]))
    elif f and cmd == "foco-pausa" and not f.get("pausado"):
        f["pausado"] = int(time.time())
    elif f and cmd == "foco-seguir" and f.get("pausado"):
        f["fin"] += int(time.time()) - f["pausado"]
        f["pausado"] = None
    elif cmd == "foco-cortar":
        d["foco"] = None
    elif cmd == "foco-fin" and f:
        descanso = f.get("etiqueta") == "descanso"
        d["foco"] = None
        d.setdefault("focos", {})
        if not descanso:
            d["focos"][hoy()] = d["focos"].get(hoy(), 0) + f["minutos"]
        avisar("Se acabó el descanso" if descanso else "¡Foco terminado!",
               "A darle otra vez." if descanso else f"{f['minutos']} minutos{(' de ' + f['etiqueta']) if f.get('etiqueta') else ''}. Toca descanso de 5.")
        if not descanso:
            r["premio"] = mascota_vida.premiar("foco", f"f{f['inicio']}", f["minutos"])
    guardar(d)
    salida(r)


# ---------- recordatorios y pendientes ----------
def por_id(lista, ident):
    return next((x for x in lista if x.get("id") == ident), None)


def hecho(ident):
    d = leer()
    p = por_id(d["pendientes"], ident)
    if p:
        p["hecho"] = not p.get("hecho")
        p["cuando_hecho"] = int(time.time()) if p["hecho"] else None
    # los pendientes hechos de días pasados se van solos
    d["pendientes"] = [x for x in d["pendientes"]
                       if not x.get("hecho") or time.time() - (x.get("cuando_hecho") or time.time()) < 86400]
    guardar(d)
    premio = mascota_vida.premiar("pendiente", f"{ident}-{p['creado']}" if p.get("creado") else ident) if p and p["hecho"] else []
    salida({"ok": bool(p), "premio": premio})


def borrar(ident):
    d = leer()
    for k in ("pendientes", "recordatorios", "habitos"):
        d[k] = [x for x in d[k] if x.get("id") != ident]
    guardar(d)
    salida({"ok": True})


def disparar(ident):
    d = leer()
    r = por_id(d["recordatorios"], ident)
    if not r:
        return salida({"ok": False})
    avisar("Te recuerdo", r["texto"], urgente=True)
    if r.get("repetir") == "diario":
        siguiente = datetime.fromtimestamp(r["cuando"])
        while siguiente.timestamp() <= time.time():
            siguiente += timedelta(days=1)
        r["cuando"] = int(siguiente.timestamp())
    else:
        d["recordatorios"] = [x for x in d["recordatorios"] if x is not r]
    guardar(d)
    salida({"ok": True, "texto": r["texto"]})


# ---------- hábitos ----------
def recalcular_racha(h):
    """Días seguidos cumpliendo la meta (hoy cuenta si ya se cumplió; si no, no rompe la racha)."""
    racha = 0
    dia = datetime.now().date()
    if h["dias"].get(dia.isoformat(), 0) < h["meta"]:
        dia -= timedelta(days=1)
    while h["dias"].get(dia.isoformat(), 0) >= h["meta"]:
        racha += 1
        dia -= timedelta(days=1)
    h["racha"] = racha


def habito(cmd, args):
    d = leer()
    r = {"ok": True}
    if cmd == "habito-nuevo":
        nombre = args[0].strip() if args else "Hábito"
        meta = int(args[1]) if len(args) > 1 and args[1].isdigit() else 1
        hora = args[2] if len(args) > 2 and re.match(r"^\d{1,2}:\d{2}$", args[2]) else ""
        d["habitos"].append({"id": nuevo_id(d, "h"), "nombre": limpiar(nombre), "meta": max(1, meta), "hora": hora,
                             "dias": {}, "racha": 0})
    elif cmd == "habito-sumar":
        h = por_id(d["habitos"], args[0])
        if h:
            paso = -1 if len(args) > 1 and args[1] == "-1" else 1
            antes = h["dias"].get(hoy(), 0)
            h["dias"][hoy()] = max(0, antes + paso)
            # solo se guardan 60 días
            for viejo in sorted(h["dias"])[:-60]:
                del h["dias"][viejo]
            recalcular_racha(h)
            r["cumplido"] = antes < h["meta"] <= h["dias"][hoy()]
            r["racha"] = h["racha"]
    elif cmd == "habito-borrar":
        d["habitos"] = [x for x in d["habitos"] if x.get("id") != args[0]]
    elif cmd == "habito-avisar":
        h = por_id(d["habitos"], args[0])
        if h:
            hecho_hoy = h["dias"].get(hoy(), 0)
            if hecho_hoy < h["meta"]:
                avisar(h["nombre"], f"Llevas {hecho_hoy} de {h['meta']} hoy." + (f" Racha: {h['racha']} días." if h["racha"] else ""))
            h["avisado"] = hoy()
    for h in d["habitos"]:
        recalcular_racha(h)
    guardar(d)
    if r.get("cumplido"):
        r["premio"] = mascota_vida.premiar("habito", f"{args[0]}-{hoy()}")
    salida(r)


# ---------- orden ----------
TIPOS = {
    "Imágenes": {"jpg", "jpeg", "png", "gif", "webp", "heic", "heif", "bmp", "svg", "tif", "tiff", "avif", "raw", "cr2", "nef", "ico"},
    "Documentos": {"pdf", "doc", "docx", "odt", "rtf", "txt", "md", "epub", "pages", "tex"},
    "Hojas y presentaciones": {"xls", "xlsx", "ods", "csv", "ppt", "pptx", "odp", "key", "numbers"},
    "Audio": {"mp3", "flac", "wav", "ogg", "opus", "m4a", "aac", "wma", "mid", "midi"},
    "Video": {"mp4", "mkv", "webm", "mov", "avi", "m4v", "wmv", "flv", "3gp"},
    "Comprimidos": {"zip", "rar", "7z", "tar", "gz", "xz", "bz2", "zst", "tgz"},
    "Instaladores": {"deb", "rpm", "appimage", "exe", "msi", "iso", "img", "apk", "flatpakref", "run", "sh", "pkg"},
    "Código": {"py", "js", "ts", "html", "css", "json", "qml", "lua", "c", "cpp", "h", "java", "rs", "go", "kt", "xml", "yml", "yaml", "toml"},
    "Fuentes": {"ttf", "otf", "woff", "woff2"},
}
INCOMPLETOS = {"part", "crdownload", "download", "tmp", "partial"}


def carpeta_defecto():
    try:
        r = subprocess.run(["xdg-user-dir", "DOWNLOAD"], capture_output=True, text=True, timeout=3)
        p = Path(r.stdout.strip())
        if r.returncode == 0 and p.is_dir() and p != Path.home():
            return p
    except (OSError, subprocess.SubprocessError):
        pass
    for nombre in ("Descargas", "Downloads"):
        if (Path.home() / nombre).is_dir():
            return Path.home() / nombre
    return Path.home() / "Descargas"


def tipo_de(p):
    nombre = p.name.lower()
    if nombre.endswith((".tar.gz", ".tar.xz", ".tar.zst", ".tar.bz2")):
        return "Comprimidos" if not nombre.endswith(".pkg.tar.zst") else "Instaladores"
    ext = p.suffix.lower().lstrip(".")
    for tipo, exts in TIPOS.items():
        if ext in exts:
            return tipo
    return "Otros"


def sueltos(carpeta):
    ahora = time.time()
    lista = []
    try:
        for p in carpeta.iterdir():
            if not p.is_file() or p.is_symlink() or p.name.startswith("."):
                continue
            if p.suffix.lower().lstrip(".") in INCOMPLETOS:
                continue
            try:
                if ahora - p.stat().st_mtime < 120:      # se está descargando o recién llegó
                    continue
            except OSError:
                continue
            lista.append(p)
    except OSError:
        pass
    return sorted(lista, key=lambda p: p.name.lower())


def orden_ver(carpeta):
    grupos = {}
    for p in sueltos(carpeta):
        grupos.setdefault(tipo_de(p), []).append(p.name)
    ultimo = None
    try:
        log = json.loads(ORDEN_LOG.read_text())
        ultimo = {"cuando": log["cuando"], "cuantos": len(log["movidos"]), "destino": log["destino"]}
    except (OSError, ValueError, KeyError):
        pass
    salida({"carpeta": str(carpeta), "total": sum(len(v) for v in grupos.values()),
            "grupos": [{"tipo": k, "cuantos": len(v), "ejemplos": v[:3]} for k, v in sorted(grupos.items(), key=lambda kv: -len(kv[1]))],
            "ultimo": ultimo})


def libre(destino):
    if not destino.exists():
        return destino
    base, ext = destino.stem, destino.suffix
    n = 2
    while (destino.parent / f"{base} ({n}){ext}").exists():
        n += 1
    return destino.parent / f"{base} ({n}){ext}"


def orden_hacer(carpeta, nombre):
    raiz = carpeta / f"Ordenado por {nombre}"
    movidos = []
    for p in sueltos(carpeta):
        destino = libre(raiz / tipo_de(p) / p.name)
        try:
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(p), str(destino))
            movidos.append([str(p), str(destino)])
        except OSError:
            continue
    if movidos:
        DATOS_DIR.mkdir(parents=True, exist_ok=True)
        ORDEN_LOG.write_text(json.dumps({"cuando": int(time.time()), "destino": str(raiz), "movidos": movidos},
                                        ensure_ascii=False, indent=1))
    salida({"movidos": len(movidos), "destino": str(raiz)})


def orden_deshacer():
    try:
        log = json.loads(ORDEN_LOG.read_text())
    except (OSError, ValueError):
        return salida({"regresados": 0, "error": "No hay nada que deshacer."})
    regresados, quedan = 0, []
    for origen, destino in log.get("movidos", []):
        o, d = Path(origen), Path(destino)
        if d.exists() and not o.exists():
            try:
                shutil.move(str(d), str(o))
                regresados += 1
                continue
            except OSError:
                pass
        if d.exists():
            quedan.append([origen, destino])
    # carpetas vacías que dejó el orden (solo las vacías: rmdir falla si tienen algo)
    raiz = Path(log.get("destino", ""))
    if raiz.is_dir():
        for sub in sorted(raiz.iterdir(), reverse=True):
            if sub.is_dir():
                try:
                    sub.rmdir()
                except OSError:
                    pass
        try:
            raiz.rmdir()
        except OSError:
            pass
    if quedan:
        log["movidos"] = quedan
        ORDEN_LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1))
    else:
        ORDEN_LOG.unlink(missing_ok=True)
    salida({"regresados": regresados, "quedan": len(quedan)})


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    cmd, args = argv[0], argv[1:]
    if cmd == "vida":
        mascota_vida.main(argv[1:])
    elif cmd == "decir":
        decir(" ".join(args))
    elif cmd == "entender":
        salida(entender(" ".join(args)))
    elif cmd == "hecho":
        hecho(args[0])
    elif cmd == "borrar":
        borrar(args[0])
    elif cmd == "disparar":
        disparar(args[0])
    elif cmd.startswith("habito-"):
        habito(cmd, args)
    elif cmd.startswith("foco"):
        foco(cmd, args)
    elif cmd == "orden-ver":
        orden_ver(Path(os.path.expanduser(args[0])) if args and args[0] else carpeta_defecto())
    elif cmd == "orden-hacer":
        orden_hacer(Path(os.path.expanduser(args[0])) if args and args[0] else carpeta_defecto(),
                    args[1] if len(args) > 1 and args[1] else "Axo")
    elif cmd == "orden-deshacer":
        orden_deshacer()
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
