# DEAD WEIGHT — Milestone 2 Verification Report

- **Generated:** `2026-12-24 17:38:08 UTC`
- **Overall Result:** **PASS**
- **`smoke_test.gd` `_assert()` calls (static):** `74`
- **`smoke_test.gd` assertions executed (runtime):** `120`
- **`ORPHAN_NODE_COUNT`:** `0`
- **`SCHEMA_HASH`:** `0x06B83D4E`
- **`DET_600F_HASH`:** `0xFFF68AFF`
- **`REPLAY_1800F_HASH`:** `0xD64A3412`
- **`assets/` total size:** `2,696,540` bytes (`2.57` MB across `198` files)

## Stage Summary

- **[PASS]** Stage 0: Asset Sync: `PASS (0.1s)`
- **[PASS]** Stage 1: Godot Import: `PASS (2.6s)`
- **[PASS]** Stage 2: Godot Check-Only: `PASS (0.4s, 2 warning/leak line(s))`
- **[PASS]** Stage 3: Headless Smoke Test: `PASS (1.2s)`
- **[PASS]** Stage 4: Static Project Audit: `PASS (0.4s)`

## Stage 0–4 Raw Output Tails

### Stage 0: Asset Sync
```text
[sync_assets] OK: tracks=0 copied=0 transcoded=0 licenses=0 indexed=41 manifest=assets/music/albums/manifest.json
```

### Stage 1: Godot Import
```text
Godot Engine v4.8.stable.official.6b1d9928d - https://godotengine.org

[   0% ] [90m[1mfirst_scan_filesystem[22m | Started Project initialization (5 steps)[39m[0m
[   0% ] [90m[1mfirst_scan_filesystem[22m | Scanning file structure...[39m[0m
[  16% ] [90m[1mfirst_scan_filesystem[22m | Loading global class names...[39m[0m
[  33% ] [90m[1mfirst_scan_filesystem[22m | Verifying GDExtensions...[39m[0m
[  50% ] [90m[1mfirst_scan_filesystem[22m | Creating autoload scripts...[39m[0m
[  66% ] [90m[1mfirst_scan_filesystem[22m | Initializing plugins...[39m[0m
[  83% ] [90m[1mfirst_scan_filesystem[22m | Starting file scan...[39m[0m
[92m[ DONE ][39m [1mfirst_scan_filesystem[22m
[0m
[   0% ] [90m[1mloading_editor_layout[22m | Started Loading editor (5 steps)[39m[0m
[   0% ] [90m[1mloading_editor_layout[22m | Loading editor layout...[39m[0m
[  16% ] [90m[1mloading_editor_layout[22m | Loading docks...[39m[0m
[  33% ] [90m[1mloading_editor_layout[22m | Reopening scenes...[39m[0m
[  50% ] [90m[1mloading_editor_layout[22m | Loading central editor layout...[39m[0m
[  66% ] [90m[1mloading_editor_layout[22m | Loading plugin window layout...[39m[0m
[  83% ] [90m[1mloading_editor_layout[22m | Editor layout ready.[39m[0m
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
[PASS] Upgraded art asset loads: res://assets/ui/touch_atlas.png
[PASS] Upgraded art asset loads: res://assets/sprites/fx/combat_fx_strip.png
[PASS] Upgraded art asset loads: res://assets/ui/portraits/datu.png
[PASS] Upgraded art asset loads: res://assets/ui/portraits/braga.png
[PASS] Upgraded art asset loads: res://assets/ui/portraits/blank.png
[PASS] Upgraded art asset loads: res://assets/loading/boot_yard.webp
[PASS] Upgraded art asset loads: res://assets/loading/title_yard.webp
[PASS] Upgraded art asset loads: res://assets/loading/vs_concrete.webp
[PASS] Upgraded art asset loads: res://assets/loading/practice_lab.webp
[PASS] Upgraded art asset loads: res://assets/loading/locker_bay.webp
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
ASSERT_COUNT=120
ORPHAN_NODE_COUNT=0
[PASS] Zero orphan nodes
SMOKE_TEST: PASS (121 assertions)
```

### Stage 4: Static Project Audit
```text
[verify_sprites] OK: 21 verified sprite(s) passed | proof=tools/asset_catalog/palette_roster_proof.png
[audit_project] PASS: version=0.2.1 wavs=30 data_json=11 addons=allowlist(0) guardrails=OK
```

## `git status --short`
```text
M assets/fonts/DW_ImpactPixel.ttf
 M assets/fonts/DW_IronStencil.ttf
 M assets/fonts/DW_LedgerUI.ttf
 M assets/sprites/verified/balanced/balanced_block_strip.png
 M assets/sprites/verified/balanced/balanced_block_strip.png.import
 M assets/sprites/verified/balanced/balanced_hitstun_strip.png
 M assets/sprites/verified/balanced/balanced_hitstun_strip.png.import
 M assets/sprites/verified/balanced/balanced_idle_strip.png
 M assets/sprites/verified/balanced/balanced_idle_strip.png.import
 M assets/sprites/verified/balanced/balanced_strike_5H_strip.png
 M assets/sprites/verified/balanced/balanced_strike_5H_strip.png.import
 M assets/sprites/verified/balanced/balanced_strike_5K_strip.png
 M assets/sprites/verified/balanced/balanced_strike_5K_strip.png.import
 M assets/sprites/verified/balanced/balanced_strike_5L_strip.png
 M assets/sprites/verified/balanced/balanced_strike_5L_strip.png.import
 M assets/sprites/verified/balanced/balanced_walk_strip.png
 M assets/sprites/verified/balanced/balanced_walk_strip.png.import
 M assets/sprites/verified/balanced/sockets.json
 M assets/sprites/verified/heavy/heavy_block_strip.png
 M assets/sprites/verified/heavy/heavy_block_strip.png.import
 M assets/sprites/verified/heavy/heavy_hitstun_strip.png
 M assets/sprites/verified/heavy/heavy_hitstun_strip.png.import
 M assets/sprites/verified/heavy/heavy_idle_strip.png
 M assets/sprites/verified/heavy/heavy_idle_strip.png.import
 M assets/sprites/verified/heavy/heavy_strike_5H_strip.png
 M assets/sprites/verified/heavy/heavy_strike_5H_strip.png.import
 M assets/sprites/verified/heavy/heavy_strike_5K_strip.png
 M assets/sprites/verified/heavy/heavy_strike_5K_strip.png.import
 M assets/sprites/verified/heavy/heavy_strike_5L_strip.png
 M assets/sprites/verified/heavy/heavy_strike_5L_strip.png.import
 M assets/sprites/verified/heavy/heavy_walk_strip.png
 M assets/sprites/verified/heavy/heavy_walk_strip.png.import
 M assets/sprites/verified/heavy/sockets.json
 M assets/sprites/verified/lean/lean_block_strip.png
 M assets/sprites/verified/lean/lean_block_strip.png.import
 M assets/sprites/verified/lean/lean_hitstun_strip.png
 M assets/sprites/verified/lean/lean_hitstun_strip.png.import
 M assets/sprites/verified/lean/lean_idle_strip.png
 M assets/sprites/verified/lean/lean_idle_strip.png.import
 M assets/sprites/verified/lean/lean_strike_5H_strip.png
 M assets/sprites/verified/lean/lean_strike_5H_strip.png.import
 M assets/sprites/verified/lean/lean_strike_5K_strip.png
 M assets/sprites/verified/lean/lean_strike_5K_strip.png.import
 M assets/sprites/verified/lean/lean_strike_5L_strip.png
 M assets/sprites/verified/lean/lean_strike_5L_strip.png.import
 M assets/sprites/verified/lean/lean_walk_strip.png
 M assets/sprites/verified/lean/lean_walk_strip.png.import
 M assets/sprites/verified/lean/sockets.json
 M assets/ui/portraits/bekov.png
 M assets/ui/portraits/bekov.png.import
 M assets/ui/portraits/blank.png
 M assets/ui/portraits/blank.png.import
 M assets/ui/portraits/braga.png
 M assets/ui/portraits/braga.png.import
 M assets/ui/portraits/brooks.png
 M assets/ui/portraits/brooks.png.import
 M assets/ui/portraits/cruz.png
 M assets/ui/portraits/cruz.png.import
 M assets/ui/portraits/datu.png
 M assets/ui/portraits/datu.png.import
 M assets/ui/portraits/okafor.png
 M assets/ui/portraits/okafor.png.import
 M assets/ui/portraits/sojin.png
 M assets/ui/portraits/sojin.png.import
 M assets/ui/portraits/tarek.png
 M assets/ui/portraits/tarek.png.import
 M assets/ui/portraits/vuk.png
 M assets/ui/portraits/vuk.png.import
 M export_presets.cfg
 M project.godot
 M scenes/ui/BootHub.tscn
 M scripts/core/AppConfig.gd
 M tools/asset_catalog/arena_balen_abu_proof.png
 M tools/asset_catalog/bounds_report.json
 M tools/asset_catalog/lineup_proof.png
 M tools/asset_catalog/palette_roster_proof.png
 M tools/asset_catalog/ui_kit_proof.png
 M tools/build_fonts.py
 M tools/journals/_last_run_stages.json
 M tools/journals/font_journal.json
 M tools/journals/last_report.md
 M tools/journals/reports/M2_report.md
 M tools/smoke_test.gd
?? tools/ingest_path1_art.py
```
