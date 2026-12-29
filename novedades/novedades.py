#!/usr/bin/env python3
"""Actualizaciones de la colección de Lalo (Linux y Windows; en Android es Novedades.kt).

  novedades.py ciclo            revisa si toca y, en modo automático y en buen momento, instala
  novedades.py buscar           revisa ahora
  novedades.py aplicar          instala la versión publicada
  novedades.py volver           regresa a la versión anterior a la última actualización
  novedades.py modo auto|avisar|apagado

Reglas: solo se instala lo que Lalo publicó (firmado con su llave), nunca una versión más vieja, nunca encima de archivos cambiados
a mano, y si la interfaz no arranca con lo nuevo se regresa sola a lo anterior. Ante cualquier duda no cambia nada.
El estado queda en ~/.config/lalo-widgets/novedades-estado.json (lo lee NovedadesState.qml)."""
import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

WIN = sys.platform == "win32"
REPO = "https://raw.githubusercontent.com/LaloPalooza/widgets-linux/"
URL = os.environ.get("LALO_NOVEDADES_URL") or REPO + "lalo/ligera/dist/novedades.json"
PRUEBA = "LALO_NOVEDADES_URL" in os.environ
# Parte pública de la llave de Lalo (la misma que firma el APK). La privada no está en este repositorio.
LLAVE = int("""9619E96EB69AB79649DE97D05BC84184541AD4224CF0CA22DCBA9C7400B0E4EF55C3C3CF6773E8C136F9BE1313CE9E402F8C8FE98479AC1AEC291F349198501E
BA67DDE0376378553702AF22D9F2EC656BA1DB271D2DC24E3DE68B7CCE606AC27E96E00DE45CAFB2113E1497A16070A4475796C8393B26E0CCEE42B2F0889FE1
5CF7339205D7ADED7B800B1EA106B5A58D1AAA1653A854F191991A76E0EE0FB92A6C6C66B147A440299FBF2F329F4BC37B9DA356D67101793E14E0945DAC34C2
F00DA3AA2E9A5C8062F139957D5815098FE3E99E3E486A5D3E6BB8498B36466A41E6A32D1AF81E099F8FF462481CCD0EBEF2B2F212213EBDB1784D7A9530B260
1DE8A936AB39B7ED485770EBF2A7EDE0529F71BA6158D4B2136F23BA417E4E74144C08243D6D3EA358E26105E20DC06F38B2AB2F90EE77116D17C1EC2DD651B2
C535C64954A2B15A7AF89A0034C30C74223B603163805C966E79AA4D3362DFC8D2FCB6A37064AD2688B41693B1962DC29FA7924D9F21772D0A7959B1BC66FCD1
4485A9E1961B9DA206F3230015601D87F782126C8576523D8C2D7294CE68BF06E759D1CD5D12BFDF4AEEBE8D9C5E7C5811584412A55EA5A332FAD0DF06AB8192
7706918F5940F3763CC311B180012610AEB436F2403AA4FD02B05CCB631AE39C6CBD69E252162F5A995A16012B7813BDB3E6599DEA77D1F4442E79AFF4718C4D""".replace("\n", ""), 16)
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
LW = CONFIG / "lalo-widgets"
ESTADO, MODO, DIARIO = LW / "novedades-estado.json", LW / "novedades.json", LW / "novedades-encurso.json"
DATOS = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "lalo-widgets"
CADA = 6 * 3600
MODOS = ("auto", "avisar", "apagado")


class Falla(Exception):
    """Algo no cuadra: no se instala nada. El texto se le muestra a Lalo."""


# ---------- estado ----------

def lee(ruta, defecto=None):
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {} if defecto is None else defecto


def guarda(ruta, d):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    tmp = ruta.with_name("." + ruta.name + f".{os.getpid()}")
    tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    for i in range(20):
        try:
            return os.replace(tmp, ruta)
        except PermissionError:                        # Windows: alguien lo está leyendo
            time.sleep(0.05)
    tmp.unlink(missing_ok=True)


def pon(**k):
    d = lee(ESTADO) | k
    guarda(ESTADO, d)
    return d


def modo():
    m = lee(MODO).get("modo")
    return m if m in MODOS else "apagado"             # de fábrica: solo cuando Lalo lo pide desde Ajustes


def instalada():
    """(número, versión) de lo que hay instalado. El número es la hora en que se empaquetó: siempre sube."""
    d = lee(Path(os.environ["LALO_INTERFAZ"]).parent / "version.json") if WIN else lee(LW / "instalado.json")
    return int(d.get("numero") or 0), str(d.get("version") or "?")


def aviso(titulo, texto):
    if not shutil.which("notify-send") and not WIN:
        return
    if WIN:
        import tubo                                    # guiones/apoyo
        tubo.pide(op="orden", cmd=["notify-send", "-a", "Actualizaciones", titulo, texto])
    else:
        subprocess.run(["notify-send", "-a", "Actualizaciones", titulo, texto], capture_output=True, timeout=10)


# ---------- descarga y firma ----------

def baja(url, tope):
    if not PRUEBA and not url.startswith(REPO):
        raise Falla("La dirección de descarga no es la del repositorio de Lalo")
    r = urllib.request.Request(url, headers={"User-Agent": "lalo-widgets", "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            datos = f.read(tope + 1)
    except OSError as e:
        raise Falla(f"Sin conexión con el repositorio ({getattr(e, 'reason', e)})") from e
    if len(datos) > tope:
        raise Falla("La descarga es más grande de lo esperado")
    return datos


def firma_buena(datos, firma):
    """RSA PKCS#1 v1.5 con SHA-256: se arma el bloque esperado completo y se compara entero."""
    largo = (LLAVE.bit_length() + 7) // 8
    if len(firma) != largo:
        return False
    bloque = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(datos).digest()
    esperado = b"\x00\x01" + b"\xff" * (largo - len(bloque) - 3) + b"\x00" + bloque
    return pow(int.from_bytes(firma, "big"), 65537, LLAVE).to_bytes(largo, "big") == esperado


def publicada():
    """La lista publicada, ya comprobada, con la parte de este sistema en «mia»."""
    try:
        sobre = json.loads(baja(URL, 200_000))
        datos = sobre["datos"].encode()
        if not firma_buena(datos, base64.b64decode(sobre["firma"])):
            raise Falla("La firma de la actualización no es la de Lalo: no se instala")
        d = json.loads(datos)
        d["mia"] = d["windows" if WIN else "linux"]
        d["mia"]["numero"] = int(d["mia"]["numero"])
        return d
    except (ValueError, KeyError, TypeError) as e:
        raise Falla("La lista de actualizaciones no se entiende") from e


def buscar():
    try:
        d = publicada()
    except Falla as e:
        pon(error=str(e), revisado=int(time.time()))
        raise
    n, v = instalada()
    m = d["mia"]
    hay = m["numero"] > n and m["version"] != v
    antes = lee(ESTADO)
    pon(error="", revisado=int(time.time()), instalada=v, hay=hay, numero=m["numero"], version=m["version"], fecha=d.get("fecha", ""),
        notas=[str(x)[:300] for x in d.get("notas", [])][:12] if hay else [], situacion=antes.get("situacion", "") if hay and antes.get("numero") == m["numero"] else "")
    if hay and antes.get("avisada") != m["numero"] and modo() == "avisar":
        pon(avisada=m["numero"])
        aviso("Hay una actualización de tus widgets", "Ábrela en Ajustes → Actualizaciones.")
    return d if hay else None


# ---------- la interfaz que está abierta ----------

def ipc(funcion):
    """Respuesta de NovedadesState (IpcHandler «novedades») o None si la interfaz no contesta."""
    if WIN:
        import tubo
        try:
            r = tubo.pide(destino="novedades", funcion=funcion)
        except (OSError, ValueError):
            return None
        return r if isinstance(r, str) and r != "sin función" else None
    try:
        r = subprocess.run(["qs", "-c", "ii", "ipc", "call", "novedades", funcion], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def errores_qml():
    """Errores de carga en el registro de Quickshell (los que dejan un panel sin aparecer)."""
    try:
        r = subprocess.run(["qs", "-c", "ii", "log", "-t", "3000"], capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [re.sub(r"\x1b\[[0-9;]*m", "", x) for x in r.stdout.splitlines()
            if re.search(r"is not a type|unavailable|Syntax error|Expected token|Failed to load|is not installed|No such file or directory.*\.qml|Cannot assign to non-existent", x)]


def sana(abierta):
    """¿La interfaz carga lo nuevo? Se le pide recargar y se mira si vuelve a nacer sin errores. Quickshell, si algo está mal, sigue
    con lo anterior en pantalla: mientras se decide, la barra no desaparece."""
    if not abierta:
        return ""
    time.sleep(3)                                      # que terminen las recargas que hizo sola mientras se copiaba
    previos, pedida, nacio, muda = errores_qml(), int(time.time() * 1000), 0, 0
    ipc("recargar")
    limite = time.time() + 45
    while time.time() < limite:
        time.sleep(1.5)
        n = ipc("nacida")
        muda = 0 if n else muda + 1
        if muda > 6:
            return "la interfaz se cerró al cargar lo nuevo"
        if not nacio and n and n.isdigit() and int(n) > pedida:
            nacio = time.time()
        nuevos = errores_qml()
        for x in previos:
            if x in nuevos:
                nuevos.remove(x)
        if nuevos:
            return "error al cargar: " + nuevos[0].strip()[-200:]
        if nacio and time.time() - nacio > 7:          # tiempo para los paneles que cargan después
            return "" if n else "la interfaz se cerró al cargar lo nuevo"
    return "la interfaz no cargó lo nuevo"


def revive():
    """Después de regresar a lo anterior: que lo cargue, y si se había cerrado, abrirla otra vez."""
    if ipc("recargar") is None and ipc("nacida") is None and shutil.which("qs"):
        subprocess.Popen(["qs", "-c", "ii"], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------- instalar en Linux ----------

def correr_instalador(carpeta, *args):
    r = subprocess.run([sys.executable, str(carpeta / "instalar.py"), *args], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                       timeout=300, env=os.environ | {"PYTHONDONTWRITEBYTECODE": "1"})
    for linea in reversed(r.stdout.splitlines()):
        if linea.startswith("RESULTADO "):
            return json.loads(linea[10:])
    raise Falla("El instalador se detuvo: " + ((r.stderr or r.stdout).strip().splitlines() or ["sin mensaje"])[-1][:200])


def instalador():
    return DATOS / "instalador"


def recupera():
    """Una actualización quedó a medias (se apagó el equipo): se regresa a lo anterior."""
    d = lee(DIARIO)
    if not d.get("respaldo"):
        return
    correr_instalador(instalador(), "--restaurar", d["respaldo"])
    DIARIO.unlink(missing_ok=True)
    pon(situacion="La actualización se interrumpió; quedó la versión anterior.", omitir=lee(ESTADO).get("numero", 0))


def extrae(datos, destino):
    marca = datos.index(b"\n__PAQUETE__\n") + 13
    with tarfile.open(fileobj=io.BytesIO(base64.b64decode(datos[marca:])), mode="r:gz") as t:
        t.extractall(destino, filter="data")
    return Path(destino) / "instalador"


def aplicar_linux(m):
    datos = baja(m["url"], int(m["tam"]) + 1)
    if hashlib.sha256(datos).hexdigest() != m["sha256"]:
        raise Falla("El paquete bajado no coincide con el publicado: no se instala")
    with tempfile.TemporaryDirectory(prefix="lalo-novedades-") as t:
        nuevo = extrae(datos, t)
        pon(situacion="Instalando…")
        abierta = ipc("nacida") is not None
        r = correr_instalador(nuevo, "--actualizar")
        if not r["ok"]:
            raise Falla(r["motivo"])
        if r.get("qml"):                               # solo si cambió algo que la interfaz carga
            mal = sana(abierta)
            if mal:
                correr_instalador(nuevo, "--restaurar", r["respaldo"])
                DIARIO.unlink(missing_ok=True)
                revive()
                pon(omitir=m["numero"])
                raise Falla(f"La versión nueva no funcionó aquí ({mal}). Se regresó sola a la anterior.")
        # El instalador del menú también pasa a la versión nueva; el anterior queda al lado
        d, ant = instalador(), DATOS / "instalador.anterior-auto"
        if d.exists():
            shutil.rmtree(ant, ignore_errors=True)
            d.rename(ant)
        shutil.copytree(nuevo, d)
        DIARIO.unlink(missing_ok=True)
        return r


def volver_linux():
    e = lee(ESTADO)
    resp, ant = Path(e.get("respaldo") or "/no"), DATOS / "instalador.anterior-auto"
    if not (resp / "respaldo.json").is_file():
        raise Falla("No hay una actualización que deshacer")
    if max(p.name for p in resp.parent.iterdir()) != resp.name:
        raise Falla("Después de la actualización usaste el instalador: restaura el respaldo desde ahí")
    correr_instalador(instalador(), "--restaurar", str(resp))
    if ant.is_dir():
        d, x = instalador(), DATOS / "instalador.cambio"
        d.rename(x)
        ant.rename(d)
        shutil.rmtree(x, ignore_errors=True)
    revive()


# ---------- instalar en Windows (lo hace instalador.ps1, porque este Python también se cierra) ----------

def lanzar_windows(accion, m=None):
    casa = Path(os.environ["XDG_CONFIG_HOME"]).parent
    prog = Path(os.environ["LALO_INTERFAZ"]).parent
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "XDG_"))} | {"LALO_ACCION": accion}
    if m:
        ps = baja(m["url"], int(m["tam"]) + 1)
        if hashlib.sha256(ps).hexdigest() != m["sha256"]:
            raise Falla("El instalador bajado no coincide con el publicado: no se instala")
        guion = casa / "tmp" / "actualizar.ps1"
        guion.write_bytes(b"\xef\xbb\xbf" + ps)        # con BOM: PowerShell 5 lo necesita para los acentos
        env["LALO_BASE"] = m["base"]
    else:
        guion = casa / "tmp" / "actualizar.ps1"
        shutil.copyfile(prog / "instalador.ps1", guion)
    pon(situacion="Instalando… la barra se cierra unos segundos.")
    subprocess.Popen([os.environ.get("SystemRoot", r"C:\Windows") + r"\System32\WindowsPowerShell\v1.0\powershell.exe", "-NoProfile",
                      "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(guion)], env=env, cwd=str(casa),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000200)


def recoge_windows():
    """Lo que dejó escrito instalador.ps1 al terminar."""
    f = LW / "novedades-resultado.json"
    try:
        r = json.loads(f.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return
    f.unlink(missing_ok=True)
    n, v = instalada()
    if r.get("ok"):
        hecho(r.get("numero") or n, v, [])
    else:
        queda = (Path(os.environ["LALO_INTERFAZ"]).parent.parent / "programa.anterior").is_dir()
        pon(omitir=int(r.get("numero") or 0), instalada=v, volver=queda, situacion=r.get("motivo", "No se pudo actualizar")[:300])
        if not r.get("motivo", "").startswith("Regresaste"):
            aviso("La actualización no se instaló", r.get("motivo", "")[:200])


# ---------- órdenes ----------

def hecho(numero, version, sudo, respaldo=""):
    notas = lee(ESTADO).get("notas", [])
    pon(hay=False, instalada=version, situacion="", sudo=sudo, respaldo=respaldo, volver=True, omitir=0, ultima=int(time.time()), ultimas_notas=notas, notas=[])
    aviso("Widgets actualizados", "\n".join(notas[:4]) or "Ya tienes la última versión.")


def aplicar(d, solo):
    m = d["mia"]
    if WIN:
        prog = Path(os.environ["LALO_INTERFAZ"]).parent
        cambia = hashlib.sha256((prog / "requisitos.txt").read_bytes()).hexdigest() != m["requisitos"]
        if solo and cambia:                            # bajar Qt o servicios nuevos tarda: que Lalo elija cuándo
            pon(situacion="Trae componentes nuevos y tardará unos minutos: instálala cuando no uses el equipo.")
            return
        lanzar_windows("actualizar", m)
        return
    r = aplicar_linux(m)
    hecho(m["numero"], m["version"], r.get("sudo", []), r.get("respaldo", ""))


def main(a):
    que = a[0] if a else ""
    if que == "modo" and len(a) == 2 and a[1] in MODOS:
        guarda(MODO, {"modo": a[1]})
        return 0
    if que not in ("ciclo", "buscar", "aplicar", "volver"):
        print(__doc__)
        return 2
    LW.mkdir(parents=True, exist_ok=True)
    candado = open(LW / ".novedades.lock", "a+")       # una sola a la vez; el sistema lo suelta aunque el programa muera
    try:
        if WIN:
            import msvcrt
            candado.seek(0)
            msvcrt.locking(candado.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 0
    try:
        recoge_windows() if WIN else recupera()
        e, m = lee(ESTADO), modo()
        if str(e.get("situacion", "")).startswith("Instalando"):
            pon(situacion="La actualización no terminó; sigues en la versión que tenías." if time.time() - ESTADO.stat().st_mtime > 600 or not WIN else e["situacion"])
        if que == "volver":
            pon(situacion="Regresando a la versión anterior…")
            if WIN:
                lanzar_windows("volver")
                return 0
            volver_linux()
            n, v = instalada()
            pon(situacion="Regresaste a la versión anterior.", instalada=v, volver=False, omitir=e.get("numero", 0), sudo=[], hay=True, notas=e.get("ultimas_notas", []))
            return 0
        if que == "ciclo":
            if m == "apagado":
                return 0
            if time.time() - e.get("revisado", 0) < CADA and not e.get("hay"):
                return 0
        d = buscar()
        if not d or que == "buscar":
            return 0
        if que == "ciclo":
            if m != "auto" or e.get("omitir") == d["mia"]["numero"]:
                return 0                               # la que falló o de la que Lalo se regresó no se vuelve a poner sola
            ocupado = ipc("ocupada")
            if ocupado is None or ocupado:
                pon(situacion="Se instalará en un buen momento" + (f" ({ocupado})" if ocupado else "") + ".")
                return 0
        elif ipc("bloqueada") == "si":
            raise Falla("La pantalla está bloqueada")
        try:
            aplicar(d, que == "ciclo")
        except Falla as f:
            if not str(f).startswith("Sin conexión"):  # no insistir cada hora con una versión que aquí no se puede poner
                pon(omitir=d["mia"]["numero"])
            raise
    except Falla as f:
        pon(**({"situacion": str(f)} if lee(ESTADO).get("error") != str(f) else {}))
        print(f, file=sys.stderr)
        if que == "aplicar" or que == "ciclo" and lee(ESTADO).get("situacion") == str(f):
            aviso("La actualización no se instaló", str(f))
        return 1
    except Exception as x:                             # noqa: BLE001  cualquier sorpresa: decirlo, y si algo quedó a medias, regresarlo
        pon(situacion=f"No se pudo actualizar: {x}"[:300])
        if not WIN and DIARIO.exists():
            recupera()
        print(repr(x), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
