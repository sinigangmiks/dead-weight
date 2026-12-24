# DEAD WEIGHT — Milestone 3 (Android LAN PvP, NetTransport Seam, The Locker, Shared Mixtape Player, Daily Personal XP Limiter & Fight Validator)
# Recommended Helium Thinking Level: Extra High (or High if split into LAN + Locker passes)

## Role, Context, and Quota Discipline
Milestone 2 is committed, verified, and solo-playtested. Read ONLY `tools/journals/code_index.md`, `tools/journals/reports/M2_report.md`, `docs/LAN_AND_PROGRESSION_SPEC.md`, and `docs/GAME_BLUEPRINT.md` first.
- Scope strictly to Milestone 3. Do NOT build M4 multi-rig Blender renders or Stages 2-4 full parallax art yet.
- Track completed steps in temporary `tools/progress.md` and delete it before final commit.
- HARD STOP: Run `python tools/sync_assets.py` and `python tools/local_verify.py` last, print `tools/journals/last_report.md` verbatim, and STOP WITHOUT COMMITTING, TAGGING, OR PUSHING.

## Step 1: Thin `NetTransport` Seam, LAN Discovery, Room Codes & 3-Channel ENet Lockstep
1. Build `NetTransport.gd`, `EnetTransport.gd` (port `47777`), `LanDiscovery.gd` (UDP `47770`, 4-digit `/24` Room Code + Direct IP), and `LockstepSession.gd` (Ch0 `<512B` handshake, Ch1 `18B` redundant 2f lockstep + 30f FNV-1a hash, Ch2 2 Hz RTT ping -> `PerfOverlay`, desync `FLAG_DESYNC_FLAGGED` flush).
2. Build `LanLobbyScreen.tscn` (Host/Join, Room Code, Direct IP, 2-line Hotspot Troubleshooting Card, Fair/Gear toggle, `FT2`/`FT3`/`ENDLESS` set counter, `320x180` WebP stage preview cards, Mixtape shortcut, live Face-Off + Rival VS Quote).

## Step 2: The Locker (`LockerScreen.tscn`) & Shared Mixtape Player (`MixtapeModal.tscn`)
1. Build `BuildValidator.gd` and `LockerScreen.tscn` (two-column mobile layout, Draft-and-Commit single atomic save, `44x44` stat steppers, 6 tabs `PROFILE`/`STYLES`/`STATS`/`PERKS`/`DRIP`/`LEDGER`, sticky action bar strictly OUTSIDE `ScrollContainer`, clear Daily XP readout).
2. Build shared `MixtapeModal.tscn` (`35%` Album Stack, `65%` Now Playing with `MUFFLED`/`OPEN` toggle + chorus `preview_start_sec` preview + Walkout star + Shuffle checkbox enforcing `>= 1` enabled track).

## Step 3: Daily Personal XP Limiter, Fight Validator & Post-Match Overlay
1. Build `FightValidator.gd`, `ProgressionService.gd` (`400` Prime / `600` Hard LAN / `150` CPU / `+200` Weekend Rest Bank / `80%` pre-made icon / repeat-opponent decay / `500` Style XP / `last_seen_unix` rollback freeze / `45,000 XP` Lv 30 curve), and `PostMatchOverlay.tscn` (lifts `combat_quarantine` first, flushes replay + save once).

## Step 4: Loopback LAN & Progression Smoke Suite, Audit & M3 Report
1. Expand `tools/smoke_test.gd` (live `127.0.0.1` loopback ENet 300f lockstep + forced desync check, Daily XP Limiter & Fight Validator assertions, Locker/Mixtape draft-save checks, SubViewport layout checks), `audit_project.py`, and `make_report.py` (archive `M3_report.md`).

## Final Action (STOP BEFORE COMMIT)
Run `python tools/sync_assets.py` then `python tools/local_verify.py`. Output `tools/journals/last_report.md` verbatim and STOP.
