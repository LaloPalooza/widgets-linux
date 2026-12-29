#!/usr/bin/env python3
"""fondos.py en Windows: el de Linux; solo cambia cómo sabe qué tanto del escritorio está tapado."""
import sys
import time

import tubo

m = tubo.original("quickshell/lalo-fondos/fondos.py")
m.json_de = lambda cmd: tubo.pide(op="hyprctl", que=cmd[-1])


def eventos():
    while True:
        time.sleep(1.5)
        yield ""


m.eventos_hyprland = eventos
if __name__ == "__main__":
    sys.exit(m.main(sys.argv[1:]))
