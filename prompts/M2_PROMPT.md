# DEAD WEIGHT — Milestone 2 (Integer CombatSim, 65-Move Engine, Ultimates, CpuBot, Binary Replays, Balen-Abu Arena, Touch HUD, Practice Lab & 5-Drill Tutorial)
# Recommended Helium Thinking Level: Extra High

## Role, Context, and Quota Discipline
Milestone 1 is committed, verified, and phone-tested. Read ONLY `tools/journals/code_index.md`, `tools/journals/reports/M1_report.md`, `docs/COMBAT_SPEC.md`, and `docs/ART_BIBLE.md` first.
- Scope strictly to Milestone 2. Do NOT build live ENet LAN networking, full Locker editor, Mixtape modal UX, or XP awarding yet.
- Track completed steps in temporary `tools/progress.md` and delete it before final commit.
- HARD STOP: Run `python tools/sync_assets.py` and `python tools/local_verify.py` last, print `tools/journals/last_report.md` verbatim, and STOP WITHOUT COMMITTING, TAGGING, OR PUSHING.

## Step 1: Pure Integer Combat Engine (`scripts/combat/`)
1. Build `CombatState.gd`, `BuildResolver.gd` (32-byte `FighterMods`, Fair vs Gear hard clamps, 2-width hurtbox contract hashed into `combat_schema_hash`, Hybrid Style merger), `MoveDB.gd` (65 moves + 15 ultimates), and `CombatSim.gd` (60 Hz integer fixed-point `FP=1000`, cancel ladder + 6f buffer, multi-hit `hit_group_mask`, 5f wakeup throw protection, 4G Guard Cancel Shove, asymmetric `wall`/`crowd` boundaries, 2-phase Crown Finishers + under-15% execute, 272-byte `pack_snapshot`/`unpack_snapshot` + FNV-1a hash, decoupled presentation event ring).

## Step 2: Deterministic CPU Sparring Bot & Binary Match Replays
1. Build `CpuBot.gd` (`xorshift32`, `OBS_RING_LEN=32` delayed perception, 8-state machine, 4 tiers `ROOKIE`/`STREET`/`BRUISER`/`LEDGER` + per-style biases).
2. Build `MatchReplay.gd` & `ReplayStore.gd` (`.dwrep` `DWR1` binary format, pre-allocated `18000` frames in RAM, atomic flush after `combat_quarantine` lifts, rolling cap 5 recent + 3 pinned/`DESYNC_FLAGGED`, Replay Takeover).

## Step 3: Balen-Abu Diesel Yard Arena, Read-Only Camera, Touch Controls & Combat HUD
1. Build `tools/build_m2_arena_art.py` + `scenes/combat/ArenaView.tscn` (`1560px` wide, `FLOOR_Y=610`, `< 14` arena draw calls, `< 60` total combat draw calls, `z_as_relative=false`, zero `GPUParticles2D`).
2. Build read-only `ArenaCamera.gd`, multi-touch `TouchControls.gd` + `TouchLayoutEditor.tscn`, and `CombatHUD.tscn` (16:9 and 20:9 safe, colorblind P1 triangle / P2 diamond markers, bottom-center Hype apron).

## Step 4: CombatScene Modes, Practice Lab, 5-Drill Tutorial, Replay Takeover & Verification
1. Build `CombatScene.tscn` (`FREE_PRACTICE`, `TUTORIAL`, `CPU_SPAR`, `REPLAY`), Practice Lab (`RESET POS`, 272-byte `SAVE`/`LOAD`, 1-draw-call 45f `FrameMeter`, Input History, Box Viewer, Dummy Drawer with `0F-4F` LAN delay), and `TutorialDirector.gd` (5 drills, `0 XP`).
2. Expand `tools/smoke_test.gd` (600f dual-instance determinism, 1,800f `CpuBot` + `.dwrep` replay + checkpoint jump + schema mismatch rejection, multi-hit/wakeup/4G/wall/crowd/execute assertions, SubViewport layout checks), `audit_project.py`, and `make_report.py` (archive `M2_report.md`).

## Final Action (STOP BEFORE COMMIT)
Run `python tools/sync_assets.py` then `python tools/local_verify.py`. Output `tools/journals/last_report.md` verbatim and STOP.
