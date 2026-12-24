# DEAD WEIGHT — Milestone 0 Verification Report

- **Generated:** `2026-12-24 15:13:54 UTC`
- **Overall Result:** **PASS**
- **`smoke_test.gd` `_assert()` calls (static):** `18`
- **`smoke_test.gd` assertions executed (runtime):** `33`
- **`ORPHAN_NODE_COUNT`:** `0`
- **`assets/` total size:** `652,806` bytes (`0.62` MB across `75` files)

## Stage Summary

- **[PASS]** Stage 0: Asset Sync: `PASS (0.2s)`
- **[PASS]** Stage 1: Godot Import: `PASS (5.8s)`
- **[PASS]** Stage 2: Godot Check-Only: `PASS (0.3s)`
- **[PASS]** Stage 3: Headless Smoke Test: `PASS (0.3s)`
- **[PASS]** Stage 4: Static Project Audit: `PASS (0.2s)`

## Stage 0–4 Raw Output Tails

### Stage 0: Asset Sync
```text
[sync_assets] OK: tracks=0 copied=0 transcoded=0 licenses=0 manifest=assets/music/albums/manifest.json
```

### Stage 1: Godot Import
```text
res://assets/fonts/DW_LedgerUI.ttf: Pixel font detected, disabling subpixel positioning.
res://assets/fonts/DW_IronStencil.ttf: Pixel font detected, disabling subpixel positioning.
res://assets/fonts/DW_LedgerUI.ttf: Pixel font detected, disabling hinting.
res://assets/fonts/DW_IronStencil.ttf: Pixel font detected, disabling hinting.
[  75% ] [90m[1mreimport[22m | whiff_heavy.wav[39m[0m
[  78% ] [90m[1mreimport[22m | wall_splat.wav[39m[0m
[  80% ] [90m[1mreimport[22m | whiff_light.wav[39m[0m
[  82% ] [90m[1mreimport[22m | whiff_heavy.wav[39m[0m
[  85% ] [90m[1mreimport[22m | wall_splat.wav[39m[0m
[  87% ] [90m[1mreimport[22m | ui_tap.wav[39m[0m
[  90% ] [90m[1mreimport[22m | ui_error.wav[39m[0m
[  92% ] [90m[1mreimport[22m | ui_confirm.wav[39m[0m
[  95% ] [90m[1mreimport[22m | ui_back.wav[39m[0m
[  97% ] [90m[1mreimport[22m | Finalizing Asset Import...[39m[0m
[92m[ DONE ][39m [1mreimport[22m
[0m
[   0% ] [90m[1mreimport[22m | Started (Re)Importing Assets (40 steps)[39m[0m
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
ASSERT_COUNT=33
ORPHAN_NODE_COUNT=0
[PASS] Zero orphan nodes
SMOKE_TEST: PASS (34 assertions)
```

### Stage 4: Static Project Audit
```text
[verify_sprites] OK: 0 verified sprites present (M0 bare gate)
[audit_project] PASS: version=0.1.0 wavs=30 data_json=11 addons=empty guardrails=OK
```

## `git status --short`
```text
?? .agents/
?? .github/
?? .gitignore
?? assets/
?? data/
?? docs/
?? export_presets.cfg
?? icon.png
?? icon.png.import
?? incoming_downloads/
?? project.godot
?? prompts/
?? scenes/
?? scripts/
?? tools/
```
