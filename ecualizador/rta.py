#!/usr/bin/env python3
"""Analizador de espectro en tiempo real (RTA) del audio que sale, ya ecualizado (enlace manual: ver connect()).

Lee el monitor de la salida por defecto con pw-record y escribe una línea JSON por cuadro (25 por segundo):
{"bands": [dBFS x31], "peaks": [dBFS x31]} en tercios de octava ISO de 20 Hz a 20 kHz.
Solo lee audio; no cambia nada. Necesita numpy (viene en el venv de end-4).
"""
import json
import subprocess
import sys
import time

try:
    import numpy as np
except ImportError:
    print(json.dumps({"error": "Falta numpy (venv de end-4)"}), flush=True)
    sys.exit(1)

RATE, SIZE, FPS = 48000, 8192, 25
HOP = RATE // FPS
FLOOR = -90.0
FALL = 24.0 / FPS            # dB por cuadro al bajar (24 dB/s)
HOLD, PEAK_FALL = 1.5, 12.0 / FPS
NODE = "lalo-rta"
CENTERS = [20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250,
           1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000, 20000]


LONG, SPLIT = 32768, 250      # graves (< 250 Hz) con ventana larga: 1.5 Hz por bin


def edges(size):
    """Rango de bins [a, b) de cada tercio de octava: bandas contiguas, sin bins repetidos."""
    step = RATE / size
    result = []
    for fc in CENTERS:
        lo = int(round(fc / 2 ** (1 / 6) / step))
        hi = int(round(fc * 2 ** (1 / 6) / step))
        result.append((max(1, lo), max(lo + 1, hi)))
    return result


def analyzer():
    """Graves con FFT de 32768 muestras (con 8192 un tono de 31 Hz encendía tres bandas) y el resto con 8192."""
    plans = []
    for size in (LONG, SIZE):
        window = np.hanning(size)
        plans.append((size, window, (window.sum() / 2) ** 2 * 1.5, edges(size)))   # seno a escala completa = 0 dBFS
    def bands(block):
        out = []
        for size, window, scale, bins in plans:
            power = np.abs(np.fft.rfft(block[-size:] * window)) ** 2 / scale
            out.append([10 * np.log10(max(power[a:b].sum(), 1e-12)) for a, b in bins])
        return np.array([out[0][i] if fc < SPLIT else out[1][i] for i, fc in enumerate(CENTERS)])
    return bands


def default_sink():
    """Nombre de la salida por defecto (la tarjeta, no el filtro del ecualizador)."""
    try:
        dump = json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=3).stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    for obj in dump:
        if (obj.get("props") or {}).get("metadata.name") == "default":
            for item in obj.get("metadata") or []:
                if item.get("key") == "default.audio.sink":
                    return (item.get("value") or {}).get("name")
    return None


def ports(direction, node):
    try:
        out = subprocess.run(["pw-link", direction], capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [l.strip() for l in out.splitlines() if l.strip().startswith(node + ":")]


def connect(sink, old=None):
    """Enlaza a mano el monitor de la tarjeta con el analizador. Con conexión automática, WirePlumber
    desvía la captura del monitor a la entrada del ecualizador (filter.smart) y se vería el audio sin ecualizar."""
    if old:
        fuente = "effect_output." + old.split(".", 1)[1] if old.startswith("effect_input.") else old
        for out in ports("-o", fuente):
            if ":monitor_" in out or ":output_" in out:
                for inp in ports("-i", NODE):
                    subprocess.run(["pw-link", "-d", out, inp], capture_output=True, timeout=3)
    if sink.startswith("effect_input."):         # eligió el propio filtro como salida: leer lo que sale de él
        outs = [p for p in ports("-o", "effect_output." + sink.split(".", 1)[1]) if ":output_" in p]
    else:
        outs = [p for p in ports("-o", sink) if ":monitor_" in p]
    ins = ports("-i", NODE)
    if not outs or not ins:
        return False
    for k, inp in enumerate(ins):
        subprocess.run(["pw-link", outs[min(k, len(outs) - 1)], inp], capture_output=True, timeout=3)
    return True


def main():
    command = ["pw-record", "--raw", "--rate", str(RATE), "--channels", "2", "--format", "f32",
               "-P", f"{{ node.autoconnect=false node.name={NODE} media.name=RTA }}", "-"]
    try:
        source = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        print(json.dumps({"error": "Falta pw-record (pipewire)"}), flush=True)
        return
    bands = analyzer()
    ring = np.zeros(LONG, dtype=np.float32)
    shown = np.full(len(CENTERS), FLOOR)
    peaks, held = shown.copy(), np.zeros(len(CENTERS))
    chunk = HOP * 2 * 4
    linked, count = None, 1
    for _ in range(30):                               # sin enlace no llega audio y read() esperaría
        sink = default_sink()
        if sink and connect(sink):
            linked = sink
            break
        time.sleep(0.1)
    if not linked:
        source.terminate()
        print(json.dumps({"error": "No se encontró la salida de audio"}), flush=True)
        return
    try:
        while True:
            if count % (FPS * 2) == 0:                    # cada 2 s: ¿cambió la salida por defecto?
                sink = default_sink()
                if sink and sink != linked and connect(sink, linked):
                    linked = sink
            count += 1
            raw = source.stdout.read(chunk)
            if not raw or len(raw) < chunk:
                break
            frame = np.frombuffer(raw, dtype="<f4").reshape(-1, 2).mean(axis=1)
            ring = np.concatenate((ring[HOP:], frame))
            level = np.maximum(np.nan_to_num(bands(ring), nan=FLOOR, posinf=0.0, neginf=FLOOR), FLOOR)
            shown = np.maximum(level, shown - FALL)          # sube al instante, baja suave
            now = time.monotonic()
            rising = shown >= peaks
            peaks = np.where(rising, shown, np.where(now - held > HOLD, np.maximum(shown, peaks - PEAK_FALL), peaks))
            held = np.where(rising, now, held)
            print(json.dumps({"bands": [round(v, 1) for v in shown.tolist()],
                              "peaks": [round(v, 1) for v in peaks.tolist()]}), flush=True)
    except (BrokenPipeError, KeyboardInterrupt):
        pass
    finally:
        source.terminate()
    if source.wait() not in (0, -15):
        try:
            print(json.dumps({"error": "No se pudo leer el audio de salida"}), flush=True)
        except BrokenPipeError:
            pass


if __name__ == "__main__":
    main()
