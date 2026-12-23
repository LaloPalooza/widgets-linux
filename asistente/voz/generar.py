#!/usr/bin/env python3
"""Genera, UNA sola vez, las grabaciones para entrenar la voz de Luna con ElevenLabs (voz «Marlene»).

Uso: python3 generar.py SALIDA        (SALIDA/wavs/*.wav + SALIDA/metadata.csv, formato LJSpeech para Piper)
La clave la pone el proxy del entorno de la nube (o ELEVENLABS_API_KEY). Si un archivo ya existe, no se vuelve a pedir
(no gasta créditos dos veces). Audio: PCM 22 050 Hz, mono, 16 bits (lo que usa Piper «medium»).
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

VOZ = "JYyJjNPfmNJdaby8LdZs"          # Marlene - Melodic, Pleasant and Bright (mexicana)
MODELO = "eleven_multilingual_v2"
AJUSTES = {"stability": 0.6, "similarity_boost": 0.8, "style": 0.0, "use_speaker_boost": True}
CLAVE = os.environ.get("ELEVENLABS_API_KEY", "proxy-injected")


def frases(archivo):
    return [l.strip() for l in Path(archivo).read_text().splitlines() if l.strip() and not l.startswith("#")]


def pedir(texto):
    cuerpo = json.dumps({"text": texto, "model_id": MODELO, "voice_settings": AJUSTES, "seed": 7}).encode()
    pedido = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{VOZ}?output_format=pcm_22050", data=cuerpo,
        headers={"xi-api-key": CLAVE, "Content-Type": "application/json"})
    for intento in range(4):
        try:
            return urllib.request.urlopen(pedido, timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or intento == 3:
                raise
            time.sleep(5 * (intento + 1))


def main():
    salida = Path(sys.argv[1])
    (salida / "wavs").mkdir(parents=True, exist_ok=True)
    lista = frases(Path(__file__).with_name("frases.txt"))
    filas = []
    for i, texto in enumerate(lista, 1):
        nombre = f"luna_{i:04d}"
        wav = salida / "wavs" / f"{nombre}.wav"
        if not wav.exists():
            pcm = pedir(texto)
            with wave.open(str(wav), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(22050)
                w.writeframes(pcm)
            print(f"{i}/{len(lista)} {texto[:60]}", flush=True)
        filas.append(f"{nombre}|{texto}")
    (salida / "metadata.csv").write_text("\n".join(filas) + "\n")
    print("listo:", len(filas), "frases")


if __name__ == "__main__":
    main()
