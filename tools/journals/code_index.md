# DEAD WEIGHT — Code Index (Milestone 0)

## Project Config & Scenes
- `project.godot` — Godot 4.8-stable lock (`1280x720`, `canvas_items`, `expand`, `landscape`, `gl_compatibility`, `hdr_2d=false`, `msaa_2d=0`, `default_texture_filter=0`, `import_etc2_astc=true`, `keep_screen_on=true`, `quit_on_go_back=false`, `emulate_touch_from_mouse=false`).
- `export_presets.cfg` — `"Android ARM64"` preset (`com.xendo.deadweight`, `arm64-v8a=true`, `version/code=100`, `version/name="0.1.0"`, blank keystore credentials, adaptive + monochrome icons).
- `scenes/BootPlaceholder.tscn` — Minimal M0 main scene (`Control` + `ColorRect` + `Label`).

## Scripts (`scripts/`)
- `scripts/core/AppConfig.gd` — `APP_TITLE`, `PACKAGE_ID`, `APP_VERSION`, `VERSION_CODE`, `GODOT_VERSION_LOCK`, `GITHUB_OWNER`, `GITHUB_REPO`, `APK_PREFIX`, `TARGET_FPS`, `SAVE_SCHEMA_VERSION`.
- `scripts/core/GameProportions.gd` — Viewport, `FLOOR_Y`, fighter cell/scale (`128px` @ `2x` = `192px`), midground band, touch/safe-area minimums, 17-index LUT constants.

## Tools (`tools/`)
- `tools/build_launcher_icons.py` — Pillow generator for `icon.png`, `icon_192.png`, `icon_adaptive_fg.png`, `icon_adaptive_bg.png`, `icon_monochrome.png`.
- `tools/build_fonts.py` — Compiles `DW_IronStencil.ttf`, `DW_ImpactPixel.ttf`, `DW_LedgerUI.ttf` + `font_specimen_proof.png`.
- `tools/build_sfx.py` — Synthesizes 30 mono 16-bit 44.1 kHz PCM WAV cues (`.wav.import` `compress/mode=0`) + `sfx_waveform_proof.png` + `sfx_audition.html`.
- `tools/pack_sprites.py` — Pre-seeded 17-index LUT sprite packer (M1+).
- `tools/blender_render_fighter.py` — Pre-seeded headless Blender fighter renderer (M1+).
- `tools/sync_assets.py` — Incoming Mixtape OGG sync & `assets/music/albums/manifest.json` builder.
- `tools/verify_sprites.py` — Verifies `assets/sprites/verified/` dimensions, 17-index red encoding, and `.import` flags.
- `tools/audit_project.py` — Static Godot 4.8 guardrail auditor (`project.godot`, `export_presets.cfg`, version sync, banned tokens, `GH-121833`, WAV PCM `.import`, `addons/` empty, `data/*.json`).
- `tools/smoke_test.gd` — Headless `SceneTree` smoke test (34 assertions including `ORPHAN_NODE_COUNT=0`).
- `tools/make_report.py` — Generates `tools/journals/last_report.md` and `tools/journals/reports/M0_report.md`.
- `tools/local_verify.py` — Cross-platform 4-stage verifier (Stage 0–4) + automatic report generation.

## CI/CD & MCP
- `.github/workflows/ci_verify.yml` — Push/PR headless verification (`ubuntu-latest`, Godot `4.8-stable`).
- `.github/workflows/release_android.yml` — `v*.*.*` tag signed ARM64 APK + `.sha256` release pipeline (`build-tools;36.1.0`, `platforms;android-36`).
- `.agents/mcp_config.json` — Project-local disabled-by-default MCP templates (`serena`, `godot-antigravity-mcp`).
