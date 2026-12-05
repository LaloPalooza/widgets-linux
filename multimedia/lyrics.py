#!/usr/bin/env python3
"""Busca letras en LRCLIB (gratis, sin clave). Solo envía título, artista, álbum y duración."""
import argparse
import hashlib
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://lrclib.net/api"
AGENT = "lalo-widgets/1.0 (menu multimedia personal)"
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "lalo-widgets" / "letras"
JUNK = r"official|oficial|video|vídeo|audio|lyric|letra|visuali[sz]er|\bmv\b|\bhd\b|\b4k\b|remaster"


def clean(title, artist, url="", player=""):
    """Convierte títulos de YouTube o Spotify en (canción, artista)."""
    title = re.sub(rf"\s*[\(\[【][^\)\]】]*(?:{JUNK})[^\)\]】]*[\)\]】]", "", title, flags=re.I)
    title = re.sub(r"\s+-\s+[^-]*remaster[^-]*$", "", title, flags=re.I)
    artist = re.sub(r"\s*-\s*topic$|\s*vevo$|\s+official$", "", artist.strip(), flags=re.I)
    if "spotify" not in player.lower():
        title = re.sub(r"\s*\|.*$", "", title)
        title = re.sub(r"\s+-\s+youtube(\s+music)?$", "", title, flags=re.I)
        parts = re.split(r"\s+[-–—]\s+", title, maxsplit=1)
        if len(parts) == 2 and "music.youtube" not in url:
            artist, title = parts
    return title.strip(" \"'“”"), artist.strip()


def parse_lrc(text):
    lines = []
    for raw in (text or "").splitlines():
        stamps = re.match(r"^((?:\[\d+:\d+(?:\.\d+)?\])+)(.*)$", raw.strip())
        if not stamps:
            continue
        words = stamps.group(2).strip() or "♪"
        for m, s in re.findall(r"\[(\d+):(\d+(?:\.\d+)?)\]", stamps.group(1)):
            lines.append([round(int(m) * 60 + float(s), 2), words])
    return sorted(lines, key=lambda line: line[0])


def fold(text):
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", text)


def request(path, params):
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def pick(results, title, duration):
    """Elige el mejor resultado de la búsqueda sin aceptar canciones distintas."""
    wanted = fold(title)
    good = [r for r in results or [] if wanted and (wanted in fold(r.get("trackName")) or
            (fold(r.get("trackName")) and fold(r.get("trackName")) in wanted))]
    def distance(r):
        return abs((r.get("duration") or 0) - duration) if duration else 0
    synced = sorted((r for r in good if r.get("syncedLyrics") and distance(r) <= 10), key=distance)
    if synced:
        return synced[0]
    plain = sorted((r for r in good if r.get("plainLyrics")), key=distance)
    return dict(plain[0], syncedLyrics=None) if plain else None


def find(title, artist, album, duration):
    found = None
    if artist and duration:
        params = {"track_name": title, "artist_name": artist, "duration": duration}
        if album:
            params["album_name"] = album
        found = request("get", params)
    if not found:
        params = {"track_name": title}
        if artist:
            params["artist_name"] = artist
        found = pick(request("search", params), title, duration)
    if not found and artist:
        found = pick(request("search", {"q": f"{artist} {title}"}), title, duration)
    if not found:
        return {"status": "none", "synced": [], "plain": ""}
    if found.get("instrumental"):
        return {"status": "instrumental", "synced": [], "plain": ""}
    synced = parse_lrc(found.get("syncedLyrics"))
    plain = found.get("plainLyrics") or ""
    return {"status": "ok" if synced or plain else "none", "synced": synced, "plain": plain}


def main(argv=None):
    p = argparse.ArgumentParser()
    for name in ("title", "artist", "album", "url", "player", "key"):
        p.add_argument(f"--{name}", default="")
    p.add_argument("--duration", type=int, default=0)
    a = p.parse_args(argv)
    title, artist = clean(a.title, a.artist, a.url, a.player)
    cache = CACHE / (hashlib.sha1(f"{title}|{artist}|{a.duration}".encode()).hexdigest() + ".json")
    try:
        result = json.loads(cache.read_text())
    except (OSError, ValueError):
        if not title:
            result = {"status": "none", "synced": [], "plain": ""}
        else:
            try:
                result = find(title, artist, a.album, a.duration)
                CACHE.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(result))
            except (OSError, ValueError):
                result = {"status": "error", "synced": [], "plain": ""}
    print(json.dumps(dict(result, key=a.key)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
