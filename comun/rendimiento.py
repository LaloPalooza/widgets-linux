#!/usr/bin/env python3
"""Modo rendimiento de la colección (interruptor de Ajustes).

    rendimiento.py on       modo optimizado (como en la ASUS): vidrio prerenderizado, refrescos más lentos
    rendimiento.py off      modo normal (la ZBook): desenfoque en vivo de Hyprland, refrescos más rápidos
    rendimiento.py estado   imprime on u off

Solo cambia lo que genera carga; los módulos instalados no cambian. Escribe ~/.config/lalo-widgets/modo (lo vigilan el
QML y los servicios de Python) y cambia en ~/.config/hypr/custom/rules.lua las reglas de desenfoque de las capas
(líneas «-- lalo» de quickshell:…), las mismas que pone parches.reglas para cada modo. Luego `hyprctl reload`.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
MODO = CONFIG / "lalo-widgets/modo"
REGLAS = CONFIG / "hypr/custom/rules.lua"
MARCA = "-- lalo"
CAPAS = ["lalo-.*", "sidebarLeft", "sidebarRight", "bar", "verticalBar"]     # igual que parches._reglas_capas
LINEA = re.compile(r'^hl\.layer_rule\(\{ match = \{ namespace = "quickshell:(?P<ns>[^"]+)" \}, '
                   r'(?P<k>blur|ignore_alpha|xray|no_anim) = [^ ]+ \}\) ' + re.escape(MARCA) + r"$")


def reglas_capas(modo):
    """Copia de parches._reglas_capas (prueba_rendimiento.py comprueba que coinciden)."""
    base = [("blur", "false")] if modo != "normal" else [("blur", "true"), ("ignore_alpha", "0.05")]
    return [("lalo-.*", base + [("xray", "false"), ("no_anim", "true")]),
            ("sidebarLeft", base + [("xray", "false")]),
            ("sidebarRight", base + [("xray", "false")]),
            ("bar", base), ("verticalBar", base)]


def lineas(modo):
    return [f'hl.layer_rule({{ match = {{ namespace = "quickshell:{ns}" }}, {k} = {v} }}) {MARCA}'
            for ns, reglas in reglas_capas(modo) for k, v in reglas]


def cambiar_reglas(texto, modo):
    """Sustituye el bloque de reglas de capas por el del modo, en el mismo lugar. Sin bloque: texto igual."""
    renglones = texto.split("\n")
    propios = [i for i, r in enumerate(renglones) if (m := LINEA.match(r)) and m["ns"] in CAPAS]
    if not propios:
        return texto
    primero = propios[0]
    quedan = [r for i, r in enumerate(renglones) if i not in set(propios)]
    return "\n".join(quedan[:primero] + lineas(modo) + quedan[primero:])


def escribir(ruta, texto):
    tmp = ruta.with_name(ruta.name + ".tmp")
    tmp.write_text(texto)
    os.replace(tmp, ruta)


def main(argv):
    orden = argv[1] if len(argv) > 1 else "estado"
    if orden == "estado":
        try:
            print("off" if MODO.read_text().strip() == "normal" else "on")
        except OSError:
            print("on")
        return 0
    if orden not in ("on", "off"):
        print(__doc__, file=sys.stderr)
        return 2
    modo = "optimizado" if orden == "on" else "normal"
    MODO.parent.mkdir(parents=True, exist_ok=True)
    escribir(MODO, modo + "\n")
    cambio = False
    if REGLAS.exists():
        antes = REGLAS.read_text()
        despues = cambiar_reglas(antes, modo)
        if despues != antes:
            escribir(REGLAS, despues)
            cambio = True
    if cambio and os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        subprocess.run(["hyprctl", "reload"], capture_output=True, timeout=10)
    print(f"modo {modo}" + (" (reglas de desenfoque de Hyprland cambiadas)" if cambio else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
