#!/usr/bin/env python3
"""«Honor 400» falso para probar PozolPhone en el contenedor: habla el protocolo de KDE Connect (v8) como un teléfono.

No es parte de la colección: solo sirve para pruebas en la nube (no hay celular real).
- Se anuncia por UDP a kdeconnectd (127.0.0.1:1716); kdeconnectd se conecta por TCP y cifra con TLS (él es el
  servidor TLS). Certificado propio con CN = deviceId.
- Pide emparejarse; hay que aceptar en la laptop (D-Bus acceptPairing).
- Manda batería, señal, música, notificaciones (una con respuesta) y responde a las peticiones de SMS.
- Lo que recibe se anota en /tmp/honor.log. Para mandar algo a mano: añadir una línea JSON {"type":..., "body":...}
  a /tmp/honor.cmd.
Uso: python3 honor_falso.py [DIRECTORIO_DE_ESTADO]
"""
import json
import os
import socket
import ssl
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ESTADO = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/honor")
ESTADO.mkdir(parents=True, exist_ok=True)
ID_ARCHIVO = ESTADO / "id"
if not ID_ARCHIVO.exists():
    ID_ARCHIVO.write_text(uuid.uuid4().hex)
DEVICE_ID = ID_ARCHIVO.read_text().strip()
CERT, CLAVE = ESTADO / "cert.pem", ESTADO / "key.pem"
if not CERT.exists():
    subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
                    "-keyout", str(CLAVE), "-out", str(CERT), "-days", "3650", "-subj", f"/O=KDE/OU=KDE Connect/CN={DEVICE_ID}"],
                   check=True, capture_output=True)
LOG = open("/tmp/honor.log", "a", buffering=1)


def ip_local():
    """kdeconnectd ignora los anuncios que llegan desde 127.0.0.1: se usa la IP de la red."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("198.51.100.1", 9))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


IP = os.environ.get("HONOR_IP") or ip_local()
PUERTO = 1739

ENTRA = ["kdeconnect.battery.request", "kdeconnect.clipboard", "kdeconnect.clipboard.connect", "kdeconnect.findmyphone.request",
         "kdeconnect.mpris.request", "kdeconnect.notification.action", "kdeconnect.notification.reply",
         "kdeconnect.notification.request", "kdeconnect.ping", "kdeconnect.share.request", "kdeconnect.sms.request",
         "kdeconnect.sms.request_conversation", "kdeconnect.sms.request_conversations", "kdeconnect.sms.request_attachment",
         "kdeconnect.sftp.request", "kdeconnect.connectivity_report.request", "kdeconnect.contacts.request_all_uids_timestamps",
         "kdeconnect.contacts.request_vcards_by_uid", "kdeconnect.telephony.request_mute"]
SALE = ["kdeconnect.battery", "kdeconnect.clipboard", "kdeconnect.clipboard.connect", "kdeconnect.findmyphone.request",
        "kdeconnect.mpris", "kdeconnect.notification", "kdeconnect.notification.request", "kdeconnect.ping",
        "kdeconnect.share.request", "kdeconnect.sms.messages", "kdeconnect.sms.attachment_file", "kdeconnect.sftp",
        "kdeconnect.connectivity_report", "kdeconnect.contacts.response_uids_timestamps",
        "kdeconnect.contacts.response_vcards", "kdeconnect.telephony"]

ahora_ms = lambda: int(time.time() * 1000)
HILOS = {  # SMS: hilo -> mensajes (type 1 = recibido, 2 = enviado)
    1: {"num": "+528112345678", "msgs": [(2, "¿Ya vas a salir?", 50), (1, "Sí, en 10 minutos llego. Compra tortillas porfa 🌮", 45)]},
    2: {"num": "+528187654321", "msgs": [(1, "Tu pedido llega hoy entre 2 y 6 pm", 300)]},
    3: {"num": "+525512340000", "msgs": [(1, "Mañana a las 9 es la junta", 900), (2, "Va, ahí nos vemos", 880)]},
}
CONTACTOS = {"+528112345678": "Marlene", "+525512340000": "Oficina"}


def identidad():
    return {"id": ahora_ms(), "type": "kdeconnect.identity", "body": {
        "deviceId": DEVICE_ID, "deviceName": "Honor 400", "deviceType": "phone", "protocolVersion": 8,
        "incomingCapabilities": ENTRA, "outgoingCapabilities": SALE, "tcpPort": PUERTO}}


def mensaje(hilo, i, tipo, texto, minutos):
    return {"event": 1, "body": texto, "addresses": [{"address": HILOS[hilo]["num"]}],
            "date": ahora_ms() - minutos * 60000, "type": tipo, "read": 1, "thread_id": hilo, "_id": hilo * 100 + i,
            "sub_id": 1}


class Conexion:
    def __init__(self, s):
        self.s = s
        self.f = s.makefile("rb")
        self.candado = threading.Lock()

    def mandar(self, tipo, cuerpo):
        p = {"id": ahora_ms(), "type": tipo, "body": cuerpo}
        with self.candado:
            self.s.sendall((json.dumps(p, ensure_ascii=False) + "\n").encode())
        LOG.write(f"→ {tipo} {json.dumps(cuerpo, ensure_ascii=False)[:200]}\n")

    def leer(self):
        linea = self.f.readline()
        if not linea:
            raise EOFError
        return json.loads(linea)


def recibir_archivo(paquete, destino):
    """Payload de «compartir»: se conecta al puerto que indica la laptop (TLS) y guarda el archivo."""
    info = paquete.get("payloadTransferInfo", {})
    puerto, tam = info.get("port"), paquete.get("payloadSize", 0)
    if not puerto:
        return
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(CERT, CLAVE)
    ctx.verify_mode = ssl.CERT_NONE
    raw = socket.create_connection(("127.0.0.1", puerto), timeout=10)
    s = ctx.wrap_socket(raw, server_side=True)
    datos = b""
    while len(datos) < tam:
        b = s.recv(65536)
        if not b:
            break
        datos += b
    destino.write_bytes(datos)
    LOG.write(f"   archivo recibido: {destino} ({len(datos)} bytes)\n")


def sesion(c):
    sms_pedidos = 0

    def inicio():
        time.sleep(1.5)
        c.mandar("kdeconnect.pair", {"pair": True, "timestamp": int(time.time())})

    def datos():
        c.mandar("kdeconnect.battery", {"currentCharge": 76, "isCharging": False, "thresholdEvent": 0})
        c.mandar("kdeconnect.connectivity_report", {"signalStrengths": {"6": {"networkType": "5G", "signalStrength": 3}}})
        c.mandar("kdeconnect.mpris", {"playerList": ["Spotify"], "supportAlbumArtPayload": False})
        c.mandar("kdeconnect.mpris", {"player": "Spotify", "isPlaying": True, "title": "Ojitos lindos", "artist": "Bad Bunny",
                                      "album": "Un verano sin ti", "length": 258000, "pos": 61000, "volume": 70,
                                      "canPause": True, "canPlay": True, "canGoNext": True, "canGoPrevious": True,
                                      "canSeek": True, "nowPlaying": "Bad Bunny - Ojitos lindos"})
        notifs = [
            {"id": "0|com.whatsapp|1|null|10001", "appName": "WhatsApp", "title": "Marlene", "text": "¿Pasas por pan dulce? 🥐",
             "ticker": "Marlene: ¿Pasas por pan dulce? 🥐", "isClearable": True, "time": str(ahora_ms() - 120000),
             "requestReplyId": "resp-wa-1", "silent": False},
            {"id": "0|com.google.android.gm|2|null|10002", "appName": "Gmail", "title": "Banco: estado de cuenta",
             "text": "Tu estado de cuenta de noviembre ya está disponible", "isClearable": True,
             "time": str(ahora_ms() - 3600000), "silent": True},
            {"id": "0|com.hihonor.calendar|3|null|10003", "appName": "Calendario", "title": "Dentista",
             "text": "Hoy 17:30 · Clínica San Pedro", "isClearable": False, "time": str(ahora_ms() - 600000), "silent": True},
        ]
        for n in notifs:
            c.mandar("kdeconnect.notification", n)

    threading.Thread(target=inicio, daemon=True).start()
    while True:
        p = c.leer()
        t, b = p.get("type"), p.get("body", {})
        LOG.write(f"← {t} {json.dumps(b, ensure_ascii=False)[:300]}\n")
        if t == "kdeconnect.pair":
            if b.get("pair"):
                LOG.write("   EMPAREJADO\n")
                threading.Thread(target=datos, daemon=True).start()
        elif t == "kdeconnect.sms.request_conversations":
            sms_pedidos += 1
            ult = [mensaje(h, len(d["msgs"]) - 1, *d["msgs"][-1]) for h, d in HILOS.items()]
            c.mandar("kdeconnect.sms.messages", {"messages": ult, "version": 2})
        elif t == "kdeconnect.sms.request_conversation":
            h = int(b.get("threadID", 0))
            if h in HILOS:
                c.mandar("kdeconnect.sms.messages",
                         {"messages": [mensaje(h, i, *m) for i, m in enumerate(HILOS[h]["msgs"])], "version": 2})
        elif t == "kdeconnect.sms.request":
            num = (b.get("addresses") or [{}])[0].get("address", "")
            h = next((k for k, d in HILOS.items() if d["num"] == num), max(HILOS) + 1)
            HILOS.setdefault(h, {"num": num, "msgs": []})["msgs"].append((2, b.get("messageBody", ""), 0))
            c.mandar("kdeconnect.sms.messages", {"messages": [mensaje(h, len(HILOS[h]["msgs"]) - 1, 2, b.get("messageBody", ""), 0)],
                                                 "version": 2})
        elif t == "kdeconnect.battery.request":
            c.mandar("kdeconnect.battery", {"currentCharge": 76, "isCharging": False, "thresholdEvent": 0})
        elif t == "kdeconnect.share.request" and "payloadSize" in p:
            nombre = b.get("filename", "archivo")
            threading.Thread(target=recibir_archivo, args=(p, ESTADO / nombre), daemon=True).start()
        elif t == "kdeconnect.contacts.request_all_uids_timestamps":
            c.mandar("kdeconnect.contacts.response_uids_timestamps",
                     {"uids": list(CONTACTOS), **{u: 1700000000000 for u in CONTACTOS}})
        elif t == "kdeconnect.contacts.request_vcards_by_uid":
            cuerpo = {"uids": b.get("uids", [])}
            for u in b.get("uids", []):
                cuerpo[u] = f"BEGIN:VCARD\nVERSION:2.1\nFN:{CONTACTOS.get(u, u)}\nTEL;CELL:{u}\nEND:VCARD"
            c.mandar("kdeconnect.contacts.response_vcards", cuerpo)


ACTUAL = {}


def comandos():
    """Líneas JSON añadidas a /tmp/honor.cmd → se mandan a la laptop (por la conexión actual)."""
    ruta = Path("/tmp/honor.cmd")
    ruta.touch()
    with open(ruta) as f:
        f.seek(0, 2)
        while True:
            l = f.readline()
            if not l:
                time.sleep(0.3)
                continue
            try:
                p = json.loads(l)
                ACTUAL["c"].mandar(p["type"], p.get("body", {}))
            except (ValueError, KeyError, OSError) as e:
                LOG.write(f"   comando: {e}\n")


def main():
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("0.0.0.0", PUERTO))
    srv.listen(1)
    srv.settimeout(3)
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ctx.load_cert_chain(CERT, CLAVE)
    LOG.write(f"Honor falso {DEVICE_ID}\n")
    hilo_cmd = None
    while True:
        udp.sendto((json.dumps(identidad()) + "\n").encode(), (IP, 1716))
        try:
            raw, _ = srv.accept()
            if raw is None:
                continue
        except socket.timeout:
            continue
        raw.settimeout(None)
        try:
            f = raw.makefile("rb")
            suya = json.loads(f.readline())               # identidad de la laptop (sin cifrar)
            LOG.write(f"laptop: {suya['body'].get('deviceName')} {suya['body'].get('deviceId')}\n")
            s = ctx.wrap_socket(raw, server_side=False)     # la laptop es el servidor TLS
            c = Conexion(s)
            c.mandar("kdeconnect.identity", identidad()["body"])   # v8: identidades otra vez, ya cifradas
            c.leer()
            ACTUAL["c"] = c
            if hilo_cmd is None:
                hilo_cmd = threading.Thread(target=comandos, daemon=True)
                hilo_cmd.start()
            sesion(c)
        except (EOFError, OSError, ValueError, ssl.SSLError) as e:
            LOG.write(f"   conexión terminada: {e!r}\n")
        time.sleep(2)


if __name__ == "__main__":
    main()
