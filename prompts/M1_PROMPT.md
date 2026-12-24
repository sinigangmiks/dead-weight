# DEAD WEIGHT — Milestone 1 (Boot Hub, Release-Safe Perf Overlay, Updater, Core Autoloads, 9-Slice Theme, Title Shell, 5 Local Proofs)
# Recommended Helium Thinking Level: High

## Role, Context, and Quota Discipline
Milestone 0 is committed and verified. Read ONLY `tools/journals/code_index.md`, `tools/journals/reports/M0_report.md`, `docs/GAME_BLUEPRINT.md`, and `docs/ART_BIBLE.md` first.
- Scope strictly to Milestone 1. Do NOT build `CombatSim.gd`, `CpuBot.gd`, `MatchReplay.gd`, or live ENet networking yet.
- Track completed steps in temporary `tools/progress.md` and delete it before final commit.
- HARD STOP: Run `python tools/sync_assets.py` and `python tools/local_verify.py` last, print `tools/journals/last_report.md` verbatim, and STOP WITHOUT COMMITTING, TAGGING, OR PUSHING.

## Step 1: 9-Slice UI Kit, Starter Indexed Rig, Shader, and All 5 Local Proofs
1. `tools/build_ui_frames.py`: Bake custom pixel-steel 9-slice `StyleBoxTexture` PNGs (`<= 1024x1024`) into `assets/ui/` and generate `tools/asset_catalog/ui_kit_proof.png`.
2. `tools/build_m1_placeholders.py`: Generate 5 lean `1280x720` WebP loading cards in `assets/loading/`, one starter industrial bass loop OGG (`album01_route9_dust.ogg`) + `assets/music/albums/manifest.json` if empty, and raw `128x128` (`96px` core, 17-index Red-channel) starter frames in `tools/raw_renders/balanced/`, then run `python tools/pack_sprites.py`.
3. Extend `tools/verify_sprites.py` to generate `tools/asset_catalog/palette_roster_proof.png` (all 10 fighters + P2 Cyan/Ice mirrors).
4. Create `assets/shaders/fighter_lut.gdshader` (O(1) `17x1` `filter_nearest`, zero loops, `flash_amount`/`flash_color`, `resource_local_to_scene = true`).

## Step 2: Core Autoloads (8 Singletons)
Wire all 8 autoloads in `project.godot` and register `class_name` entries in `tools/audit_project.py`: `SettingsManager`, `PerfOverlay` (release-safe telemetry ONLY), `RosterDB`, `SaveManager` (atomic `.tmp`/`.bak`, `xp_limiter`, `combat_quarantine` guard, `format_stat_clamped`), `AudioManager` (single-owner Mixtape deck + preloaded mono PCM WAV pool + 1-frame silent warmup), `AdaptivePerfManager`, `TransitionManager`, and `Updater`.

## Step 3: Single-Owner Theme, BootHub (Main Scene), and TitleScreen
1. Build ONE shared `Theme` at `assets/ui/main_theme.tres` (`DW_IronStencil`, `DW_LedgerUI`, `DW_ImpactPixel`, 9-slice `StyleBoxTexture` on Buttons/Panels).
2. Build `scripts/ui/SafeAreaMargin.gd` (`pad_t >= 44px`).
3. Build `scenes/ui/BootHub.tscn` (Main Scene, `< 10` draw calls, zero fighter/arena/album loads, `ENTER GAME >= 48px`, `UPDATES`, `SETTINGS`, `DIAGNOSTICS / CREDITS`, live `TEST HIT` and `TEST SHAKE` in SettingsModal).
4. Build `scenes/ui/TitleScreen.tscn` (`title_yard.webp`, profile badge with `resize_font_to_fit` `minimum_font_size=14`, live 2x starter fighter + 10-fighter LUT cycler, left menu stack, sticky modal bars strictly OUTSIDE `ScrollContainer`, `MOUSE_FILTER_IGNORE` on fade-out, M1 stub scenes for `PLAY LAN`, `ROSTER / LOCKER`, `PRACTICE / TUTORIAL`).

## Step 4: Headless Smoke Suite, SubViewport Layout Verification & M1 Report
1. Expand `tools/smoke_test.gd` to test all 8 autoloads + SubViewport layout verification (`960x540`, `1280x720`, `1600x720`, `pad_t=44`, `PerfOverlay=FULL`), printing `SMOKE_TEST: PASS` and `ORPHAN_NODE_COUNT: 0`.
2. Extend `tools/audit_project.py` and `tools/make_report.py` (archive `tools/journals/reports/M1_report.md`).

## Final Action (STOP BEFORE COMMIT)
Run `python tools/sync_assets.py` then `python tools/local_verify.py`. Output `tools/journals/last_report.md` verbatim and list all 5 proof paths in `tools/asset_catalog/`. STOP.
