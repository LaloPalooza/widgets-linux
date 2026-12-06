"""Prueba de parches por módulo: las 64 combinaciones aplican sobre un clon LIMPIO de end-4, quitar deja el archivo
idéntico y pasar de una combinación a otra da lo mismo que partir de cero.
Uso: python3 prueba_instalador.py RUTA/dots/.config"""
import itertools, sys
from pathlib import Path
import parches

root = Path(sys.argv[1])
textos = {rel: (root / rel).read_text() if (root / rel).exists() else "" for rel in parches.archivos(parches.MODULOS)}
con_parches = [m for m in parches.MODULOS if parches.MODULOS[m]]     # los que no parchean nada no cambian el resultado
combos = [set(c) for n in range(len(con_parches) + 1) for c in itertools.combinations(con_parches, n)]
for combo in combos:
    for rel, original in textos.items():
        nuevo = parches.aplicar(rel, original, combo)
        assert parches.quitar(nuevo) == original, (rel, combo)
        assert (nuevo != original) == any(rel in parches.MODULOS[m] for m in combo), (rel, combo)
        otro = combos[(combos.index(combo) * 7 + 3) % len(combos)]        # cambiar a otra combinación
        assert parches.aplicar(rel, nuevo, otro) == parches.aplicar(rel, original, otro), (rel, combo, otro)
print("INSTALADOR OK", len(combos), "combinaciones x", len(textos), "archivos")
