#!/usr/bin/env python3
"""
DEAD WEIGHT - Incoming Mixtape Asset Sync & Manifest Builder.

Scans incoming_downloads/music/ for CC0/OFL/royalty-free audio tracks (.ogg, .mp3, .wav, .zip).
When ffmpeg is installed, transcodes non-OGG tracks to 112 kbps 44.1 kHz stereo OGG inside
assets/music/albums/. Always maintains a valid assets/music/albums/manifest.json and logs
any detected license files into tools/journals/licenses/.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
INCOMING_MUSIC = ROOT / "incoming_downloads" / "music"
OUT_ALBUMS = ROOT / "assets" / "music" / "albums"
MANIFEST_PATH = OUT_ALBUMS / "manifest.json"
LICENSES_DIR = ROOT / "tools" / "journals" / "licenses"
AUDIO_EXTS = {".ogg", ".mp3", ".wav", ".flac", ".m4a"}
LICENSE_NAMES = ("license", "copying", "credits", "readme")


def transcode_to_ogg(src: Path, dst: Path, ffmpeg: str) -> bool:
    cmd = [
        ffmpeg, "-y", "-i", str(src),
        "-ar", "44100", "-ac", "2",
        "-c:a", "libvorbis", "-b:a", "112k",
        str(dst),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    return res.returncode == 0 and dst.is_file()


def main() -> int:
    OUT_ALBUMS.mkdir(parents=True, exist_ok=True)
    LICENSES_DIR.mkdir(parents=True, exist_ok=True)

    ffmpeg = shutil.which("ffmpeg")
    copied = 0
    transcoded = 0
    licenses_logged = 0

    if INCOMING_MUSIC.is_dir():
        for item in sorted(INCOMING_MUSIC.iterdir()):
            if item.name.startswith(".") or item.name == ".gitkeep":
                continue

            if item.is_file() and item.suffix.lower() == ".zip":
                album_dir = OUT_ALBUMS / item.stem
                album_dir.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(item, "r") as zf:
                    for member in zf.namelist():
                        mpath = Path(member)
                        if mpath.is_dir():
                            continue
                        low = mpath.name.lower()
                        if any(k in low for k in LICENSE_NAMES) and mpath.suffix.lower() in {".txt", ".md", ""}:
                            target_lic = LICENSES_DIR / f"{item.stem}_{mpath.name}"
                            target_lic.write_bytes(zf.read(member))
                            licenses_logged += 1
                        elif mpath.suffix.lower() == ".ogg":
                            target_ogg = album_dir / mpath.name
                            if not target_ogg.exists():
                                target_ogg.write_bytes(zf.read(member))
                                copied += 1
                continue

            if item.is_file():
                low = item.name.lower()
                if any(k in low for k in LICENSE_NAMES) and item.suffix.lower() in {".txt", ".md", ""}:
                    shutil.copy2(item, LICENSES_DIR / item.name)
                    licenses_logged += 1
                elif item.suffix.lower() == ".ogg":
                    dst = OUT_ALBUMS / item.name
                    if not dst.exists():
                        shutil.copy2(item, dst)
                        copied += 1
                elif item.suffix.lower() in AUDIO_EXTS:
                    if ffmpeg:
                        dst = OUT_ALBUMS / f"{item.stem}.ogg"
                        if not dst.exists() and transcode_to_ogg(item, dst, ffmpeg):
                            transcoded += 1
                    else:
                        print(f"[sync_assets] SKIP {item.name}: ffmpeg not found on PATH")

    # Build manifest from all OGG tracks currently in assets/music/albums/
    tracks: List[Dict[str, object]] = []
    for ogg in sorted(OUT_ALBUMS.rglob("*.ogg")):
        rel = ogg.relative_to(ROOT).as_posix()
        album_name = ogg.parent.name if ogg.parent != OUT_ALBUMS else "single"
        tracks.append({
            "id": ogg.stem,
            "title": ogg.stem.replace("_", " ").title(),
            "album": album_name,
            "path": f"res://{rel}",
            "size_bytes": ogg.stat().st_size,
            "preview_start_sec": 0.0,
        })

    manifest = {
        "schema_version": 1,
        "track_count": len(tracks),
        "tracks": tracks,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(
        f"[sync_assets] OK: tracks={len(tracks)} copied={copied} "
        f"transcoded={transcoded} licenses={licenses_logged} "
        f"manifest={MANIFEST_PATH.relative_to(ROOT).as_posix()}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
