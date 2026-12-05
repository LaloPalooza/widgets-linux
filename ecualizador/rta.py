#!/usr/bin/env python3
"""Analizador de espectro en tiempo real (RTA) del audio que sale, ya ecualizado.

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
CENTERS = [20, 25, 31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250,
           1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000, 20000]


def edges():
    """Rango de bins de cada tercio de octava (al menos uno)."""
    step = RATE / SIZE
    result = []
    for fc in CENTERS:
        lo = int(round(fc / 2 ** (1 / 6) / step))
        hi = int(round(fc * 2 ** (1 / 6) / step))
        result.append((max(1, lo), max(lo + 1, hi + 1)))
    return result


def analyzer(window=np.hanning(SIZE)):
    bins = edges()
    scale = (window.sum() / 2) ** 2 * 1.5        # seno a escala completa = 0 dBFS
    def bands(block):
        power = np.abs(np.fft.rfft(block * window)) ** 2 / scale
        return np.array([10 * np.log10(max(power[a:b].sum(), 1e-12)) for a, b in bins])
    return bands


def main():
    command = ["pw-record", "--raw", "--rate", str(RATE), "--channels", "2", "--format", "f32",
               "-P", "{ stream.capture.sink=true node.name=lalo-rta media.name=RTA node.dont-reconnect=false }", "-"]
    try:
        source = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        print(json.dumps({"error": "Falta pw-record (pipewire)"}), flush=True)
        return
    bands = analyzer()
    ring = np.zeros(SIZE, dtype=np.float32)
    shown = np.full(len(CENTERS), FLOOR)
    peaks, held = shown.copy(), np.zeros(len(CENTERS))
    chunk = HOP * 2 * 4
    try:
        while True:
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
