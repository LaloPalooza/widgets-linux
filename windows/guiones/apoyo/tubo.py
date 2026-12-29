"""Hablar con la interfaz desde un guion (tubo con nombre)."""
import json
import os
import time


def pide(**d):
    for _ in range(20):
        try:
            with open("\\\\.\\pipe\\" + os.environ["LALO_TUBO"], "r+b", buffering=0) as f:
                f.write((json.dumps(d) + "\n").encode())
                return json.loads(f.readline() or b"null")
        except OSError:
            time.sleep(0.1)
    raise OSError("la interfaz no responde")


def original(ruta):
    """El guion de Linux que vive en la carpeta de configuración, como módulo."""
    import importlib.util
    import sys
    p = os.path.join(os.environ["XDG_CONFIG_HOME"], ruta)
    sys.path.insert(0, os.path.dirname(p))
    e = importlib.util.spec_from_file_location("original_" + os.path.basename(p)[:-3], p)
    m = importlib.util.module_from_spec(e)
    e.loader.exec_module(m)
    return m
