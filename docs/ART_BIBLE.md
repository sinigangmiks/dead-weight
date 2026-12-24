# DEAD WEIGHT — Art Bible & Visual Pipeline

## 1. Visual Identity & Proportions
- **Aesthetic:** Gritty industrial street-fighting ("Dead Ledger" concrete bays, sodium floodlights, scuffed steel plates, cassette bootleg UI).
- **Logical Viewport:** `1280x720` (`FLOOR_Y = 610.0`).
- **Fighter Scale:** `128x128` raw cell, `96px` standing core height, rendered at exact `2x` integer scale (`192px` tall, occupying `Y = 418..610`).
- **Calm Midground Rule:** Arena backgrounds in `Y = 340..610` stay low-saturation/low-contrast so fighter index-1 outlines, P1 Crimson / P2 Cyan accents, hit sparks, and `DW_ImpactPixel` callouts pop cleanly.

## 2. 17-Index Red-Channel LUT Pipeline
- **Texel Center Encoding:** Index `i` (`0..16`) encodes to Red byte `i * 15 + 7` (`0` = transparent, `1` = `22` 1px outline, `2..4` Skin, `5..7` Top, `8..10` Pants, `11..13` Shoes/Wraps, `14..16` Accent Trim).
- **Shader (`assets/shaders/fighter_lut.gdshader`):** O(1) `17x1` `filter_nearest` `palette_lut` lookup, zero loops, `flash_amount` + `flash_color`, `resource_local_to_scene = true`.
- **Packing (`tools/pack_sprites.py`):** 4-way index-1 outline, `1px` edge extrusion, `2px` transparent padding, auto-wrapping `<= 2048x2048`, lossless `.import` (`compress/mode=0`, `mipmaps/generate=false`, `fix_alpha_border=false`).

## 3. 3 Bespoke Fonts (`tools/build_fonts.py`)
- `DW_IronStencil.ttf`: Heavy compressed industrial stencil display (`>= 22px`).
- `DW_ImpactPixel.ttf`: Aggressive italicized block-pixel combat callouts (`KO!`, `COUNTER!`, `WALL SPLAT!`).
- `DW_LedgerUI.ttf`: Crisp squared tactical geometric UI font (`>= 14px` badges, `>= 15px` buttons, `>= 16px` body).

## 4. UI Kit, Launcher Icons & 5 Local Proofs
- **9-Slice Steel Plates (`assets/ui/`):** Scuffed steel panels, dark modal frames, 4-state buttons (`2px` downward pressed shift), `<= 1024x1024`. `StyleBoxFlat` banned on Buttons/main Panels (allowed ONLY on modal dimmers and solid meter fills).
- **Launcher Icons:** `icon.png` (512), `icon_192.png`, `icon_adaptive_fg.png` (432, safe circle `264x264`), `icon_adaptive_bg.png` (432), `icon_monochrome.png` (432, Android 13+ themed safe circle `264x264`).
- **5 Local Proofs (strictly in `tools/asset_catalog/`):** `lineup_proof.png`, `palette_roster_proof.png`, `font_specimen_proof.png`, `ui_kit_proof.png`, `sfx_waveform_proof.png` + `sfx_audition.html`.
