# DEAD WEIGHT — Milestone 2 Verification Report

- **Generated:** `2026-12-24 16:09:17 UTC`
- **Overall Result:** **PASS**
- **`smoke_test.gd` `_assert()` calls (static):** `69`
- **`smoke_test.gd` assertions executed (runtime):** `106`
- **`ORPHAN_NODE_COUNT`:** `0`
- **`SCHEMA_HASH`:** `0x06B83D4E`
- **`DET_600F_HASH`:** `0xFFF68AFF`
- **`REPLAY_1800F_HASH`:** `0xD64A3412`
- **`assets/` total size:** `889,044` bytes (`0.85` MB across `127` files)

## Stage Summary

- **[PASS]** Stage 0: Asset Sync: `PASS (0.1s)`
- **[PASS]** Stage 1: Godot Import: `PASS (2.6s)`
- **[PASS]** Stage 2: Godot Check-Only: `PASS (0.4s, 2 warning/leak line(s))`
- **[PASS]** Stage 3: Headless Smoke Test: `PASS (1.0s)`
- **[PASS]** Stage 4: Static Project Audit: `PASS (0.4s)`

## Stage 0–4 Raw Output Tails

### Stage 0: Asset Sync
```text
[sync_assets] OK: tracks=0 copied=0 transcoded=0 licenses=0 indexed=41 manifest=assets/music/albums/manifest.json
```

### Stage 1: Godot Import
```text
[   0% ] [90m[1m_update_scan_actions[22m | Started Scanning actions... (6 steps)[39m[0m
[   0% ] [90m[1m_update_scan_actions[22m | bg_far.png[39m[0m
[  14% ] [90m[1m_update_scan_actions[22m | bg_mid.png[39m[0m
[  28% ] [90m[1m_update_scan_actions[22m | bg_sky.png[39m[0m
[  42% ] [90m[1m_update_scan_actions[22m | crowd_strip.png[39m[0m
[  57% ] [90m[1m_update_scan_actions[22m | fg_bumper.png[39m[0m
[  71% ] [90m[1m_update_scan_actions[22m | floor_bay.png[39m[0m
[92m[ DONE ][39m [1m_update_scan_actions[22m
[0m
[   0% ] [90m[1mreimport[22m | Started (Re)Importing Assets (1 steps)[39m[0m
[   0% ] [90m[1mreimport[22m | Preparing files to reimport...[39m[0m
[   0% ] [90m[1mreimport[22m | Executing pre-reimport operations...[39m[0m
[   0% ] [90m[1mreimport[22m | bg_mid.png[39m[0m
[  50% ] [90m[1mreimport[22m | Finalizing Asset Import...[39m[0m
[92m[ DONE ][39m [1mreimport[22m
[0m
[   0% ] [90m[1mreimport[22m | Started (Re)Importing Assets (1 steps)[39m[0m
[   0% ] [90m[1mreimport[22m | Executing post-reimport operations...[39m[0m
[92m[ DONE ][39m [1mreimport[22m
[0m
[   0% ] [90m[1mloading_editor_layout[22m | Started Loading editor (5 steps)[39m[0m
[   0% ] [90m[1mloading_editor_layout[22m | Loading editor layout...[39m[0m
[  16% ] [90m[1mloading_editor_layout[22m | Loading docks...[39m[0m
[92m[ DONE ][39m [1mloading_editor_layout[22m
[0m
```

### Stage 2: Godot Check-Only
```text
Godot Engine v4.8.stable.official.6b1d9928d - https://godotengine.org

WARNING: 2 ObjectDB instances were leaked at exit (run with `--verbose` for details).
   at: cleanup (core/object/object.cpp:2609)
ERROR: 1 resources still in use at exit (run with --verbose for details).
   at: clear (core/io/resource.cpp:822)
```

### Stage 3: Headless Smoke Test
```text
[PASS] ReplayViewer nodes present @ 1600x720
[PASS] TouchLayoutEditor SafeArea pad_t >= 44 @ 1600x720
[PASS] Font loads: res://assets/fonts/DW_IronStencil.ttf
[PASS] Font loads: res://assets/fonts/DW_ImpactPixel.ttf
[PASS] Font loads: res://assets/fonts/DW_LedgerUI.ttf
[PASS] Icon loads: res://icon.png
[PASS] Icon loads: res://assets/ui/icon_192.png
[PASS] Icon loads: res://assets/ui/icon_adaptive_fg.png
[PASS] Icon loads: res://assets/ui/icon_adaptive_bg.png
[PASS] Icon loads: res://assets/ui/icon_monochrome.png
[PASS] Data JSON parses: res://data/roster.json
[PASS] Data JSON parses: res://data/ledger_files.json
[PASS] Data JSON parses: res://data/perks.json
[PASS] Data JSON parses: res://data/progression.json
[PASS] Data JSON parses: res://data/ultimates.json
[PASS] Data JSON parses: res://data/arenas/balen_abu_yard.json
[PASS] Data JSON parses: res://data/moves/dirty_boxing.json
[PASS] Data JSON parses: res://data/moves/kickboxing.json
[PASS] Data JSON parses: res://data/moves/martial_arts.json
[PASS] Data JSON parses: res://data/moves/streetfighting.json
[PASS] Data JSON parses: res://data/moves/wrestling.json
ASSERT_COUNT=106
ORPHAN_NODE_COUNT=0
[PASS] Zero orphan nodes
SMOKE_TEST: PASS (107 assertions)
```

### Stage 4: Static Project Audit
```text
[verify_sprites] OK: 3 verified sprite(s) passed | proof=tools/asset_catalog/palette_roster_proof.png
[audit_project] PASS: version=0.2.0 wavs=30 data_json=11 addons=empty guardrails=OK
```

## `git status --short`
```text
M export_presets.cfg
 M project.godot
 M scenes/ui/BootHub.tscn
 M scenes/ui/TitleScreen.tscn
 M scripts/autoload/AudioManager.gd
 M scripts/autoload/PerfOverlay.gd
 M scripts/core/AppConfig.gd
 M scripts/ui/BootHub.gd
 M scripts/ui/TitleScreen.gd
 M tools/audit_project.py
 M tools/journals/_last_run_stages.json
 M tools/journals/code_index.md
 M tools/journals/last_report.md
 M tools/local_verify.py
 M tools/make_report.py
 M tools/smoke_test.gd
?? assets/arenas/
?? scenes/combat/
?? scripts/combat/
?? tools/asset_catalog/arena_balen_abu_proof.png
?? tools/build_m2_arena_art.py
?? tools/journals/reports/M2_report.md
```
