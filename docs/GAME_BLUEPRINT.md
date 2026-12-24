# DEAD WEIGHT — Master Game Blueprint (`com.xendo.deadweight`)

## 1. Identity & Technical Lock
- **Title:** DEAD WEIGHT (Dead Ledger Universe)
- **Target:** Landscape Android (`1280x720` logical, `canvas_items` + `expand` supporting `16:9` and `20:9` `1600x720` on Galaxy A07 4G / MediaTek Helio G99).
- **Engine:** Godot `4.8-stable`, `gl_compatibility`, `hdr_2d=false`, `msaa_2d=0`, `default_texture_filter=0`, `import_etc2_astc=true`, `arm64-v8a=true`, `quit_on_go_back=false`, `emulate_touch_from_mouse=false`.
- **Asset Policy:** 100% custom-made fighters, arenas, UI plates, launcher icons, 3 bespoke TTF fonts, and 30 layered DSP WAV SFX. Only Mixtape OGG music (and optional user phone recordings in `incoming_downloads/raw_foley/`) are external.
- **Public GitHub Repo:** `dead-weight` must stay PUBLIC so Android `Updater.gd` can query GitHub Releases without 404s.

## 2. Core Autoloads (8 Single-Responsibility Singletons)
1. `SettingsManager.gd` (`user://settings.cfg`): Sub-1ms device config (`perf_overlay_mode`, `graphics_tier`, `quick_boot_to_title`, `auto_check_updates`, `reduced_screen_shake`, `micro_haptics`, audio volumes, `touch_layout`).
2. `PerfOverlay.gd`: Top `CanvasLayer` (`layer=120`, `PROCESS_MODE_ALWAYS`, `mouse_filter=IGNORE`), top-right safe area (`pad_t >= 44px`), 4 Hz updates, 60-sample `PackedFloat32Array` ring buffer (FPS, 1% Low, Avg/Peak ms, Jank >20ms / >33.3ms, 1-draw-call sparkline). Release-safe monitors ONLY (never `MEMORY_STATIC` or `OBJECT_ORPHAN_NODE_COUNT`).
3. `RosterDB.gd`: Loads/validates `data/roster.json`, `ledger_files.json`, `perks.json`, `progression.json`, `ultimates.json`; builds cached `17x1` LUT textures + P2 Cyan/Ice mirror shifts; resolves Rival VS quotes.
4. `SaveManager.gd`: 3-slot atomic saves (`slot_<id>.json.tmp` -> parse validate -> `.bak` -> rename), hard-blocked during `AdaptivePerfManager.combat_quarantine`, stores `xp_limiter`, `style_xp`, custom fighter build, and exposes `format_stat_clamped(cur, max_val)`.
5. `AudioManager.gd`: Single-owner Mixtape deck (hard-stop stale deck, cancel active tweens, Low-Pass `muffled`/`open` bus switch, `preview_start_sec` chorus jump) + preloaded mono PCM WAV SFX pool with 1-frame silent warmup tick on boot.
6. `AdaptivePerfManager.gd`: Mobile `Engine.max_fps = 60` cap, `LOW`/`BALANCED`/`HIGH` tiers, thermal step-down (>18ms for 3s), `combat_quarantine` flag.
7. `TransitionManager.gd`: Smart loading screen (`BOOT`, `VS_MATCH`, `PRACTICE`, `LOCKER`, `REMATCH_WIPE`, `POST_MATCH`), immediate backdrop purge, LAN ready barrier hook, `SubViewport.UPDATE_ONCE` modal freeze.
8. `Updater.gd`: Non-blocking GitHub Releases check, `.apk` + `.sha256` verification, VPN/Cloudflare WARP & Files-app install hints.

## 3. Scene Flow & BootHub
- **Main Scene:** `scenes/ui/BootHub.tscn` (`< 10` draw calls, zero fighter/arena/album loads, never auto-loads fighter saves). Controls: `ENTER GAME (>=48px)`, `UPDATES`, `SETTINGS`, `DIAGNOSTICS / CREDITS`.
- **TitleScreen:** `title_yard.webp`, active profile badge (`resize_font_to_fit`, `minimum_font_size=14`), live 2x starter fighter preview + 10-fighter LUT cycler, left menu stack (`PLAY LAN`, `ROSTER / LOCKER`, `PRACTICE / TUTORIAL`, `MIXTAPE`, `SETTINGS`, `UPDATES`).

## 4. Godot 4.8-stable Audit Guardrails
- Ban `GPUParticles2D` (silently fails on `gl_compatibility` mobile); use `CPUParticles2D` or batched `Node2D._draw()`.
- Ban `OS.alert()` (blocks on Android in 4.8) and standalone string comments (`GH-121833`).
- Force `compress/mode=0` (PCM) on combat `.wav.import` (overrides Godot 4.8 QOA default).
- Force `compress/mode=0`, `mipmaps/generate=false`, `fix_alpha_border=false` on all 17-index sprite strips and LUTs.
- CI `release_android.yml` must explicitly install `build-tools;36.1.0` and `platforms;android-36`.
- Keep `tools/journals/` and `tools/asset_catalog/` strictly outside `assets/`.

## 5. Milestone Roadmap
- **M0:** Toolchain gate, Repo/CI, Icons, Fonts/SFX build, `sync_assets.py`, `local_verify.py`, `make_report.py`.
- **M1 (`v0.1.0`):** 9-slice UI kit, starter rig, 5 local proofs, 8 autoloads, `BootHub`, `TitleScreen`, phone FPS/pacing/Updater check.
- **M2 (`v0.2.0`):** Integer `CombatSim`, 65 moves, 15 Ultimates, `CpuBot`, `.dwrep` Replays + Takeover, Balen-Abu Arena, Touch HUD + Layout Editor, Practice Lab & 5-Drill Tutorial.
- **M3 (`v0.3.0`):** `NetTransport` seam, `LanDiscovery` + 4-digit Room Code, 3-channel ENet Lockstep, Locker, Mixtape Modal, Fight Validator, Daily Personal XP Limiter.
- **M4 (`v1.0.0`):** 3-build sprites (`lean`/`balanced`/`heavy`), socket cosmetics, Stages 2-4, Case File Ladder, Bout-Slip share card, final audio/credit sync, `1.0.0` gate.
- **M5 (Parked):** Lightweight open-source UDP Room-Code Relay + 8-frame rollback on top of `NetTransport` and `CombatSim.pack_snapshot()`.
