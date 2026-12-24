---
description: Run DEAD WEIGHT's style-anchored 16-bit/32-bit pixel-art pipeline, palette/resolution post-processing, sprite packing, verification, and proof contact sheets.
---

# DEAD WEIGHT Art Pipeline Workflow

Use this workflow whenever generating, replacing, or upgrading visual assets.

## 1. Style-Anchor & Toolchain Check
- Confirm `tools/journals/toolchain_audit.json` lists an active real image generator (built-in `image-generator` / Nano Banana, PixelLab MCP, or Gemini Image MCP) or Blender binary. Never fall back to flat Pillow programmer-art drawings.
- Anchor EVERY image generation request to `docs/art_style_anchor.png` and `docs/ART_BIBLE.md` (gritty industrial street-fighting pixel art, sodium floodlights, wet concrete, brushed steel, amber embers, calm low-saturation midground `Y=340..610`).

## 2. Generate Raw Art & Post-Process (Python Only for Pixel-Snap / Slicing / Packing)
- Raw generated art lives strictly inside `tools/raw_renders/` (protected by `tools/.gdignore`).
- Python (`Pillow` + `numpy`) may ONLY be used for:
  - chroma-key background removal and alpha snapping,
  - crisp integer/nearest pixel-grid downsampling (`640x360` -> `2x` `1280x720`, `128x128` fighter cells),
  - semantic 17-index LUT red-channel quantization (`R = i * 15 + 7`, `i in 1..16`),
  - 9-slice margin symmetry, atlas packing, and WebP 85% export.

## 3. Pack & Verify Fighter Sprites
1. Quantize generated sheets into `tools/raw_renders/<build>/<clip>/` with `sockets.json`:
   ```powershell
   python tools/build_all_art_assets.py --stage sprites
   ```
2. Pack all 3 builds (`lean`, `balanced`, `heavy`) with 4-way index-1 outline, `1px` edge extrusion, `2px` padding, and lossless `.import` files:
   ```powershell
   python tools/pack_sprites.py --builds ALL
   ```
3. Verify the 17-index red-channel LUT lock and regenerate `palette_roster_proof.png`:
   ```powershell
   python tools/verify_sprites.py
   ```

## 4. Build All Proof Contact Sheets
Generate every visual proof strictly inside `tools/asset_catalog/` (never inside `assets/`):
- `tools/asset_catalog/icons_and_loading_proof.png`
- `tools/asset_catalog/ui_kit_proof.png`
- `tools/asset_catalog/lineup_proof.png`
- `tools/asset_catalog/palette_roster_proof.png`
- `tools/asset_catalog/arena_balen_abu_proof.png`

Inspect every generated proof sheet visually before requesting commit/tag/push approval.
