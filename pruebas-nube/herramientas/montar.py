"""Copia desechable de end-4 con la colección instalada (solo para pruebas en el contenedor).
Uso: python3 -I montar.py REPO END4_DOTS DESTINO_HOME"""
import shutil, sys
from pathlib import Path

repo, dots, home = (Path(a) for a in sys.argv[1:4])
sys.path.insert(0, str(repo))
import parches  # noqa: E402

cfg = home / ".config"
if cfg.exists():
    shutil.rmtree(cfg)
shutil.copytree(dots / ".config", cfg, symlinks=True)

ii = cfg / "quickshell/ii/modules/ii"
lw = cfg / "lalo-widgets"
lw.mkdir(parents=True, exist_ok=True)
copias = {
    "comun": ii / "lalo",
    "ecualizador/qml": ii / "ecualizador",
    "multimedia/qml": ii / "multimedia",
    "terminal/qml": ii / "terminal",
    "ajustes/qml": ii / "ajustes",
    "sistema/qml": ii / "sistema",
    "fotos/qml": ii / "fotos",
    "ola/qml": ii / "ola",
    "tareas/qml": ii / "tareas",
}
for src, dst in copias.items():
    dst.mkdir(parents=True, exist_ok=True)
    for f in (repo / src).glob("*.qml"):
        if f.name != "DesktopWidget.qml" and f.name.endswith("DesktopWidget.qml"):   # ya no se instalan
            continue
        shutil.copy2(f, dst / f.name)
for f in ("ecualizador/eq.py", "ecualizador/rta.py", "multimedia/lyrics.py", "terminal/term.py", "sistema/sistema.py", "ventanas/ventanas.sh", "fotos/fotos.py", "ola/ola-cava.conf", "tareas/tareas.py"):
    shutil.copy2(repo / f, lw / Path(f).name)
shutil.copy2(repo / "ventanas/lalo-ventanas.lua", cfg / "hypr/custom/lalo-ventanas.lua")
(lw / "ventanas").write_text("clasicas\n")

for rel, fn in parches.ARCHIVOS.items():
    p = cfg / rel
    p.write_text(fn(p.read_text() if p.exists() else ""))
    print("parche", rel)
