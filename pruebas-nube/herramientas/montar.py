"""Copia desechable de end-4 con la colección instalada (solo para pruebas en el contenedor).
Uso: python3 -I montar.py REPO END4_DOTS DESTINO_HOME [módulo,módulo…]   (sin lista: todos)"""
import shutil, sys
from pathlib import Path

repo, dots, home = (Path(a) for a in sys.argv[1:4])
solo = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
sys.path.insert(0, str(repo))
import parches  # noqa: E402

cfg = home / ".config"
if cfg.exists():
    shutil.rmtree(cfg)
shutil.copytree(dots / ".config", cfg, symlinks=True)

import glob, instalar  # noqa: E402
lw = cfg / "lalo-widgets"
lw.mkdir(parents=True, exist_ok=True)
for modulo, copias in instalar.COPIAS.items():      # las mismas copias que hace el instalador
    if solo and modulo not in solo:
        continue
    for origen, destino in copias:
        for f in sorted(glob.glob(str(repo / origen))):
            f = Path(f)
            if f.name != "DesktopWidget.qml" and f.name.endswith("DesktopWidget.qml"):   # ya no se instalan
                continue
            d = cfg / destino
            d = d / f.name if destino.endswith("/") else d
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, d)
(lw / "ventanas").write_text("clasicas\n")

for rel, fn in parches.ARCHIVOS.items():
    p = cfg / rel
    t = p.read_text() if p.exists() else ""
    if solo and rel not in parches.archivos([m for m in parches.MODULOS if m in solo]):
        continue
    p.write_text(parches.aplicar(rel, t, solo) if solo else fn(t))
    print("parche", rel)
