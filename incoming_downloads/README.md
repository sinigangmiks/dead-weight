# DEAD WEIGHT — Incoming Downloads Drop Folder

1. **`incoming_downloads/music/`**
   - Drop CC0 / OFL / royalty-free `.ogg`, `.mp3`, `.wav`, or `.zip` Mixtape albums here.
   - Run `python tools/sync_assets.py` to normalize tracks to `112 kbps 44.1 kHz` OGG inside `assets/music/albums/`, update `manifest.json`, and log licenses to `tools/journals/licenses/`.
2. **`incoming_downloads/raw_foley/`**
   - Optional: drop short phone recordings (`.wav`, `.m4a`, `.mp3`, `.ogg`) named with keywords (`chain`, `slap`, `slam`, `bell`, `cloth`, `scuff`, `tape`, `click`, or an exact cue ID like `wall_splat.wav`).
   - Run `python tools/build_sfx.py` to fuse them automatically with the 4-layer industrial DSP impacts.
3. **Do NOT drop sprites or images here.** All fighters, arenas, UI plates, icons, and fonts are 100% custom-generated for DEAD WEIGHT.
