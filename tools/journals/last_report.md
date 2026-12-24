# DEAD WEIGHT — Milestone 1 Verification Report

- **Generated:** `2026-12-24 15:37:34 UTC`
- **Overall Result:** **PASS**
- **`smoke_test.gd` `_assert()` calls (static):** `36`
- **`smoke_test.gd` assertions executed (runtime):** `68`
- **`ORPHAN_NODE_COUNT`:** `0`
- **`assets/` total size:** `812,913` bytes (`0.78` MB across `115` files)

## Stage Summary

- **[PASS]** Stage 0: Asset Sync: `PASS (0.1s)`
- **[PASS]** Stage 1: Godot Import: `PASS (2.6s)`
- **[PASS]** Stage 2: Godot Check-Only: `PASS (0.4s, 2 warning/leak line(s))`
- **[PASS]** Stage 3: Headless Smoke Test: `PASS (0.6s)`
- **[PASS]** Stage 4: Static Project Audit: `PASS (0.3s)`

## Stage 0–4 Raw Output Tails

### Stage 0: Asset Sync
```text
[sync_assets] OK: tracks=0 copied=0 transcoded=0 licenses=0 indexed=21 manifest=assets/music/albums/manifest.json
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
[PASS] Font loads: res://assets/fonts/DW_IronStencil.ttf
[PASS] Font loads: res://assets/fonts/DW_ImpactPixel.ttf
[PASS] Font loads: res://assets/fonts/DW_LedgerUI.ttf
[PASS] Icon loads: res://icon.png
[PASS] Icon loads: res://assets/ui/icon_192.png
[PASS] Icon loads: res://assets/ui/icon_adaptive_fg.png
[PASS] Icon loads: res://assets/ui/icon_adaptive_bg.png
[PASS] Icon loads: res://assets/ui/icon_monochrome.png
[PASS] SFX WAV count == 30
[PASS] All SFX WAVs load as AudioStreamWAV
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
ASSERT_COUNT=68
ORPHAN_NODE_COUNT=0
[PASS] Zero orphan nodes
SMOKE_TEST: PASS (69 assertions)
```

### Stage 4: Static Project Audit
```text
[verify_sprites] OK: 3 verified sprite(s) passed | proof=tools/asset_catalog/palette_roster_proof.png
[audit_project] PASS: version=0.1.0 wavs=30 data_json=11 addons=empty guardrails=OK
```

## `git status --short`
```text
M project.godot
 D tools/asset_catalog/font_specimen_proof.png.import
 D tools/asset_catalog/sfx_waveform_proof.png.import
 M tools/audit_project.py
 M tools/journals/_last_run_stages.json
 M tools/journals/code_index.md
 M tools/journals/last_report.md
 M tools/make_report.py
 M tools/smoke_test.gd
 M tools/sync_assets.py
 M tools/verify_sprites.py
?? assets/loading/
?? assets/shaders/
?? assets/sprites/
?? assets/ui/badge_plate.png
?? assets/ui/badge_plate.png.import
?? assets/ui/btn_disabled.png
?? assets/ui/btn_disabled.png.import
?? assets/ui/btn_hover.png
?? assets/ui/btn_hover.png.import
?? assets/ui/btn_normal.png
?? assets/ui/btn_normal.png.import
?? assets/ui/btn_pressed.png
?? assets/ui/btn_pressed.png.import
?? assets/ui/btn_primary_hover.png
?? assets/ui/btn_primary_hover.png.import
?? assets/ui/btn_primary_normal.png
?? assets/ui/btn_primary_normal.png.import
?? assets/ui/btn_primary_pressed.png
?? assets/ui/btn_primary_pressed.png.import
?? assets/ui/main_theme.tres
?? assets/ui/modal_frame.png
?? assets/ui/modal_frame.png.import
?? assets/ui/panel_steel.png
?? assets/ui/panel_steel.png.import
?? scenes/ui/
?? scripts/autoload/
?? scripts/ui/
?? tools/.gdignore
?? tools/asset_catalog/bounds_report.json
?? tools/asset_catalog/lineup_proof.png
?? tools/asset_catalog/palette_roster_proof.png
?? tools/asset_catalog/ui_kit_proof.png
?? tools/build_m1_placeholders.py
?? tools/build_ui_frames.py
?? tools/journals/reports/M1_report.md
```
