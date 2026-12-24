# DEAD WEIGHT — Milestone 2 Verification Report

- **Generated:** `2026-12-24 17:00:37 UTC`
- **Overall Result:** **PASS**
- **`smoke_test.gd` `_assert()` calls (static):** `74`
- **`smoke_test.gd` assertions executed (runtime):** `120`
- **`ORPHAN_NODE_COUNT`:** `0`
- **`SCHEMA_HASH`:** `0x06B83D4E`
- **`DET_600F_HASH`:** `0xFFF68AFF`
- **`REPLAY_1800F_HASH`:** `0xD64A3412`
- **`assets/` total size:** `2,617,701` bytes (`2.50` MB across `198` files)

## Stage Summary

- **[PASS]** Stage 0: Asset Sync: `PASS (0.3s)`
- **[PASS]** Stage 1: Godot Import: `PASS (7.6s)`
- **[PASS]** Stage 2: Godot Check-Only: `PASS (1.2s, 2 warning/leak line(s))`
- **[PASS]** Stage 3: Headless Smoke Test: `PASS (4.2s)`
- **[PASS]** Stage 4: Static Project Audit: `PASS (0.8s)`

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
[audit_project] PASS: version=0.2.0 wavs=30 data_json=11 addons=allowlist(0) guardrails=OK
```

## `git status --short`
```text
M .agents/mcp_config.json
 M assets/arenas/balen_abu_yard/bg_far.png
 M assets/arenas/balen_abu_yard/bg_far.png.import
 M assets/arenas/balen_abu_yard/bg_mid.png
 M assets/arenas/balen_abu_yard/bg_mid.png.import
 M assets/arenas/balen_abu_yard/bg_sky.png
 M assets/arenas/balen_abu_yard/bg_sky.png.import
 M assets/arenas/balen_abu_yard/crowd_strip.png
 M assets/arenas/balen_abu_yard/crowd_strip.png.import
 M assets/arenas/balen_abu_yard/fg_bumper.png
 M assets/arenas/balen_abu_yard/fg_bumper.png.import
 M assets/arenas/balen_abu_yard/floor_bay.png
 M assets/arenas/balen_abu_yard/floor_bay.png.import
 M assets/loading/boot_yard.webp
 M assets/loading/locker_bay.webp
 M assets/loading/practice_lab.webp
 M assets/loading/title_yard.webp
 M assets/loading/vs_concrete.webp
 M assets/sprites/verified/balanced/balanced_idle_strip.png
 M assets/sprites/verified/balanced/balanced_idle_strip.png.import
 M assets/sprites/verified/balanced/balanced_strike_5L_strip.png
 M assets/sprites/verified/balanced/balanced_strike_5L_strip.png.import
 M assets/sprites/verified/balanced/balanced_walk_strip.png
 M assets/sprites/verified/balanced/balanced_walk_strip.png.import
 M assets/sprites/verified/balanced/sockets.json
 M assets/ui/badge_plate.png
 M assets/ui/badge_plate.png.import
 M assets/ui/btn_disabled.png
 M assets/ui/btn_disabled.png.import
 M assets/ui/btn_hover.png
 M assets/ui/btn_hover.png.import
 M assets/ui/btn_normal.png
 M assets/ui/btn_normal.png.import
 M assets/ui/btn_pressed.png
 M assets/ui/btn_pressed.png.import
 M assets/ui/btn_primary_hover.png
 M assets/ui/btn_primary_hover.png.import
 M assets/ui/btn_primary_normal.png
 M assets/ui/btn_primary_normal.png.import
 M assets/ui/btn_primary_pressed.png
 M assets/ui/btn_primary_pressed.png.import
 M assets/ui/icon_192.png
 M assets/ui/icon_192.png.import
 M assets/ui/icon_adaptive_bg.png
 M assets/ui/icon_adaptive_bg.png.import
 M assets/ui/icon_adaptive_fg.png
 M assets/ui/icon_adaptive_fg.png.import
 M assets/ui/icon_monochrome.png
 M assets/ui/icon_monochrome.png.import
 M assets/ui/modal_frame.png
 M assets/ui/modal_frame.png.import
 M assets/ui/panel_steel.png
 M assets/ui/panel_steel.png.import
 M icon.png
 M scenes/combat/CombatHUD.tscn
 M scenes/combat/CombatScene.tscn
 M scripts/autoload/PerfOverlay.gd
 M scripts/combat/ArenaView.gd
 M scripts/combat/CombatHUD.gd
 M scripts/combat/CombatScene.gd
 M scripts/combat/FrameMeter.gd
 M scripts/combat/TouchControls.gd
 M scripts/ui/TitleScreen.gd
 M tools/asset_catalog/arena_balen_abu_proof.png
 M tools/asset_catalog/bounds_report.json
 M tools/asset_catalog/lineup_proof.png
 M tools/asset_catalog/palette_roster_proof.png
 M tools/asset_catalog/ui_kit_proof.png
 M tools/audit_project.py
 M tools/journals/_last_run_stages.json
 M tools/journals/code_index.md
 M tools/journals/last_report.md
 M tools/journals/reports/M2_report.md
 M tools/journals/toolchain_audit.json
 M tools/pack_sprites.py
 M tools/smoke_test.gd
 M tools/verify_sprites.py
?? .agents/workflows/
?? assets/sprites/fx/
?? assets/sprites/verified/balanced/balanced_block_strip.png
?? assets/sprites/verified/balanced/balanced_block_strip.png.import
?? assets/sprites/verified/balanced/balanced_hitstun_strip.png
?? assets/sprites/verified/balanced/balanced_hitstun_strip.png.import
?? assets/sprites/verified/balanced/balanced_strike_5H_strip.png
?? assets/sprites/verified/balanced/balanced_strike_5H_strip.png.import
?? assets/sprites/verified/balanced/balanced_strike_5K_strip.png
?? assets/sprites/verified/balanced/balanced_strike_5K_strip.png.import
?? assets/sprites/verified/heavy/
?? assets/sprites/verified/lean/
?? assets/ui/hud_bar_frame.png
?? assets/ui/hud_bar_frame.png.import
?? assets/ui/hud_cyan_trim.png
?? assets/ui/hud_cyan_trim.png.import
?? assets/ui/hud_portrait_frame.png
?? assets/ui/hud_portrait_frame.png.import
?? assets/ui/hud_timer_frame.png
?? assets/ui/hud_timer_frame.png.import
?? assets/ui/portraits/
?? assets/ui/touch_atlas.json
?? assets/ui/touch_atlas.png
?? assets/ui/touch_atlas.png.import
?? docs/.gdignore
?? docs/art_style_anchor.png
?? tools/art_postprocess.py
?? tools/asset_catalog/icons_and_loading_proof.png
?? tools/blender_build_and_render.py
?? tools/blender_render_arena.py
?? tools/blender_render_touch_and_fx.py
?? tools/extract_from_nano_banana.py
?? tools/pack_touch_fx_portraits.py
```
