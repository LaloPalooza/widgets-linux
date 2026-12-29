"""Audio que sale por la bocina (WASAPI loopback). En silencio Windows no entrega nada: se rellena con ceros."""
import threading
import time

import numpy as np


class Captura:
    def __init__(self):
        import pyaudiowpatch as pa
        self.pa, self.lib, self.buf, self.c, self.nombre = pa, None, np.zeros(0, np.float32), threading.Lock(), None
        self.abrir()
        self.reloj, self.revisa = time.monotonic(), time.monotonic()

    def abrir(self):
        self.cerrar()
        self.lib = self.pa.PyAudio()
        d = self.lib.get_default_wasapi_loopback()
        self.nombre, self.hz, self.can = d["name"], int(d["defaultSampleRate"]), int(d["maxInputChannels"])

        def llega(datos, _n, _t, _s):
            x = np.frombuffer(datos, np.float32).reshape(-1, self.can)[:, :2].mean(axis=1)
            with self.c:
                self.buf = np.concatenate((self.buf, x))[-self.hz:]
            return None, self.pa.paContinue
        self.st = self.lib.open(format=self.pa.paFloat32, channels=self.can, rate=self.hz, input=True, input_device_index=d["index"],
                                frames_per_buffer=512, stream_callback=llega)

    def cerrar(self):
        if self.lib:
            try:
                self.st.close()
            except (OSError, AttributeError):
                pass
            self.lib.terminate()

    def leer(self, seg):
        """Bloque mono de `seg` segundos, al ritmo del reloj."""
        self.reloj = max(self.reloj + seg, time.monotonic() - 0.2)
        time.sleep(max(0, self.reloj - time.monotonic()))
        if time.monotonic() - self.revisa > 5:              # ¿cambió la salida (audífonos, bocina)?
            self.revisa = time.monotonic()
            if not self.st.is_active():
                self.abrir()
            else:
                lib = self.pa.PyAudio()
                try:
                    if lib.get_default_wasapi_loopback()["name"] != self.nombre:
                        self.abrir()
                except (OSError, LookupError):
                    pass
                finally:
                    lib.terminate()
        n = int(self.hz * seg)
        with self.c:
            x, self.buf = self.buf[:n], self.buf[n:]
            if len(self.buf) > n * 3:                       # si se atrasó, saltar a lo más nuevo
                self.buf = self.buf[-n:]
        return np.concatenate((x, np.zeros(n - len(x), np.float32))) if len(x) < n else x
