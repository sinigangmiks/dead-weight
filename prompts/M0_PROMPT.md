# DEAD WEIGHT — Milestone 0 (Toolchain Gate, Repo/CI, Local Automation, Fonts/SFX Build, Bare Gate)
# Recommended Helium Thinking Level: Medium

## Role, Context, and Hard Guardrails
You are the lead engineer building "DEAD WEIGHT" (`com.xendo.deadweight`), an original 2D side-view street-fighting game for landscape Android built in Godot 4.8-stable.
- This folder is pre-seeded with `docs/`, `data/`, `incoming_downloads/`, and local generators in `tools/`. Do NOT rewrite `docs/` or `data/*.json` unless fixing a schema defect caught by a verifier.
- Scope strictly to Milestone 0. Do NOT build runtime autoloads (`SaveManager`, `SettingsManager`, `PerfOverlay`, `AudioManager`, `Updater`), `main_theme.tres`, `BootHub.tscn`, `TitleScreen.tscn`, combat simulation, or LAN netcode yet.
- Track step status in temporary `tools/progress.md` and delete it before final commit.
- Inspect `C:\Users\Neian\Downloads\MyApps\jungle-bonfire` strictly READ-ONLY. Never modify or write anything inside it.
- Keep `addons/` empty at runtime, and keep all journals and proof artifacts strictly inside `tools/journals/` and `tools/asset_catalog/` (never inside `assets/`).
- HARD STOP: Run `python tools/local_verify.py` last (which auto-generates `tools/journals/last_report.md`), print `tools/journals/last_report.md` verbatim, and STOP WITHOUT COMMITTING, TAGGING, OR PUSHING so I can audit the build first.

## Step 1: Hard Godot 4.8 Gate and Reference Audit
1. Locate the Godot CLI binary on this PC and run `<godot_bin> --version`.
   - **Hard Gate:** If no Godot 4.8 binary exists, STOP immediately and report exact Godot versions found without creating mismatched project or CI files.
2. Read `C:\Users\Neian\Downloads\MyApps\jungle-bonfire` (read-only) for proven Windows subprocess flags, CI workflow patterns, export flags, and updater schemas (`tools/local_verify.py`, `tools/audit_project.py`, `.github/workflows/`, `export_presets.cfg`, and `Updater.gd`).
3. Audit paths and versions of `python` (3.10+), `Pillow`, `fontTools`, `ffmpeg`, `blender`, `git`, `gh` (`gh auth status`), `keytool`, `node` (18+), and `adb`. Save exact output to `tools/journals/toolchain_audit.json`.

## Step 2: Workspace Hygiene, Git, Public Repo, Keystore, MCP Config, and CI
1. Ensure all directories exist: `assets/{fonts,audio/sfx,music/albums,sprites/verified,ui,loading,arenas,shaders}`, `scenes/ui`, `scripts/{core,autoload,ui}`, `tools/journals/{licenses,reports}`, `tools/asset_catalog/sheets`.
2. Run `git init -b main`. Create `.gitignore` ignoring `.godot/`, `builds/`, `secrets/`, `incoming_downloads/*` (except `!incoming_downloads/README.md`), `*.keystore`, `*.jks`, `__pycache__/`, `*.tmp`, `tools/progress.md`, and `tools/raw_renders/`.
3. Create project-local `.agents/mcp_config.json` (never global) with disabled-by-default templates for `serena` (Godot LSP `127.0.0.1:6005`) and `godot-antigravity-mcp` (`kmaksuut`).
4. If `keytool` is available and `secrets/dead_weight_release.keystore` does not exist, generate an RSA-2048 keystore (alias `dead_weight`, strong random password saved in gitignored `secrets/keystore_env.local.txt`).
5. Check `gh auth status`. If authenticated and no remote exists, create a **PUBLIC** repo named `dead-weight`, upload signing secrets via `gh secret set`, and record `<owner>/dead-weight` in `scripts/core/AppConfig.gd`. If unauthenticated, skip cleanly and record exact one-line setup commands in `tools/journals/toolchain_audit.json`.
6. Create GitHub Actions workflows adapted from `jungle-bonfire` for Godot `4.8-stable`:
   - `.github/workflows/ci_verify.yml` (push/PR on `ubuntu-latest`, installs Pillow and fontTools, runs `python3 tools/local_verify.py`).
   - `.github/workflows/release_android.yml` (`v*` tags, `permissions: contents: write`, exports signed ARM64 `dead-weight-vX.Y.Z.apk` + `.sha256` to GitHub Releases). Explicitly install/verify Android SDK `build-tools;36.1.0` and `platforms;android-36` via `sdkmanager`, decode keystore to `/tmp/release.keystore`, pass `GODOT_ANDROID_KEYSTORE_RELEASE_*` env vars, run fail-fast `keytool -list`, and run `tools/local_verify.py` before export.

## Step 3: Godot 4.8 Lock, Core Configs, Icons, and Pre-Seeded Fonts/SFX Build
1. Read `docs/GAME_BLUEPRINT.md` and `docs/ART_BIBLE.md` (skip `COMBAT_SPEC.md` and `LAN_AND_PROGRESSION_SPEC.md` in M0).
2. Create `project.godot` locked to Godot `4.8-stable` (`1280x720`, `canvas_items`, `expand`, `landscape`, `keep_screen_on=true`, `gl_compatibility`, `hdr_2d=false`, `msaa_2d=0`, `default_texture_filter=0`, `import_etc2_astc=true`, `quit_on_go_back=false`, `emulate_touch_from_mouse=false`, main scene `scenes/BootPlaceholder.tscn`).
3. Create `export_presets.cfg` (`"Android ARM64"`, `gradle_build/export_format=0`, `arm64-v8a=true`, `com.xendo.deadweight`, `version/code=100`, `version/name="0.1.0"`, `include_filter="*.json,*.webp,*.ogg,*.ttf,*.otf,*.wav"`, permissions `INTERNET`, `ACCESS_NETWORK_STATE`, `ACCESS_WIFI_STATE`, adaptive + monochrome icons, blank keystore credentials).
4. Create `tools/build_launcher_icons.py` (Pillow) and generate `res://icon.png`, `assets/ui/icon_192.png`, `assets/ui/icon_adaptive_fg.png` (`264x264` safe circle in `432x432`), `assets/ui/icon_adaptive_bg.png`, and `assets/ui/icon_monochrome.png` (`264x264` safe circle in `432x432`).
5. Run `python tools/build_fonts.py` and `python tools/build_sfx.py`.
6. Create `scripts/core/AppConfig.gd` and `scripts/core/GameProportions.gd`.

## Step 4: Local Offload Scripts, 4-Stage Verifier, and Anti-Cheat Report Builder
1. Build `tools/sync_assets.py`, `tools/verify_sprites.py`, `tools/local_verify.py`, `tools/audit_project.py`, `tools/smoke_test.gd`, and `tools/make_report.py` enforcing every guardrail in `docs/GAME_BLUEPRINT.md`.
2. `tools/make_report.py` auto-runs at the end of `local_verify.py`, writes `tools/journals/last_report.md` + `tools/journals/reports/M0_report.md` with raw Stage 0–4 tails, exact `assert` count in `smoke_test.gd`, `ORPHAN_NODE_COUNT`, total `assets/` bytes, and `git status --short`.

## Final Action (STOP BEFORE COMMIT)
Run `python tools/sync_assets.py` then `python tools/local_verify.py`. Output `tools/journals/last_report.md` verbatim and STOP.
