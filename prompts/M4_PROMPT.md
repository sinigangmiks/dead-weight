# DEAD WEIGHT — Milestone 4 (3-Build Production Sprites, Stages 2-4, Socket Cosmetics, Case File Ladder, Release Polish & v1.0.0 Gate)
# Recommended Helium Thinking Level: Medium

## Role, Context, and Quota Discipline
Milestone 3 is committed, verified, and phone-to-phone LAN tested. Read ONLY `tools/journals/code_index.md`, `tools/journals/reports/M3_report.md`, `tools/journals/toolchain_audit.json`, `docs/ART_BIBLE.md`, and `docs/GAME_BLUEPRINT.md` first.
- Scope strictly to Milestone 4 (`v1.0.0` release). Do NOT add Milestone 5 online servers, WebRTC plugins, cutscenes, or ragdolls.
- Track completed steps in temporary `tools/progress.md` and delete it before final commit.
- HARD STOP: Run `python tools/sync_assets.py` and `python tools/local_verify.py` last, print `tools/journals/last_report.md` verbatim, and STOP WITHOUT COMMITTING, TAGGING `v1.0.0`, OR PUSHING.

## Step 1: Full 3-Build Indexed Fighter Pipeline & Socket Cosmetics
1. Render `lean`, `balanced`, and `heavy` via `tools/blender_render_fighter.py` (or transparent `tools/build_m4_rigs.py` fallback stamped `RIG_SOURCE: PROCEDURAL_FALLBACK` if Blender is missing), run `python tools/pack_sprites.py --builds ALL`, generate indexed socket gear sprites, and regenerate `lineup_proof.png` + `palette_roster_proof.png`.

## Step 2: Stages 2-4 Asymmetric Arenas & Low-Cost Combat Polish
1. Build `porto_brasa_alley.json` (`wall`/`wall`), `south_archway_tunnel.json` (`crowd`/`crowd`), and `east_harrow_rooftop.json` (`wall`/`wall`) + `320x180` WebP thumbnails (`< 14` arena draw calls, zero `GPUParticles2D`).
2. Add Round 3 Match-Point `CanvasModulate` lighting shift, `BLANK` `CORRUPTED TAPE` silent-HUD presentation override, 2-frame cancel grace delta in Tutorial Drill 2 / Practice Lab, Offline 5-Bout Case File Ladder (`150/day` CPU sub-cap), and `SAVE BOUT SLIP` PNG receipt capture.

## Step 3: Audio Finalization, Mixtape Ingest, Cleanup & Version Bump (`1.0.0`)
1. Run `python tools/build_sfx.py` and `python tools/sync_assets.py` (updates `docs/CREDITS_AUTO.md`).
2. Confirm zero M1 stub screens remain, and bump `1.0.0` / `1000` across `AppConfig.gd`, `project.godot`, `export_presets.cfg`, and `tools/smoke_test.gd`.

## Step 4: Final v1.0.0 Release Verification Gate & Report
1. Expand `tools/smoke_test.gd` (all 4 arenas, all 3 builds, all 10 icons, 600f determinism across `wall/crowd`, `wall/wall`, `crowd/crowd`, 1,800f `CpuBot`/replay, loopback LAN, Daily XP, Case File Ladder, Bout-Slip PNG, SubViewport layout checks, `ORPHAN_NODE_COUNT: 0`), `audit_project.py` (`<= 50 MB` assets ceiling), and `make_report.py` (archive `M4_report.md`).

## Final Action (STOP BEFORE COMMIT)
Run `python tools/sync_assets.py` then `python tools/local_verify.py`. Output `tools/journals/last_report.md` verbatim and STOP.
