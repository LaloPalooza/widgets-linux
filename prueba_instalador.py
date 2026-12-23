"""Prueba de parches por módulo: todas las combinaciones aplican sobre un clon LIMPIO de end-4, quitar deja el archivo
idéntico y pasar de una combinación a otra da lo mismo que partir de cero. Por archivo, modo optimizado: todas las
combinaciones de los módulos que lo tocan; modo normal: de hasta 2 módulos y la completa (solo cambian las reglas de desenfoque).
Uso: python3 prueba_instalador.py RUTA/dots/.config"""
import itertools, sys
from pathlib import Path
import parches

root = Path(sys.argv[1])
textos = {rel: (root / rel).read_text() if (root / rel).exists() else "" for rel in parches.archivos(parches.MODULOS)}
con_parches = [m for m in parches.MODULOS if parches.MODULOS[m]]     # los que no parchean nada no cambian el resultado
# Por archivo: todas las combinaciones de los módulos que lo tocan (con 18 módulos, 2^18 combinaciones globales ya no
# caben). Que los demás módulos no lo cambian se comprueba aparte, así que equivale a probar todas las globales.
total = 0
for rel, original in textos.items():
    tocan = [m for m in con_parches if rel in parches.MODULOS[m]]
    ajenos = set(con_parches) - set(tocan)
    todas = [set(c) for n in range(len(tocan) + 1) for c in itertools.combinations(tocan, n)]
    for modo, combos in (("optimizado", todas), ("normal", [c for c in todas if len(c) <= 2] + [set(tocan)])):
        parches.MODO = modo
        for i, combo in enumerate(combos):
            otro = combos[(i * 7 + 3) % len(combos)]        # cambiar a otra combinación
            nuevo = parches.aplicar(rel, original, combo)
            assert parches.quitar(nuevo) == original, (modo, rel, combo)
            assert (nuevo != original) == bool(combo), (modo, rel, combo)
            assert parches.aplicar(rel, nuevo, otro) == parches.aplicar(rel, original, otro), (modo, rel, combo, otro)
            if i % 5 == 0:                                  # los módulos que no tocan el archivo no lo cambian
                assert parches.aplicar(rel, original, combo | ajenos) == nuevo, (modo, rel, combo, "ajenos")
        total += len(combos)
# Cambiar de modo solo cambia las reglas de Hyprland
completo = set(con_parches)
for rel, original in textos.items():
    parches.MODO = "normal"; n = parches.aplicar(rel, original, completo)
    parches.MODO = "optimizado"; o = parches.aplicar(rel, original, completo)
    assert (n != o) == (rel == "hypr/custom/rules.lua"), rel
print("INSTALADOR OK", total, "combinaciones por archivo (2 modos),", len(textos), "archivos,", len(con_parches), "módulos")
