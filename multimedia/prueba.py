"""Pruebas de letras con LRCLIB simulado (sin red) y parches sobre end-4."""
import contextlib, io, json, os, sys, tempfile
from pathlib import Path

os.environ["XDG_CACHE_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
import lyrics, parches

assert lyrics.clean("Banda X - Mi Canción (Official Video)", "BandaXVEVO", "https://youtube.com/watch?v=1", "Firefox") == ("Mi Canción", "Banda X")
assert lyrics.clean("Mi Canción", "Banda X - Topic", "https://music.youtube.com/w", "Firefox") == ("Mi Canción", "Banda X")
assert lyrics.clean("Mi Canción - 2011 Remaster", "Banda X", "", "Spotify") == ("Mi Canción", "Banda X")
assert lyrics.clean("Uno - Dos", "Banda X", "", "Spotify") == ("Uno - Dos", "Banda X")
assert lyrics.parse_lrc("[ar: x]\n[00:05.50] b\n[00:01.00][01:00.00] a\n[00:09.00]") == [[1.0, "a"], [5.5, "b"], [9.0, "♪"], [60.0, "a"]]
calls = []
def fake(path, params):
    calls.append(path)
    if path == "get":
        return None
    return [{"trackName": "Otra", "duration": 200, "syncedLyrics": "[00:01.00] no"},
            {"trackName": "Mi canción", "duration": 260, "syncedLyrics": "[00:01.00] lejos", "plainLyrics": "texto"},
            {"trackName": "Mi Cancion", "duration": 203, "syncedLyrics": "[00:01.00] línea de prueba"}]
lyrics.request = fake
def run():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        lyrics.main(["--title=Mi Canción", "--artist=Banda X", "--duration=200", "--key=k"])
    return json.loads(out.getvalue())
first = run()
assert first["status"] == "ok" and first["synced"] == [[1.0, "línea de prueba"]] and first["key"] == "k"
assert calls == ["get", "search"] and run() == first and len(calls) == 2   # segunda vez: caché
assert lyrics.pick([{"trackName": "Mi Canción", "duration": 260, "syncedLyrics": "x", "plainLyrics": "p"}], "Mi Canción", 200)["syncedLyrics"] is None
assert lyrics.pick([{"trackName": "Nada que ver", "plainLyrics": "p"}], "Mi Canción", 200) is None

root = Path(sys.argv[1])
for rel, fn in parches.ARCHIVOS.items():
    original = (root / rel).read_text()
    new = fn(original)
    assert new != original and fn(new) == new and parches.quitar(new) == original, rel
    print("parche ok:", rel)
print("TODO OK")
