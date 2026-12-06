"""Prueba de parches por módulo: todas las combinaciones aplican sobre un clon LIMPIO de end-4, quitar deja el archivo
idéntico y pasar de una combinación a otra da lo mismo que partir de cero. Modo optimizado: todas las combinaciones;
modo normal: de hasta 2 módulos y la completa (solo cambian las reglas de desenfoque).
Uso: python3 prueba_instalador.py RUTA/dots/.config"""
import itertools, sys
from pathlib import Path
import parches

root = Path(sys.argv[1])
textos = {rel: (root / rel).read_text() if (root / rel).exists() else "" for rel in parches.archivos(parches.MODULOS)}
con_parches = [m for m in parches.MODULOS if parches.MODULOS[m]]     # los que no parchean nada no cambian el resultado
todas = [set(c) for n in range(len(con_parches) + 1) for c in itertools.combinations(con_parches, n)]
total = 0
for modo, combos in (("optimizado", todas), ("normal", [c for c in todas if len(c) <= 2] + [set(con_parches)])):
    parches.MODO = modo
    for i, combo in enumerate(combos):
        otro = combos[(i * 7 + 3) % len(combos)]        # cambiar a otra combinación
        for rel, original in textos.items():
            nuevo = parches.aplicar(rel, original, combo)
            assert parches.quitar(nuevo) == original, (modo, rel, combo)
            assert (nuevo != original) == any(rel in parches.MODULOS[m] for m in combo), (modo, rel, combo)
            assert parches.aplicar(rel, nuevo, otro) == parches.aplicar(rel, original, otro), (modo, rel, combo, otro)
    total += len(combos)
# Cambiar de modo solo cambia las reglas de Hyprland
completo = set(con_parches)
for rel, original in textos.items():
    parches.MODO = "normal"; n = parches.aplicar(rel, original, completo)
    parches.MODO = "optimizado"; o = parches.aplicar(rel, original, completo)
    assert (n != o) == (rel == "hypr/custom/rules.lua"), rel
print("INSTALADOR OK", total, "combinaciones (2 modos) x", len(textos), "archivos")
