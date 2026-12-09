"""Pista de prueba sintetizada (sin material de terceros): acordes, bajo, batería y arpegio.
Uso: python pista.py salida.wav"""
import sys
import numpy as np

SR = 48000
BPM = 100
BEAT = 60 / BPM
BARS = 32                      # ~77 s
N = int(SR * BEAT * 4 * BARS)
t = np.arange(N) / SR
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)

def hz(m): return 440 * 2 ** ((m - 69) / 12)

def env(n, a=0.01, d=0.2, s=0.6, r=0.3):
    e = np.ones(n) * s
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na)
    e[na:na + nd] = np.linspace(1, s, nd)
    if nr < n: e[-nr:] *= np.linspace(1, 0, nr)
    return e

def add(buf, start, sig, pan=0.0, gain=1.0):
    i = int(start * SR); j = min(N, i + len(sig))
    if i >= N: return
    L[i:j] += sig[:j - i] * gain * (1 - pan) / 2 * 2 ** 0.5
    R[i:j] += sig[:j - i] * gain * (1 + pan) / 2 * 2 ** 0.5

def saw(f, n):
    x = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * k * x) / k for k in range(1, 12))

prog = [(57, [0, 3, 7]), (53, [0, 4, 7]), (48, [0, 4, 7]), (55, [0, 4, 7])]   # Am F C G
bar = BEAT * 4
for b in range(BARS):
    root, chord = prog[b % 4]
    s0 = b * bar
    n = int(bar * SR)
    # pad
    pad = sum(saw(hz(root + 12 + iv), n) for iv in chord) * env(n, 0.3, 0.5, 0.7, 0.4)
    pad = np.convolve(pad, np.ones(24) / 24, mode="same")            # suaviza agudos
    add(L, s0, pad, pan=-0.2, gain=0.05)
    # bajo
    for q in range(8):
        nn = int(BEAT / 2 * SR)
        f = hz(root - 12 + (7 if q in (3, 7) else 0))
        x = np.arange(nn) / SR
        sig = (np.sin(2 * np.pi * f * x) + 0.4 * np.sin(4 * np.pi * f * x)) * env(nn, 0.005, 0.1, 0.5, 0.05)
        add(L, s0 + q * BEAT / 2, sig, gain=0.28)
    # arpegio (desde el compás 8)
    if b >= 8:
        notes = [root + 24 + chord[k % 3] + (12 if k >= 3 else 0) for k in range(6)] + [root + 24 + chord[1] + 12, root + 24 + chord[2]]
        for q, m in enumerate(notes * 2):
            nn = int(BEAT / 4 * SR)
            x = np.arange(nn) / SR
            sig = np.sign(np.sin(2 * np.pi * hz(m) * x)) * 0.5 + np.sin(2 * np.pi * hz(m) * x)
            add(L, s0 + q * BEAT / 4, sig * env(nn, 0.002, 0.08, 0.3, 0.05), pan=0.5 if q % 2 else -0.5, gain=0.06)
    # batería (desde el compás 4)
    if b >= 4:
        for q in range(4):
            st = s0 + q * BEAT
            nn = int(0.35 * SR); x = np.arange(nn) / SR
            if q in (0, 2):  # bombo
                f = 50 + 90 * np.exp(-x * 30)
                add(L, st, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 9), gain=0.6)
            else:            # caja
                sn = rng.standard_normal(nn) * np.exp(-x * 18) + 0.5 * np.sin(2 * np.pi * 190 * x) * np.exp(-x * 25)
                add(L, st, sn, gain=0.22)
            for h in range(2):   # charles
                nh = int(0.06 * SR)
                hh = np.diff(rng.standard_normal(nh + 1)) * np.exp(-np.arange(nh) / SR * 70)
                add(L, st + h * BEAT / 2, hh, pan=0.3, gain=0.12)

mix = np.stack([L, R], 1)
mix /= np.abs(mix).max() * 1.12
fade = int(2 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
import wave
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("ok", round(N / SR, 1), "s")
