# DEAD WEIGHT — LAN PvP, Locker, Mixtape & Progression Spec

## 1. Thin `NetTransport` Seam & Android LAN PvP
- **`NetTransport.gd` / `EnetTransport.gd`:** Wraps `ENetMultiplayerPeer` (port `47777`, `set_timeout(1000, 2500, 5000)`, 3 channels) so future M5 UDP relay drops in cleanly.
- **`LanDiscovery.gd`:** UDP port `47770` (`255.255.255.255` + `/24` directed broadcast + active probe), 4-digit `/24` Room Code (`OOOP`) + Direct IP fallback, collapsible 2-line Hotspot Troubleshooting Card.
- **`LockstepSession.gd`:**
  - Ch 0 (Reliable): `< 512 B` handshake (`username`, `device_uid`, build/styles/moves/stats/perks/17-RGB LUT/sockets/walkout, `PROTO_VERSION`, `combat_schema_hash`).
  - Ch 1 (Unreliable Sequenced): `18 B` redundant 2-frame lockstep input packets + `30f` FNV-1a sync hash.
  - Ch 2 (Reliable): 2 Hz RTT/jitter ping feeding `PerfOverlay`.
  - Desync safety: halts cleanly, tags `.dwrep` with `FLAG_DESYNC_FLAGGED`, flushes after lifting `combat_quarantine`.
- **Lobby Features:** `Fair Mode` (default ON) vs `Gear Mode`, `FT2` / `FT3` / `ENDLESS` set counter, `320x180` WebP stage preview cards (`[WALL]`/`[CROWD]`), Mixtape shortcut, live Face-Off + Rival VS Quote.

## 2. The Locker (`LockerScreen.tscn`) & Mixtape (`MixtapeModal.tscn`)
- **Locker Layout:** Two-column (`38%` live 2x preview with P1/P2 Mirror + Play Sample Move + Hitbox Ghost; `62%` 6 fixed `44px` tabs `PROFILE`, `STYLES`, `STATS`, `PERKS`, `DRIP`, `LEDGER` + single `ScrollContainer` + `56px` sticky `RESET`/`SAVE & EQUIP` bar strictly OUTSIDE `ScrollContainer`).
- **Draft-and-Commit:** Edits mutate an in-memory clone; single atomic save on `SAVE & EQUIP`. Uses `44x44px` steppers (never thin sliders) for Stats, `48x48px` swatches for 5 LUT zones, and 3 socket grids.
- **Mixtape Modal:** Shared by Title, Locker, and LAN Lobby. Left `35%` Album Stack (`CUSTOM IMPORTS` auto-populated), Right `65%` Now Playing (`MUFFLED`/`OPEN` filter toggle) + `52px` track rows (chorus `preview_start_sec` preview, `44x44` Walkout star, `44x44` Shuffle checkbox enforcing `>= 1` enabled track).

## 3. Daily Personal XP Limiter, Fight Validator & Level 1-30 Curve
- **Fight Validator:** Rolling 3-match check; bouts `< 20s`, disconnects, forfeits, or AFK bouts grant `0 XP` and do not advance daily counters.
- **Daily Personal XP Cap (per slot, local midnight reset, `last_seen_unix` rollback freeze with 1h grace):**
  - LAN Prime Window: first `400 XP` at `100%` (`70` win / `45` loss + `0..25` perf bonus).
  - LAN Fatigue Window: next `200 XP` (`401..600`) at `50%`.
  - Hard Daily Cap: `600 XP` (`+200` optional Weekend Rest Bank for 1 missed day).
  - Solo CPU Sub-Cap: `150 XP` inside the `600` pool (`ROOKIE` 10/5, `STREET` 18/10, `BRUISER` 26/14, `LEDGER` 35/18).
  - Practice Lab & Tutorial: `0 XP`.
  - Custom fighter = `100%` XP; Pre-Made Street Icon = `80%` XP into active slot.
  - Repeat-Opponent Decay (`opp_counts_today[device_uid]`): bouts 1–8 `100%`, 9–16 `75%`, 17+ `50%`.
  - Style XP: split evenly across active styles; `500` Style XP unlocks each style's alternate `2G` Special B.
- **Level 1–30 Curve:** `12,000 XP` at Lv 15 (full 30-point stat cap `min(30, level * 2)`, 3 style slots, 2 perk slots, all 12 perks); `45,000 XP` at Lv 30 (prestige cosmetics + 6 Dead Ledger Case Files).
