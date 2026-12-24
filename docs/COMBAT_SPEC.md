# DEAD WEIGHT — Deterministic Combat, CpuBot, Replays & Practice Spec

## 1. Integer Fixed-Point Simulation (`CombatSim.gd`)
- **Pure Integer Math:** `FP = 1000` (64-bit ints, zero floats, zero `Node` dependencies). Playable X: `[-480000, +480000]` (`-480px..+480px`), `FLOOR_Y = 610`.
- **16-Bit Input Mask:** `BIT_UP=1`, `BIT_DOWN=2`, `BIT_LEFT=4`, `BIT_RIGHT=8`, `BIT_L=16`, `BIT_H=32`, `BIT_K=64`, `BIT_G=128`, `BIT_FINISHER=256`.
- **Cancel Ladder:** `T1 (5L, 2L; 5L->5L once) -> T2 (6L, 5K, 2K) -> T3 (5H, 2H, 6H) -> T4 (2G) -> T5 (H+G)`. `6f` cancel buffer active during `hitstop_frames`.
- **Audit-Mandatory Mechanics:**
  - Multi-hit `hit_group_mask` bitfield (supports 2-hit and 3-hit moves cleanly).
  - `5f` post-wakeup throw protection (`WAKEUP` frames `0..4`).
  - `4G` Guard Cancel Shove during `BLOCKSTUN` (`25000` Hype, `8f` startup, safe pushback, 0 damage).
  - Independent `left_boundary` / `right_boundary`: `wall` = 1-per-combo `28f` Wall Splat; `crowd` = 1-per-combo Crowd Shove with `600f` (10s) stage cooldown.
  - Guard Gauge (`100000` max) + Magenta Guard Break (`12f` hitstop). Clean KO at `0 HP` always.
  - Shared 2-width hurtbox contract (`Lean/Balanced` vs `Heavy`) hashed into `combat_schema_hash`.
- **Crown Finishers (`data/ultimates.json`):** `H+G` at `100000` Hype. `18f` `super_flash_frames`, blockable/punishable Phase 1 starter, integer `beats` table Phase 2, `500` permille scaling floor, instant `0 HP` execute if defender `<= 15%` HP before final blow.
- **Snapshots:** `pack_snapshot(sim)` / `unpack_snapshot(bytes)` = 272-byte `StreamPeerBuffer` (`big_endian=false`), hashed via 32-bit FNV-1a.

## 2. Deterministic CPU Sparring Bot (`CpuBot.gd`)
- Inline masked `xorshift32` PRNG seeded by `match_seed`.
- `OBS_RING_LEN = 32` delayed opponent perception ring (no frame-0 input reading).
- 8 states: `APPROACH`, `FOOTSIES`, `PRESSURE`, `COMBO_CONFIRM`, `DEFEND`, `PUNISH`, `EVADE`, `OKIZEME`.
- 4 tiers: `ROOKIE` (28f), `STREET` (20f), `BRUISER` (15f), `LEDGER` (12f) + per-style personality biases (`BLANK` rotates per round).

## 3. Compact Binary Replays (`MatchReplay.gd`, `.dwrep`)
- `56 B` fixed header (`magic="DWR1"`, `format_ver=1`, `flags`, `combat_schema_hash`, `match_seed`, `total_frames`, offsets, `payload_fnv32`).
- Setup metadata (~296 B, frozen `32 B` `FighterMods` + `51 B` RGB LUTs per fighter), flat `4 B/frame` `[p1_mask: u16, p2_mask: u16]` stream, `279 B` round checkpoints, `30f` sparse FNV-1a hash table.
- Pre-allocated `18000` frames in RAM; flushed atomically after `combat_quarantine` lifts. Rolling cap: 5 recent + 3 pinned/`DESYNC_FLAGGED`.
- Supports **Replay Takeover** (`pack_snapshot()` handed straight into Practice Lab).

## 4. Arena, Camera, Touch HUD & Practice Lab
- **Balen-Abu Diesel Yard (`data/arenas/balen_abu_yard.json`):** `wall`/`crowd`, `< 14` arena draw calls, `< 60` total combat draw calls, `z_as_relative=false`, zero `GPUParticles2D`.
- **`ArenaCamera.gd`:** 100% read-only. Midpoint X `[-220, +220]`, Y lift `<= 48px`, zoom `0.94x..1.08x` (`1.32x` Execute), defender-only hitstop jitter (`±2px`/`±4px`), directional shake scaled to `30%` on `reduced_screen_shake`, optional `Input.vibrate_handheld()`.
- **`TouchControls.gd` & `TouchLayoutEditor.tscn`:** Direct `InputEventScreenTouch`/`Drag` pointer isolation, 8-sector D-pad (`50°` down-diagonals, `35°` up-diagonals), `L/K/H/G` + contextual `FINISHER`, `+36px` inward pull on `20:9` (`width > 1360`), `>= 44px` scale floor, normalized offsets in `SettingsManager`.
- **Practice Lab & 5-Drill Tutorial:** `RESET POS` (directional wall/crowd snap), 272-byte `SAVE`/`LOAD`, 1-draw-call 45f `FrameMeter`, 8-entry Input History, 1-draw-call Box Viewer, Dummy Drawer (`0F-4F` simulated LAN delay), and 5-drill `TutorialDirector.gd` (`0 XP`).
