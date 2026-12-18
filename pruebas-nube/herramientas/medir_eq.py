"""Mide la respuesta real del filtro: tonos por effect_input.lalo_eq; graba el monitor de 'salida' enlazado a mano."""
import math, struct, subprocess, sys, time, wave
R = 48000
F = [20, 31, 45, 63, 90, 125, 180, 250, 355, 500, 710, 1000, 1400, 2000, 2800, 4000, 5600, 8000, 11000, 16000, 19000]
DUR = 0.4
m = []
for f in F:
    m += [0.1 * math.sin(2 * math.pi * f * i / R) for i in range(int(R * DUR))]
with wave.open("/tmp/barrido.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(R)
    w.writeframes(b"".join(struct.pack("<hh", int(s * 32767), int(s * 32767)) for s in m))
dest = sys.argv[1] if len(sys.argv) > 1 else "effect_input.lalo_eq"
rec = subprocess.Popen(["pw-record", "-P", "node.autoconnect=false", "-P", "node.name=medidor", "--rate", str(R),
                        "--channels", "1", "/tmp/grab.wav"])
time.sleep(0.6)
subprocess.run(["pw-link", "salida:monitor_FL", "medidor:input_MONO"])
time.sleep(0.3)
subprocess.run(["pw-play", "--target", dest, "/tmp/barrido.wav"])
time.sleep(0.5)
rec.terminate(); rec.wait()
with wave.open("/tmp/grab.wav") as w:
    raw = w.readframes(w.getnframes())
x = [v / 32767 for v in struct.unpack("<%dh" % (len(raw) // 2), raw)]
ini = next(i for i, v in enumerate(x) if abs(v) > 0.0005)
n = int(R * DUR)
for k, f in enumerate(F):
    seg = x[ini + k * n + n // 4: ini + k * n + 3 * n // 4]
    c = sum(v * math.cos(2 * math.pi * f * i / R) for i, v in enumerate(seg))
    s = sum(v * math.sin(2 * math.pi * f * i / R) for i, v in enumerate(seg))
    print(f"{f:6d} Hz  {20 * math.log10(max(2 * math.hypot(c, s) / len(seg), 1e-9) / 0.1):+6.2f} dB")
