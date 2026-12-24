#!/usr/bin/env python3
"""
DEAD WEIGHT - Pixel-Art Post-Processing, Chroma-Key Extraction, 17-Index LUT Quantizer,
Icon/Loading/Arena/UI/FX Processor & Proof Contact Sheet Assembler.

Strictly performs image POST-PROCESSING ONLY (resizing, pixel-snapping, chroma-key alpha,
semantic 17-index LUT encoding, 9-slice symmetry, WebP 85% export, atlas packing,
lossless .import generation, and visual proof contact sheet compositing).
Zero procedural programmer-art drawing! All visual artwork originates from
docs/art_style_anchor.png + Nano Banana (image-generator).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import deque
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RAW_ART = ROOT / "tools" / "raw_renders" / "ai_source"
CATALOG = ROOT / "tools" / "asset_catalog"
UI_DIR = ROOT / "assets" / "ui"
PORTRAITS_DIR = UI_DIR / "portraits"
LOADING_DIR = ROOT / "assets" / "loading"
ARENA_DIR = ROOT / "assets" / "arenas" / "balen_abu_yard"
FX_DIR = ROOT / "assets" / "sprites" / "fx"
SPRITES_RAW_DIR = ROOT / "tools" / "raw_renders"
SPRITES_VERIFIED_DIR = ROOT / "assets" / "sprites" / "verified"

NEAREST = Image.Resampling.NEAREST
LANCZOS = Image.Resampling.LANCZOS
BOX = Image.Resampling.BOX


def index_to_byte(idx: int) -> int:
    return 0 if idx <= 0 else min(255, idx * 15 + 7)


def write_lossless_import(png_path: Path) -> None:
    res_src = "res://" + png_path.resolve().relative_to(ROOT).as_posix()
    txt = f"""[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="{res_src}"

[params]

compress/mode=0
compress/high_quality=false
compress/lossy_quality=0.7
compress/uastc_level=0
compress/rdo_quality_loss=0.0
compress/hdr_compression=1
compress/normal_map=0
compress/channel_pack=0
mipmaps/generate=false
mipmaps/limit=-1
roughness/mode=0
roughness/src_normal=""
process/channel_remap/red=0
process/channel_remap/green=1
process/channel_remap/blue=2
process/channel_remap/alpha=3
process/fix_alpha_border=false
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=0
"""
    Path(str(png_path) + ".import").write_text(txt, encoding="utf-8", newline="\n")


def load_font(rel_path: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    p = ROOT / rel_path
    if p.is_file():
        try:
            return ImageFont.truetype(str(p), size)
        except Exception:
            pass
    return ImageFont.load_default()


def hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    h = hex_str.strip().lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def fit_cover(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Center-crop and resize image to exact target aspect ratio."""
    sw, sh = img.size
    target_ar = target_w / target_h
    src_ar = sw / sh
    if src_ar > target_ar:
        nw = int(round(sh * target_ar))
        x0 = (sw - nw) // 2
        img = img.crop((x0, 0, x0 + nw, sh))
    elif src_ar < target_ar:
        nh = int(round(sw / target_ar))
        y0 = (sh - nh) // 2
        img = img.crop((0, y0, sw, y0 + nh))
    return img.resize((target_w, target_h), LANCZOS)


def pixel_snap(img: Image.Image, internal_w: int, internal_h: int, final_w: int, final_h: int, quantize_colors: int = 0) -> Image.Image:
    """Crisp pixel-grid snap: fit_cover -> internal pixel grid -> optional palette snap -> nearest upscale."""
    small = fit_cover(img.convert("RGB"), internal_w, internal_h)
    if quantize_colors > 0:
        pal = small.quantize(colors=quantize_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
        small = pal.convert("RGB")
    if (final_w, final_h) != (internal_w, internal_h):
        return small.resize((final_w, final_h), NEAREST)
    return small


def chroma_floodfill_alpha(img: Image.Image, key_mode: str = "magenta", tol: float = 82.0, despill: bool = True, interior_keys: bool = True) -> Image.Image:
    """Edge-connected chroma-key background removal (plus optional enclosed hole cleanup)."""
    arr = np.array(img.convert("RGBA"), dtype=np.int16)
    h, w, _ = arr.shape
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    if key_mode == "magenta":
        # Estimate actual key color from 4 corners
        corners = np.concatenate([
            arr[0:6, 0:6, :3].reshape(-1, 3),
            arr[0:6, w - 6:w, :3].reshape(-1, 3),
            arr[h - 6:h, 0:6, :3].reshape(-1, 3),
            arr[h - 6:h, w - 6:w, :3].reshape(-1, 3),
        ], axis=0)
        key = np.median(corners, axis=0)
        dist = np.sqrt((r - key[0]) ** 2 + (g - key[1]) ** 2 + (b - key[2]) ** 2)
        is_bg_cand = (dist < tol) | ((r > 165) & (b > 155) & (g < 105) & ((r + b) - 2 * g > 140))
    elif key_mode == "green":
        corners = np.concatenate([
            arr[0:6, 0:6, :3].reshape(-1, 3),
            arr[0:6, w - 6:w, :3].reshape(-1, 3),
            arr[h - 6:h, 0:6, :3].reshape(-1, 3),
            arr[h - 6:h, w - 6:w, :3].reshape(-1, 3),
        ], axis=0)
        key = np.median(corners, axis=0)
        dist = np.sqrt((r - key[0]) ** 2 + (g - key[1]) ** 2 + (b - key[2]) ** 2)
        is_bg_cand = (dist < tol) | ((g > 150) & (g - r > 55) & (g - b > 55))
    elif key_mode == "black":
        lum = r * 0.299 + g * 0.587 + b * 0.114
        is_bg_cand = lum < 22
    else:
        raise ValueError(f"Unknown key_mode: {key_mode}")

    # BFS flood-fill from image border so interior matching hues stay intact
    bg_mask = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg_cand[0, x] and not bg_mask[0, x]:
            bg_mask[0, x] = True
            q.append((0, x))
        if is_bg_cand[h - 1, x] and not bg_mask[h - 1, x]:
            bg_mask[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_bg_cand[y, 0] and not bg_mask[y, 0]:
            bg_mask[y, 0] = True
            q.append((y, 0))
        if is_bg_cand[y, w - 1] and not bg_mask[y, w - 1]:
            bg_mask[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not bg_mask[ny, nx] and is_bg_cand[ny, nx]:
                bg_mask[ny, nx] = True
                q.append((ny, nx))

    if interior_keys and key_mode in ("magenta", "green"):
        # Also remove unmistakable pure chroma holes enclosed between arms/legs
        if key_mode == "magenta":
            pure_hole = (r > 205) & (b > 195) & (g < 70)
        else:
            pure_hole = (g > 200) & (r < 75) & (b < 75)
        bg_mask |= pure_hole

    out = arr.copy()
    out[bg_mask, 3] = 0

    if despill and key_mode == "magenta":
        # Despill magenta fringe on edge pixels adjacent to background
        dilated = np.zeros_like(bg_mask)
        dilated[:-1, :] |= bg_mask[1:, :]
        dilated[1:, :] |= bg_mask[:-1, :]
        dilated[:, :-1] |= bg_mask[:, 1:]
        dilated[:, 1:] |= bg_mask[:, :-1]
        fringe = dilated & (~bg_mask) & ((r > g + 35) & (b > g + 35))
        cap = np.maximum(g, ((r + b) // 2 - 40))
        out[fringe, 0] = np.minimum(out[fringe, 0], cap[fringe])
        out[fringe, 2] = np.minimum(out[fringe, 2], cap[fringe])
    elif despill and key_mode == "green":
        dilated = np.zeros_like(bg_mask)
        dilated[:-1, :] |= bg_mask[1:, :]
        dilated[1:, :] |= bg_mask[:-1, :]
        dilated[:, :-1] |= bg_mask[:, 1:]
        dilated[:, 1:] |= bg_mask[:, :-1]
        fringe = dilated & (~bg_mask) & ((g > r + 25) & (g > b + 25))
        out[fringe, 1] = np.minimum(out[fringe, 1], np.maximum(r, b)[fringe])

    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def crop_to_content(img: Image.Image, alpha_thresh: int = 128, pad: int = 0) -> Image.Image:
    arr = np.array(img.convert("RGBA"))
    ys, xs = np.where(arr[:, :, 3] >= alpha_thresh)
    if len(xs) == 0:
        return img
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(img.width, int(xs.max()) + 1 + pad)
    y1 = min(img.height, int(ys.max()) + 1 + pad)
    return img.crop((x0, y0, x1, y1))


# ---------------------------------------------------------------------------
# 1. LAUNCHER ICONS
# ---------------------------------------------------------------------------

def process_icons() -> None:
    fg_src = RAW_ART / "icon_fg_raw.png"
    bg_src = RAW_ART / "icon_bg_raw.png"
    if not fg_src.is_file() or not bg_src.is_file():
        print("[icons] SKIP: missing icon_fg_raw.png or icon_bg_raw.png")
        return

    UI_DIR.mkdir(parents=True, exist_ok=True)
    bg_raw = Image.open(bg_src).convert("RGB")
    bg_432 = pixel_snap(bg_raw, 144, 144, 432, 432, quantize_colors=48).convert("RGBA")
    bg_512 = pixel_snap(bg_raw, 128, 128, 512, 512, quantize_colors=48).convert("RGBA")

    fg_raw = Image.open(fg_src).convert("RGBA")
    fg_clean = chroma_floodfill_alpha(fg_raw, key_mode="magenta", tol=85.0, despill=True, interior_keys=True)
    fg_crop = crop_to_content(fg_clean, alpha_thresh=128, pad=4)

    # Adaptive foreground (432x432): emblem strictly inside 264x264 safe circle (radius <= 126px -> bounding box <= 252x252 circular fit)
    fw, fh = fg_crop.size
    diag = math.hypot(fw, fh)
    # Use conservative circular fit so slash tips stay cleanly inside 264px diameter circle without clipping!
    max_safe_diam = 228.0
    scale_fg = max_safe_diam / max(diag * 0.90, max(fw, fh))
    nf_w = max(1, int(round(fw * scale_fg)))
    nf_h = max(1, int(round(fh * scale_fg)))
    # Pixel-crisp downsample then nearest or clean Lanczos? Keep pixel edges sharp!
    fg_emblem_432 = fg_crop.resize((nf_w, nf_h), LANCZOS)
    # Hard alpha snap so edges are crisp
    ef_arr = np.array(fg_emblem_432)
    ef_arr[:, :, 3] = np.where(ef_arr[:, :, 3] >= 120, 255, 0)
    # Guarantee every opaque pixel is within radius <= 130px of center (safe circle radius = 132px)
    yy, xx = np.ogrid[:nf_h, :nf_w]
    cy_e, cx_e = (nf_h - 1) / 2.0, (nf_w - 1) / 2.0
    dist_e = np.sqrt((xx - cx_e) ** 2 + (yy - cy_e) ** 2)
    ef_arr[dist_e > 128.0, 3] = 0
    fg_emblem_432 = Image.fromarray(ef_arr, "RGBA")

    adaptive_fg = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    adaptive_fg.alpha_composite(fg_emblem_432, ((432 - nf_w) // 2, (432 - nf_h) // 2))

    # Android 13+ monochrome silhouette (pure white on transparent, carved dark internal detail for legibility)
    m_arr = np.array(adaptive_fg)
    lum = m_arr[:, :, 0] * 0.299 + m_arr[:, :, 1] * 0.587 + m_arr[:, :, 2] * 0.114
    opaque = m_arr[:, :, 3] >= 128
    # Keep bright highlights & steel emblem silhouettes, punch out very dark inner cavities slightly
    mono_alpha = np.where(opaque & (lum > 46), 255, 0).astype(np.uint8)
    mono_rgba = np.zeros_like(m_arr)
    mono_rgba[:, :, 0] = 255
    mono_rgba[:, :, 1] = 255
    mono_rgba[:, :, 2] = 255
    mono_rgba[:, :, 3] = mono_alpha
    adaptive_mono = Image.fromarray(mono_rgba, "RGBA")

    # Main 512x512 icon (emblem larger & bold centered over bg_512)
    scale_512 = 392.0 / max(fw, fh)
    nw5 = max(1, int(round(fw * scale_512)))
    nh5 = max(1, int(round(fh * scale_512)))
    fg_512 = fg_crop.resize((nw5, nh5), LANCZOS)
    f5_arr = np.array(fg_512)
    f5_arr[:, :, 3] = np.where(f5_arr[:, :, 3] >= 120, 255, 0)
    fg_512 = Image.fromarray(f5_arr, "RGBA")
    icon_512 = bg_512.copy()
    icon_512.alpha_composite(fg_512, ((512 - nw5) // 2, (512 - nh5) // 2))

    icon_192 = icon_512.resize((192, 192), LANCZOS)

    bg_432.save(UI_DIR / "icon_adaptive_bg.png", format="PNG")
    adaptive_fg.save(UI_DIR / "icon_adaptive_fg.png", format="PNG")
    adaptive_mono.save(UI_DIR / "icon_monochrome.png", format="PNG")
    icon_512.save(ROOT / "icon.png", format="PNG")
    icon_192.save(UI_DIR / "icon_192.png", format="PNG")

    for p in (UI_DIR / "icon_adaptive_bg.png", UI_DIR / "icon_adaptive_fg.png", UI_DIR / "icon_monochrome.png", UI_DIR / "icon_192.png"):
        write_lossless_import(p)
    # Report safe-circle check
    fg_check = np.array(adaptive_fg)
    ys, xs = np.where(fg_check[:, :, 3] > 0)
    max_r = float(np.sqrt((xs - 215.5) ** 2 + (ys - 215.5) ** 2).max()) if len(xs) else 0.0
    print(f"[icons] OK: 5 launcher icons built | adaptive_fg max_radius={max_r:.1f}px (limit 132px)")


# ---------------------------------------------------------------------------
# 2. LOADING & MENU ARTS (1280x720 WebP 85%)
# ---------------------------------------------------------------------------

LOADING_MAP = {
    "loading_boot_yard.png": "boot_yard.webp",
    "loading_title_yard.png": "title_yard.webp",
    "loading_vs_concrete.png": "vs_concrete.webp",
    "loading_practice_lab.png": "practice_lab.webp",
    "loading_locker_bay.png": "locker_bay.webp",
}


def process_loading() -> None:
    LOADING_DIR.mkdir(parents=True, exist_ok=True)
    done = 0
    for src_name, dst_name in LOADING_MAP.items():
        sp = RAW_ART / src_name
        if not sp.is_file():
            print(f"[loading] SKIP missing: {src_name}")
            continue
        im = Image.open(sp).convert("RGB")
        # Crisp 640x360 pixel grid -> 2x NEAREST -> 1280x720 WebP 85%
        out = pixel_snap(im, 640, 360, 1280, 720, quantize_colors=96)
        dst = LOADING_DIR / dst_name
        out.save(dst, format="WEBP", quality=85, method=6)
        done += 1
        print(f"[loading] {dst_name}: {dst.stat().st_size:,} bytes")
    print(f"[loading] OK: {done}/5 loading arts updated")


# ---------------------------------------------------------------------------
# 3. PORTRAITS (10 Fighters, assets/ui/portraits/<id>.png)
# ---------------------------------------------------------------------------

FIGHTER_IDS = ["datu", "braga", "brooks", "vuk", "sojin", "okafor", "cruz", "tarek", "bekov", "blank"]


def process_portraits() -> None:
    PORTRAITS_DIR.mkdir(parents=True, exist_ok=True)
    done = 0
    for fid in FIGHTER_IDS:
        sp = RAW_ART / f"portrait_{fid}.png"
        if not sp.is_file():
            print(f"[portraits] SKIP missing: portrait_{fid}.png")
            continue
        im = Image.open(sp).convert("RGB")
        out = pixel_snap(im, 64, 64, 96, 96, quantize_colors=40).convert("RGBA")
        dst = PORTRAITS_DIR / f"{fid}.png"
        out.save(dst, format="PNG")
        write_lossless_import(dst)
        done += 1
    print(f"[portraits] OK: {done}/10 portraits -> assets/ui/portraits/")


# ---------------------------------------------------------------------------
# 4. BALEN-ABU DIESEL YARD PARALLAX (6 Layers)
# ---------------------------------------------------------------------------

def _calm_midground(img: Image.Image, y_start: int = 40, y_end: int = 310) -> Image.Image:
    """Subtly lower saturation & contrast in Y=340..610 band so fighters pop cleanly."""
    rgb = img.convert("RGB")
    alpha = img.getchannel("A") if img.mode == "RGBA" else Image.new("L", img.size, 255)
    band = rgb.crop((0, y_start, img.width, y_end))
    band = ImageEnhance.Color(band).enhance(0.68)
    band = ImageEnhance.Contrast(band).enhance(0.76)
    band = ImageEnhance.Brightness(band).enhance(0.84)
    rgb.paste(band, (0, y_start))
    rgb.putalpha(alpha)
    return rgb


def process_arena() -> None:
    ARENA_DIR.mkdir(parents=True, exist_ok=True)

    # bg_sky: 1560x380
    sky_src = RAW_ART / "arena_bg_sky.png"
    if sky_src.is_file():
        sky = pixel_snap(Image.open(sky_src), 780, 190, 1560, 380, quantize_colors=48).convert("RGBA")
        sky.save(ARENA_DIR / "bg_sky.png", optimize=True)
        write_lossless_import(ARENA_DIR / "bg_sky.png")

    # bg_far: 1560x320 transparent sky (magenta chroma)
    far_src = RAW_ART / "arena_bg_far.png"
    if far_src.is_file():
        far_clean = chroma_floodfill_alpha(Image.open(far_src), key_mode="magenta", tol=90.0, despill=True, interior_keys=False)
        far_small = fit_cover(far_clean, 780, 160)
        fa = np.array(far_small)
        fa[:, :, 3] = np.where(fa[:, :, 3] >= 120, 255, 0)
        far_out = Image.fromarray(fa, "RGBA").resize((1560, 320), NEAREST)
        far_out.save(ARENA_DIR / "bg_far.png", optimize=True)
        write_lossless_import(ARENA_DIR / "bg_far.png")

    # bg_mid: 1560x310 calm midground (Y=300..610 -> fighters occupy 418..610)
    mid_src = RAW_ART / "arena_bg_mid.png"
    if mid_src.is_file():
        mid_img = Image.open(mid_src).convert("RGBA")
        mid_out = pixel_snap(mid_img, 780, 155, 1560, 310, quantize_colors=64).convert("RGBA")
        mid_out = _calm_midground(mid_out, 36, 310)
        mid_out.save(ARENA_DIR / "bg_mid.png", optimize=True)
        write_lossless_import(ARENA_DIR / "bg_mid.png")

    # floor_bay: 1560x140 wet reflective concrete anchored at FLOOR_Y=610
    flr_src = RAW_ART / "arena_floor_bay.png"
    if flr_src.is_file():
        flr = pixel_snap(Image.open(flr_src), 780, 70, 1560, 140, quantize_colors=48).convert("RGBA")
        flr.save(ARENA_DIR / "floor_bay.png", optimize=True)
        write_lossless_import(ARENA_DIR / "floor_bay.png")

    # crowd_strip: 1024x128 (4 frames of 256x128 each)
    crw_src = RAW_ART / "arena_crowd_strip.png"
    if crw_src.is_file():
        crw_raw = chroma_floodfill_alpha(Image.open(crw_src), key_mode="magenta", tol=88.0, despill=True, interior_keys=True)
        # Support 2x2 sheet OR horizontal 1x4 strip
        w, h = crw_raw.size
        frames: List[Image.Image] = []
        if w / max(1, h) > 2.2:
            fw = w // 4
            for i in range(4):
                frames.append(crw_raw.crop((i * fw, 0, (i + 1) * fw, h)))
        else:
            hw, hh = w // 2, h // 2
            for r in range(2):
                for c in range(2):
                    frames.append(crw_raw.crop((c * hw, r * hh, (c + 1) * hw, (r + 1) * hh)))
        atlas = Image.new("RGBA", (1024, 128), (0, 0, 0, 0))
        for fi, fr in enumerate(frames[:4]):
            fr_c = crop_to_content(fr, alpha_thresh=120, pad=2)
            # Fit bottom-aligned into 128x64 -> 2x NEAREST -> 256x128
            sc = min(124.0 / max(1, fr_c.width), 62.0 / max(1, fr_c.height))
            nw, nh = max(1, int(round(fr_c.width * sc))), max(1, int(round(fr_c.height * sc)))
            small = fr_c.resize((nw, nh), LANCZOS)
            sa = np.array(small)
            sa[:, :, 3] = np.where(sa[:, :, 3] >= 115, 255, 0)
            cell = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
            cell.alpha_composite(Image.fromarray(sa, "RGBA"), ((128 - nw) // 2, 64 - nh))
            atlas.alpha_composite(cell.resize((256, 128), NEAREST), (fi * 256, 0))
        atlas.save(ARENA_DIR / "crowd_strip.png", optimize=True)
        write_lossless_import(ARENA_DIR / "crowd_strip.png")

    # fg_bumper: 1560x720 (edge steel I-beam bumper derived from generated fg_bumper_raw with transparent center)
    fg_src = RAW_ART / "arena_fg_bumper.png"
    if fg_src.is_file():
        fg_clean = chroma_floodfill_alpha(Image.open(fg_src), key_mode="magenta", tol=88.0, despill=True, interior_keys=True)
        fg_small = fit_cover(fg_clean, 780, 360)
        fga = np.array(fg_small)
        fga[:, :, 3] = np.where(fga[:, :, 3] >= 115, 255, 0)
        # Keep center playable zone [x=90..690, y=0..344] completely unobstructed!
        fga[0:344, 70:710, 3] = 0
        fg_out = Image.fromarray(fga, "RGBA").resize((1560, 720), NEAREST)
        fg_out.save(ARENA_DIR / "fg_bumper.png", optimize=True)
        write_lossless_import(ARENA_DIR / "fg_bumper.png")

    print("[arena] OK: processed Balen-Abu parallax layers")


# ---------------------------------------------------------------------------
# 5. MULTI-FRAME HIT SPARKS & DUST PUFFS (assets/sprites/fx/combat_fx_strip.png)
# ---------------------------------------------------------------------------

def process_fx() -> None:
    FX_DIR.mkdir(parents=True, exist_ok=True)
    # 3 rows x 4 cols of 64x64 cells = 256x192 lossless PNG
    # Row 0: Hit spark burst (amber/white/crimson)
    # Row 1: Block/parry spark (cyan/white)
    # Row 2: Dust puff / scuff cloud (warm concrete grey/ochre)
    atlas = Image.new("RGBA", (256, 192), (0, 0, 0, 0))
    rows_map = [
        ("fx_hit_spark.png", 0),
        ("fx_block_spark.png", 1),
        ("fx_dust_puff.png", 2),
    ]
    found = 0
    for fname, r_idx in rows_map:
        sp = RAW_ART / fname
        if not sp.is_file():
            print(f"[fx] SKIP missing: {fname}")
            continue
        im = chroma_floodfill_alpha(Image.open(sp), key_mode="magenta", tol=86.0, despill=True, interior_keys=True)
        # Slice 2x2 or 1x4
        w, h = im.size
        cells: List[Image.Image] = []
        if w / max(1, h) > 2.2:
            cw = w // 4
            for i in range(4):
                cells.append(im.crop((i * cw, 0, (i + 1) * cw, h)))
        else:
            hw, hh = w // 2, h // 2
            for rr in range(2):
                for cc in range(2):
                    cells.append(im.crop((cc * hw, rr * hh, (cc + 1) * hw, (rr + 1) * hh)))
        for fi, c in enumerate(cells[:4]):
            cc = crop_to_content(c, alpha_thresh=110, pad=2)
            sc = min(56.0 / max(1, cc.width), 56.0 / max(1, cc.height))
            nw, nh = max(1, int(round(cc.width * sc))), max(1, int(round(cc.height * sc)))
            small = cc.resize((nw, nh), LANCZOS)
            sa = np.array(small)
            sa[:, :, 3] = np.where(sa[:, :, 3] >= 110, 255, 0)
            atlas.alpha_composite(Image.fromarray(sa, "RGBA"), (fi * 64 + (64 - nw) // 2, r_idx * 64 + (64 - nh) // 2))
        found += 1
    if found:
        dst = FX_DIR / "combat_fx_strip.png"
        atlas.save(dst, optimize=True)
        write_lossless_import(dst)
        print(f"[fx] OK: {found}/3 rows packed -> assets/sprites/fx/combat_fx_strip.png")


# ---------------------------------------------------------------------------
# 6. UI PLATES, HUD FRAMES & SINGLE-ATLAS ARCADE TOUCH CONTROLS
# ---------------------------------------------------------------------------

def _apply_2px_press_shift(img: Image.Image, darken: float = 0.78) -> Image.Image:
    w, h = img.size
    arr = np.array(img.convert("RGBA"), dtype=np.float32)
    arr[:, :, :3] *= darken
    shifted = Image.new("RGBA", (w, h), (10, 11, 14, 255))
    shifted.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").crop((0, 0, w, h - 2)), (0, 2))
    return shifted


def _tint_brightness(img: Image.Image, mul_rgb: Tuple[float, float, float]) -> Image.Image:
    arr = np.array(img.convert("RGBA"), dtype=np.float32)
    arr[:, :, 0] *= mul_rgb[0]
    arr[:, :, 1] *= mul_rgb[1]
    arr[:, :, 2] *= mul_rgb[2]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def _extract_bevel_plate(src_path: Path, out_w: int, out_h: int, internal_w: int, internal_h: int) -> Image.Image:
    im = Image.open(src_path).convert("RGBA")
    arr = np.array(im)
    # Remove outer border chroma if present
    c_med = np.median(arr[0:4, 0:4, :3].reshape(-1, 3), axis=0)
    if c_med[0] > 170 and c_med[2] > 160 and c_med[1] < 95:
        im = chroma_floodfill_alpha(im, key_mode="magenta", tol=85.0, despill=True, interior_keys=False)
        im = crop_to_content(im, alpha_thresh=128, pad=0)
    res = im.resize((internal_w, internal_h), LANCZOS)
    ra = np.array(res)
    ra[:, :, 3] = np.where(ra[:, :, 3] >= 128, 255, 0)
    return Image.fromarray(ra, "RGBA").resize((out_w, out_h), NEAREST)


def process_ui_and_touch() -> None:
    UI_DIR.mkdir(parents=True, exist_ok=True)

    # 9-slice steel panels & buttons from Nano Banana source plates
    mapping = [
        ("ui_panel_steel.png", "panel_steel.png", 96, 96, 96, 96),
        ("ui_modal_frame.png", "modal_frame.png", 128, 128, 128, 128),
        ("ui_badge_plate.png", "badge_plate.png", 64, 32, 64, 32),
        ("ui_btn_steel.png", "btn_normal.png", 96, 48, 96, 48),
        ("ui_btn_primary.png", "btn_primary_normal.png", 96, 48, 96, 48),
    ]
    for src_name, dst_name, ow, oh, iw, ih in mapping:
        sp = RAW_ART / src_name
        if not sp.is_file():
            print(f"[ui] SKIP missing: {src_name}")
            continue
        plate = _extract_bevel_plate(sp, ow, oh, iw, ih)
        dst = UI_DIR / dst_name
        plate.save(dst, format="PNG")
        write_lossless_import(dst)

        if dst_name == "btn_normal.png":
            hov = _tint_brightness(plate, (1.22, 1.20, 1.15))
            prs = _apply_2px_press_shift(plate, 0.78)
            dis = _tint_brightness(ImageEnhance.Color(plate).enhance(0.18), (0.68, 0.68, 0.72))
            for n, im2 in (("btn_hover.png", hov), ("btn_pressed.png", prs), ("btn_disabled.png", dis)):
                im2.save(UI_DIR / n, format="PNG")
                write_lossless_import(UI_DIR / n)
        elif dst_name == "btn_primary_normal.png":
            hov = _tint_brightness(plate, (1.22, 1.18, 1.10))
            prs = _apply_2px_press_shift(plate, 0.78)
            for n, im2 in (("btn_primary_hover.png", hov), ("btn_primary_pressed.png", prs)):
                im2.save(UI_DIR / n, format="PNG")
                write_lossless_import(UI_DIR / n)

    # HUD frames (portrait, timer, HP/guard bar bezel)
    hud_specs = [
        ("hud_portrait_frame.png", "hud_portrait_frame.png", 80, 80, 80, 80),
        ("hud_bar_frame.png", "hud_bar_frame.png", 128, 32, 128, 32),
        ("hud_timer_frame.png", "hud_timer_frame.png", 96, 68, 96, 68),
    ]
    for src_name, dst_name, ow, oh, iw, ih in hud_specs:
        sp = RAW_ART / src_name
        if not sp.is_file():
            continue
        plate = _extract_bevel_plate(sp, ow, oh, iw, ih)
        dst = UI_DIR / dst_name
        plate.save(dst, format="PNG")
        write_lossless_import(dst)

    # Single batched touch_atlas.png (512x256):
    #   [0,0,160,160]   -> dpad_base (octagonal steel arcade gate)
    #   [160,0,64,64]   -> dpad_puck
    #   [224,0,72,72]   -> btn_L
    #   [296,0,72,72]   -> btn_K
    #   [368,0,72,72]   -> btn_H
    #   [440,0,72,72]   -> btn_G
    #   [160,72,80,80]  -> btn_FIN
    atlas = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    touch_meta = {}
    slots = [
        ("touch_dpad_base.png", "dpad_base", 0, 0, 160, 160),
        ("touch_dpad_puck.png", "dpad_puck", 160, 0, 64, 64),
        ("touch_btn_L.png", "btn_L", 224, 0, 72, 72),
        ("touch_btn_K.png", "btn_K", 296, 0, 72, 72),
        ("touch_btn_H.png", "btn_H", 368, 0, 72, 72),
        ("touch_btn_G.png", "btn_G", 440, 0, 72, 72),
        ("touch_btn_FIN.png", "btn_FIN", 160, 72, 80, 80),
    ]
    found_touch = 0
    for src_name, key, x, y, w, h in slots:
        sp = RAW_ART / src_name
        if not sp.is_file():
            print(f"[touch] SKIP missing: {src_name}")
            continue
        clean = chroma_floodfill_alpha(Image.open(sp), key_mode="magenta", tol=88.0, despill=True, interior_keys=True)
        crop = crop_to_content(clean, alpha_thresh=110, pad=2)
        sc = min((w - 2) / max(1, crop.width), (h - 2) / max(1, crop.height))
        nw, nh = max(1, int(round(crop.width * sc))), max(1, int(round(crop.height * sc)))
        resized = crop.resize((nw, nh), LANCZOS)
        ra = np.array(resized)
        ra[:, :, 3] = np.where(ra[:, :, 3] >= 110, 255, 0)
        tile = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        tile.alpha_composite(Image.fromarray(ra, "RGBA"), ((w - nw) // 2, (h - nh) // 2))
        atlas.alpha_composite(tile, (x, y))
        touch_meta[key] = [x, y, w, h]
        found_touch += 1

    if found_touch:
        dst = UI_DIR / "touch_atlas.png"
        atlas.save(dst, format="PNG")
        write_lossless_import(dst)
        (UI_DIR / "touch_atlas.json").write_text(json.dumps(touch_meta, indent=2), encoding="utf-8")
        print(f"[touch] OK: {found_touch}/7 sprites packed -> assets/ui/touch_atlas.png")
    print("[ui] OK: processed UI steel plates and HUD frames")


# ---------------------------------------------------------------------------
# 7. FIGHTER 17-INDEX LUT QUANTIZER (Nano Banana 2x2 sheets -> tools/raw_renders/<build>/<clip>/)
# ---------------------------------------------------------------------------

def _classify_and_quantize_fighter(rgba: Image.Image) -> np.ndarray:
    """
    Map cleaned fighter RGBA pixels onto DEAD WEIGHT's 17-index semantic LUT:
      0      = transparent
      1      = outline (index 1, also re-stamped 4-way by pack_sprites.py)
      2..4   = skin (warm tan/peach)
      5..7   = top/vest (blue-slate / cool steel / mid-tone vest)
      8..10  = pants/cargo (dark neutral/charcoal/olive-dark)
      11..13 = shoes/hand wraps (light off-white / silver-grey / beige)
      14..16 = accent trim (vivid red/crimson headband, belt, wrist tape)
    """
    arr = np.array(rgba, dtype=np.float32)
    h, w, _ = arr.shape
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    out = np.zeros((h, w), dtype=np.uint8)

    opaque = a >= 120
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    chroma = mx - mn
    sat = np.where(mx > 1.0, chroma / mx, 0.0)

    # Dark outline / near-black hair & crevices -> index 1
    is_outline = opaque & (lum < 34.0)

    # Accent trim (red/crimson headband, belt, wrist tape: strong red dominance & high sat)
    is_accent = opaque & (~is_outline) & (r > 110.0) & ((r - g) > 48.0) & ((r - b) > 38.0) & (sat > 0.36)

    # Skin (warm peach/tan/brown: R >= G >= B, moderate sat, not bright pure crimson)
    is_skin = opaque & (~is_outline) & (~is_accent) & (r > b + 20.0) & (r >= g + 4.0) & (g >= b + 4.0) & (sat > 0.16) & (lum >= 62.0)

    # Shoes / wraps / white trim (low saturation & bright)
    is_wraps = opaque & (~is_outline) & (~is_accent) & (~is_skin) & (lum >= 142.0) & (sat < 0.26)

    # Remaining garments split into Top/Vest (5..7: cooler blue/slate/teal or higher midtone) vs Pants (8..10: neutral dark charcoal)
    rem = opaque & (~is_outline) & (~is_accent) & (~is_skin) & (~is_wraps)
    is_top = rem & (((b - r) > 10.0) | ((b - g) > 6.0) | ((lum >= 78.0) & (np.arange(h)[:, None] < h * 0.58)))
    is_pants = rem & (~is_top)

    def assign_ramp(mask: np.ndarray, base_idx: int, lo_cut: float, hi_cut: float) -> None:
        if not np.any(mask):
            return
        vals = lum[mask]
        # Blend absolute cuts with percentile so every zone always has crisp 3-tone shading!
        p33 = np.percentile(vals, 30) * 0.6 + lo_cut * 0.4
        p66 = np.percentile(vals, 72) * 0.6 + hi_cut * 0.4
        idx = np.full(vals.shape, base_idx + 1, dtype=np.uint8)
        idx[vals < p33] = base_idx
        idx[vals >= p66] = base_idx + 2
        out[mask] = idx

    out[is_outline] = 1
    assign_ramp(is_skin, 2, 105.0, 175.0)
    assign_ramp(is_top, 5, 62.0, 108.0)
    assign_ramp(is_pants, 8, 46.0, 82.0)
    assign_ramp(is_wraps, 11, 162.0, 212.0)
    assign_ramp(is_accent, 14, 92.0, 148.0)
    return out


def _indices_to_raw_rgba(indices: np.ndarray) -> Image.Image:
    h, w = indices.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    nz = indices > 0
    vals = np.minimum(255, indices[nz].astype(np.int32) * 15 + 7).astype(np.uint8)
    rgba[nz, 0] = vals
    rgba[nz, 1] = vals
    rgba[nz, 2] = vals
    rgba[nz, 3] = 255
    return Image.fromarray(rgba, "RGBA")


def _split_sprite_grid(sheet_rgba: Image.Image) -> List[Image.Image]:
    """Split a 2x2 or 1x4 sprite sheet cleanly into 4 frame crops."""
    w, h = sheet_rgba.size
    frames: List[Image.Image] = []
    if w / max(1, h) > 2.2:
        cw = w // 4
        for i in range(4):
            frames.append(sheet_rgba.crop((i * cw, 0, (i + 1) * cw, h)))
    else:
        hw, hh = w // 2, h // 2
        for r in range(2):
            for c in range(2):
                frames.append(sheet_rgba.crop((c * hw, r * hh, (c + 1) * hw, (r + 1) * hh)))
    return frames


BUILD_TARGET_CORE_H = {
    "lean": 94,
    "balanced": 98,
    "heavy": 103,
}

CLIPS = ["idle", "walk", "strike_5L", "strike_5H", "strike_5K", "block", "hitstun"]


def process_sprites(builds: List[str]) -> None:
    expected_floor_py = 112
    cell = 128

    for build in builds:
        target_h = BUILD_TARGET_CORE_H.get(build, 98)
        # First calibrate scale factor from the build's idle sheet so ALL clips keep consistent body proportions!
        idle_path = RAW_ART / f"sprite_{build}_idle.png"
        if not idle_path.is_file():
            print(f"[sprites] SKIP build '{build}': missing {idle_path.name}")
            continue

        idle_clean = chroma_floodfill_alpha(Image.open(idle_path), key_mode="magenta", tol=88.0, despill=True, interior_keys=True)
        idle_frames = [crop_to_content(f, alpha_thresh=120, pad=2) for f in _split_sprite_grid(idle_clean)]
        ref_heights = [f.height for f in idle_frames if f.height > 10]
        median_h = float(np.median(ref_heights)) if ref_heights else 200.0
        build_scale = target_h / median_h

        for clip in CLIPS:
            sp = RAW_ART / f"sprite_{build}_{clip}.png"
            if not sp.is_file():
                print(f"[sprites] SKIP missing: {sp.name}")
                continue
            sheet_clean = chroma_floodfill_alpha(Image.open(sp), key_mode="magenta", tol=88.0, despill=True, interior_keys=True)
            raw_frames = _split_sprite_grid(sheet_clean)
            out_dir = SPRITES_RAW_DIR / build / clip
            out_dir.mkdir(parents=True, exist_ok=True)
            frames_meta = []

            for fi, fr in enumerate(raw_frames[:4]):
                cropped = crop_to_content(fr, alpha_thresh=120, pad=2)
                # Use build-locked scale, clamping only if extended strike/kick exceeds 120px width or 110px height
                sc = build_scale
                if cropped.width * sc > 118.0:
                    sc = 118.0 / cropped.width
                if cropped.height * sc > 106.0:
                    sc = min(sc, 106.0 / cropped.height)

                nw = max(8, int(round(cropped.width * sc)))
                nh = max(8, int(round(cropped.height * sc)))
                small = cropped.resize((nw, nh), LANCZOS)
                sa = np.array(small)
                # Hard alpha threshold for crisp pixel silhouette
                sa[:, :, 3] = np.where(sa[:, :, 3] >= 112, 255, 0)
                small = Image.fromarray(sa, "RGBA")

                # Compute bottom-foot horizontal centroid so fighter stays planted at x=64, y=112
                ys, xs = np.where(sa[:, :, 3] > 0)
                if len(xs) > 0:
                    bot_cut = int(ys.max()) - max(3, int(nh * 0.14))
                    bot_xs = xs[ys >= bot_cut]
                    foot_cx_local = float(np.median(bot_xs)) if len(bot_xs) > 0 else nw * 0.5
                    # Clamp placement strictly inside [2..125] with >=1px border for index-1 outline!
                    if clip in ("strike_5L", "strike_5H", "strike_5K"):
                        # Keep feet anchored slightly left so punches/kicks extend forward toward right
                        dx = int(round(56.0 - foot_cx_local))
                    else:
                        dx = int(round(64.0 - foot_cx_local))
                    dx = max(2, min(cell - nw - 2, dx))
                    dy = expected_floor_py - nh
                    dy = max(2, min(cell - nh - 2, dy))
                    foot_anchor_x = float(dx + foot_cx_local)
                else:
                    dx, dy, foot_anchor_x = (cell - nw) // 2, expected_floor_py - nh, 64.0

                canvas_rgba = Image.new("RGBA", (cell, cell), (0, 0, 0, 0))
                canvas_rgba.alpha_composite(small, (dx, dy))
                idx_map = _classify_and_quantize_fighter(canvas_rgba)
                raw_indexed = _indices_to_raw_rgba(idx_map)
                fname = f"frame_{fi:04d}.png"
                raw_indexed.save(out_dir / fname, format="PNG")
                frames_meta.append({
                    "file": fname,
                    "source_frame": fi,
                    "sockets": {
                        "foot_anchor": {"sub_x": round(foot_anchor_x, 2), "sub_y": float(expected_floor_py)}
                    },
                })

            manifest = {
                "build": build,
                "clip": clip,
                "mode": "indexed",
                "cell_size": [cell, cell],
                "expected_floor_py": expected_floor_py,
                "target_core_height_px": float(target_h),
                "max_foot_drift_px": 0.0,
                "frames": frames_meta,
            }
            (out_dir / "sockets.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            print(f"[sprites] {build}/{clip}: wrote {len(frames_meta)} indexed frames (scale={build_scale:.3f})")


# ---------------------------------------------------------------------------
# 8. FULL VISUAL PROOF CONTACT SHEETS
# ---------------------------------------------------------------------------

def build_icons_and_loading_proof() -> None:
    CATALOG.mkdir(parents=True, exist_ok=True)
    cw, ch = 1280, 920
    canvas = Image.new("RGBA", (cw, ch), (14, 16, 20, 255))
    d = ImageDraw.Draw(canvas)
    f_title = load_font("assets/fonts/DW_IronStencil.ttf", 26)
    f_sm = load_font("assets/fonts/DW_LedgerUI.ttf", 13)

    d.rectangle([0, 0, cw, 52], fill=(10, 11, 15, 255))
    d.line([(0, 52), (cw, 52)], fill=(218, 146, 36, 255), width=2)
    d.text((20, 14), "DEAD WEIGHT | LAUNCHER ICONS (264PX SAFE CIRCLE) & 5 LOADING SCREENS", fill=(238, 228, 210, 255), font=f_title)

    # Row 1: 5 Launcher Icons
    icon_specs = [
        ("icon.png (512)", ROOT / "icon.png", 176, False),
        ("icon_192.png", UI_DIR / "icon_192.png", 176, False),
        ("adaptive_fg + 264 safe", UI_DIR / "icon_adaptive_fg.png", 176, True),
        ("adaptive_bg (432)", UI_DIR / "icon_adaptive_bg.png", 176, False),
        ("monochrome + 264 safe", UI_DIR / "icon_monochrome.png", 176, True),
    ]
    for i, (lbl, p, sz, draw_safe) in enumerate(icon_specs):
        x0 = 28 + i * 248
        y0 = 78
        # Checkerboard backing behind transparent icons
        d.rectangle([x0 - 2, y0 - 2, x0 + sz + 2, y0 + sz + 2], fill=(32, 34, 40, 255), outline=(92, 98, 110, 255), width=2)
        if p.is_file():
            im = Image.open(p).convert("RGBA").resize((sz, sz), NEAREST)
            canvas.alpha_composite(im, (x0, y0))
        if draw_safe:
            # 264/432 safe circle overlay
            sr = (264.0 / 432.0) * sz * 0.5
            cx, cy = x0 + sz * 0.5, y0 + sz * 0.5
            d.ellipse([cx - sr, cy - sr, cx + sr, cy + sr], outline=(255, 196, 48, 240), width=2)
        d.text((x0, y0 + sz + 8), lbl, fill=(232, 185, 107, 255), font=f_sm)

    # Preview composite adaptive icon (bg + fg)
    d.text((28, 294), "5 LOADING & MENU SCREENS (1280x720 WebP 85% -> ANCHORED TO docs/art_style_anchor.png)", fill=(232, 185, 107, 255), font=f_sm)
    load_cards = [
        ("boot_yard.webp", 28, 326, 396, 223),
        ("title_yard.webp", 442, 326, 396, 223),
        ("vs_concrete.webp", 856, 326, 396, 223),
        ("practice_lab.webp", 28, 594, 396, 223),
        ("locker_bay.webp", 442, 594, 396, 223),
    ]
    for fname, x0, y0, tw, th in load_cards:
        lp = LOADING_DIR / fname
        d.rectangle([x0 - 2, y0 - 2, x0 + tw + 2, y0 + th + 2], outline=(90, 96, 108, 255), width=2)
        if lp.is_file():
            im = Image.open(lp).convert("RGBA").resize((tw, th), LANCZOS)
            canvas.alpha_composite(im, (x0, y0))
            kb = lp.stat().st_size / 1024.0
            d.text((x0, y0 + th + 6), f"{fname} ({kb:.1f} KB)", fill=(214, 220, 230, 255), font=f_sm)

    # Put docs/art_style_anchor.png thumbnail in slot 6 for instant visual comparison!
    anch = ROOT / "docs" / "art_style_anchor.png"
    if anch.is_file():
        x0, y0, tw, th = 856, 594, 396, 223
        d.rectangle([x0 - 2, y0 - 2, x0 + tw + 2, y0 + th + 2], outline=(232, 185, 107, 255), width=2)
        im = fit_cover(Image.open(anch).convert("RGBA"), tw, th)
        canvas.alpha_composite(im, (x0, y0))
        d.text((x0, y0 + th + 6), "STYLE ANCHOR: docs/art_style_anchor.png", fill=(232, 185, 107, 255), font=f_sm)

    out_p = CATALOG / "icons_and_loading_proof.png"
    canvas.convert("RGB").save(out_p, format="PNG")
    print(f"[proof] Wrote {out_p.relative_to(ROOT).as_posix()}")


def build_ui_kit_proof() -> None:
    CATALOG.mkdir(parents=True, exist_ok=True)
    cw, ch = 1280, 920
    canvas = Image.new("RGBA", (cw, ch), (14, 16, 20, 255))
    d = ImageDraw.Draw(canvas)
    f_title = load_font("assets/fonts/DW_IronStencil.ttf", 21)
    f_ui = load_font("assets/fonts/DW_LedgerUI.ttf", 15)
    f_sm = load_font("assets/fonts/DW_LedgerUI.ttf", 12)

    d.rectangle([0, 0, cw, 52], fill=(10, 11, 15, 255))
    d.line([(0, 52), (cw, 52)], fill=(218, 146, 36, 255), width=2)
    d.text((20, 16), "DEAD WEIGHT | UI STEEL PLATES, HUD FRAMES, 10 PORTRAITS & ARCADE TOUCH CONTROLS", fill=(238, 228, 210, 255), font=f_title)

    # Row 1: Panels & HUD frames
    d.text((24, 68), "9-SLICE STEEL PLATES & HUD BEZELS", fill=(232, 185, 107, 255), font=f_sm)
    for lbl, fname, x, y, w, h in [
        ("panel_steel", "panel_steel.png", 24, 92, 164, 110),
        ("modal_frame", "modal_frame.png", 206, 92, 200, 110),
        ("badge_plate", "badge_plate.png", 424, 92, 168, 54),
        ("hud_timer_frame", "hud_timer_frame.png", 610, 92, 116, 76),
        ("hud_bar_frame", "hud_bar_frame.png", 744, 92, 340, 52),
        ("hud_portrait_frame", "hud_portrait_frame.png", 1102, 92, 110, 110),
    ]:
        p = UI_DIR / fname
        if p.is_file():
            canvas.alpha_composite(Image.open(p).convert("RGBA").resize((w, h), NEAREST), (x, y))
        d.text((x + 6, y + h + 4), lbl, fill=(205, 210, 220, 255), font=f_sm)

    # Row 2: Standard & Primary buttons
    d.text((24, 244), "BUTTON STATES (NORMAL / HOVER / PRESSED +2px / DISABLED / PRIMARY)", fill=(232, 185, 107, 255), font=f_sm)
    btns = [
        ("btn_normal.png", "NORMAL"), ("btn_hover.png", "HOVER"),
        ("btn_pressed.png", "PRESSED"), ("btn_disabled.png", "DISABLED"),
        ("btn_primary_normal.png", "PLAY CTA"), ("btn_primary_hover.png", "PLAY HOV"),
    ]
    for i, (fn, txt) in enumerate(btns):
        bx = 24 + i * 206
        p = UI_DIR / fn
        if p.is_file():
            canvas.alpha_composite(Image.open(p).convert("RGBA").resize((192, 60), NEAREST), (bx, 268))
        d.text((bx + 24, 289 + (2 if "pressed" in fn else 0)), txt, fill=(242, 236, 224, 255), font=f_ui)

    # Row 3: All 10 Pixel Portraits
    d.text((24, 356), "ALL 10 FIGHTER PIXEL PORTRAITS (assets/ui/portraits/*.png)", fill=(232, 185, 107, 255), font=f_sm)
    pframe = Image.open(UI_DIR / "hud_portrait_frame.png").convert("RGBA") if (UI_DIR / "hud_portrait_frame.png").is_file() else None
    for i, fid in enumerate(FIGHTER_IDS):
        px = 24 + i * 124
        py = 382
        pp = PORTRAITS_DIR / f"{fid}.png"
        if pp.is_file():
            canvas.alpha_composite(Image.open(pp).convert("RGBA").resize((96, 96), NEAREST), (px + 4, py + 4))
        if pframe is not None:
            # Show portrait framed nicely using outer border or dark border
            d.rectangle([px + 2, py + 2, px + 102, py + 102], outline=(218, 146, 36, 210), width=2)
        d.text((px + 12, py + 108), fid.upper(), fill=(232, 226, 214, 255), font=f_sm)

    # Row 4: Arcade Touch Atlas + Combat FX Atlas
    d.text((24, 532), "WEATHERED METALLIC ARCADE TOUCH ATLAS (1 DRAW CALL: assets/ui/touch_atlas.png)", fill=(232, 185, 107, 255), font=f_sm)
    ta = UI_DIR / "touch_atlas.png"
    if ta.is_file():
        d.rectangle([22, 558, 706, 902], fill=(24, 26, 32, 255), outline=(72, 78, 92, 255), width=2)
        canvas.alpha_composite(Image.open(ta).convert("RGBA").resize((680, 340), NEAREST), (24, 560))

    d.text((736, 532), "COMBAT FX ATLAS (SPK / BLK / DUST)", fill=(232, 185, 107, 255), font=f_sm)
    fxa = FX_DIR / "combat_fx_strip.png"
    if fxa.is_file():
        d.rectangle([734, 558, 1250, 902], fill=(20, 22, 28, 255), outline=(72, 78, 92, 255), width=2)
        canvas.alpha_composite(Image.open(fxa).convert("RGBA").resize((452, 339), NEAREST), (764, 561))

    out_p = CATALOG / "ui_kit_proof.png"
    canvas.convert("RGB").save(out_p, format="PNG")
    print(f"[proof] Wrote {out_p.relative_to(ROOT).as_posix()}")


def _colorize_lut_2x(cell_rgba: Image.Image, pal_hex: List[str], is_p2: bool) -> Image.Image:
    lut: List[Tuple[int, int, int, int]] = [(0, 0, 0, 0)]
    for i in range(1, 17):
        r, g, b = hex_to_rgb(pal_hex[i])
        if is_p2:
            if i == 14:
                r, g, b = (24, 92, 114)
            elif i == 15:
                r, g, b = (46, 176, 206)
            elif i == 16:
                r, g, b = (146, 236, 252)
            elif 5 <= i <= 7:
                r = int(r * 0.85)
                g = min(255, int(g * 1.04))
                b = min(255, int(b * 1.18 + 14))
        lut.append((r, g, b, 255))
    arr = np.array(cell_rgba.convert("RGBA"))
    out = np.zeros_like(arr)
    nz = arr[:, :, 3] >= 128
    idx = np.clip(arr[nz, 0] // 15, 0, 16)
    lut_arr = np.array(lut, dtype=np.uint8)
    out[nz] = lut_arr[idx]
    return Image.fromarray(out, "RGBA").resize((cell_rgba.width * 2, cell_rgba.height * 2), NEAREST)


def build_arena_proof() -> None:
    CATALOG.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGBA", (1280, 720), (18, 20, 25, 255))
    ox = -140
    for fname, pos in [("bg_sky.png", (ox, 0)), ("bg_far.png", (ox, 80)), ("bg_mid.png", (ox, 300)), ("floor_bay.png", (ox, 610))]:
        p = ARENA_DIR / fname
        if p.is_file():
            canvas.alpha_composite(Image.open(p).convert("RGBA"), pos)
    crp = ARENA_DIR / "crowd_strip.png"
    if crp.is_file():
        f0 = Image.open(crp).convert("RGBA").crop((0, 0, 256, 128))
        canvas.alpha_composite(f0, (640 + 510 - 128, 546 - 64))

    roster = {f["id"]: f for f in json.loads((ROOT / "data" / "roster.json").read_text(encoding="utf-8"))["fighters"]}
    d = ImageDraw.Draw(canvas)
    for cx, fid, is_p2 in [(475, "datu", False), (805, "braga", True)]:
        f_data = roster[fid]
        b = str(f_data["body_build"]).lower()
        sock = json.loads((SPRITES_VERIFIED_DIR / b / "sockets.json").read_text(encoding="utf-8"))
        ic = sock["clips"]["idle"]
        reg = ic["frames"][0]["region"]
        with Image.open(SPRITES_VERIFIED_DIR / b / ic["strip_file"]) as strip:
            cell = strip.convert("RGBA").crop((reg[0], reg[1], reg[0] + reg[2], reg[1] + reg[3]))
        sp = _colorize_lut_2x(cell, f_data["palette_17_hex"], is_p2)
        if is_p2:
            sp = sp.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        d.ellipse([cx - 52, 602, cx + 52, 618], fill=(0, 0, 0, 120))
        canvas.alpha_composite(sp, (cx - 128, 610 - 112 * 2))
        my = 610 - 210
        if not is_p2:
            d.polygon([(cx, my + 12), (cx - 9, my - 4), (cx + 9, my - 4)], fill=(224, 68, 56, 240))
        else:
            d.polygon([(cx, my - 6), (cx + 9, my + 4), (cx, my + 14), (cx - 9, my + 4)], fill=(56, 204, 230, 240))

    fgp = ARENA_DIR / "fg_bumper.png"
    if fgp.is_file():
        canvas.alpha_composite(Image.open(fgp).convert("RGBA"), (ox, 0))

    # Overlay minimal HUD preview (portraits + HP bars + timer + FrameMeter + touch cluster!)
    f_stencil = load_font("assets/fonts/DW_IronStencil.ttf", 28)
    f_ui = load_font("assets/fonts/DW_LedgerUI.ttf", 14)
    # Top HUD bar preview @ pad_t=44
    d = ImageDraw.Draw(canvas)
    for pid, is_p2, x_port, x_bar in [("datu", False, 20, 96), ("braga", True, 1190, 700)]:
        pp = PORTRAITS_DIR / f"{pid}.png"
        if pp.is_file():
            pim = Image.open(pp).convert("RGBA").resize((68, 68), NEAREST)
            if is_p2:
                pim = pim.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            canvas.alpha_composite(pim, (x_port, 46))
        d.rectangle([x_port - 2, 44, x_port + 70, 116], outline=(218, 146, 36, 240), width=2)
        bar_col = (218, 66, 54, 255) if not is_p2 else (52, 196, 224, 255)
        d.rectangle([x_bar, 68, x_bar + 484, 90], fill=(22, 24, 30, 230), outline=(140, 148, 162, 230), width=2)
        d.rectangle([x_bar + 3, 71, x_bar + 481, 87], fill=bar_col)
        d.rectangle([x_bar, 94, x_bar + 484, 104], fill=(22, 24, 30, 220), outline=(120, 126, 138, 220), width=1)
        d.rectangle([x_bar + 2, 96, x_bar + 420, 102], fill=(235, 184, 66, 255))
        d.text((x_bar + (4 if not is_p2 else 412), 46), pid.upper(), fill=(242, 236, 222, 255), font=f_ui)

    # Timer box
    d.rectangle([596, 44, 684, 108], fill=(18, 20, 26, 235), outline=(218, 146, 36, 255), width=2)
    d.text((622, 60), "99", fill=(246, 224, 174, 255), font=f_stencil)

    # FrameMeter preview BELOW FLOOR_Y=610 (y=616..656, ZERO overlap on fighters' legs!)
    d.rectangle([410, 616, 870, 656], fill=(14, 16, 22, 220), outline=(196, 132, 43, 210), width=1)
    d.text((420, 622), "FRAME METER (BELOW FLOOR_Y=610) | START 5f | ACT 3f | REC 9f", fill=(240, 230, 210, 255), font=load_font("assets/fonts/DW_LedgerUI.ttf", 11))

    # Hype apron preview (y=662..710)
    d.rectangle([430, 662, 850, 710], fill=(18, 20, 26, 235), outline=(120, 126, 138, 230), width=2)
    d.text((555, 668), "BALEN-ABU // HYPE", fill=(242, 232, 212, 255), font=load_font("assets/fonts/DW_LedgerUI.ttf", 12))
    d.rectangle([444, 690, 634, 702], fill=(240, 172, 48, 255))
    d.rectangle([646, 690, 836, 702], fill=(64, 202, 234, 255))

    # Subtle touch atlas preview in corners
    ta = UI_DIR / "touch_atlas.png"
    if ta.is_file():
        t_im = Image.open(ta).convert("RGBA")
        canvas.alpha_composite(t_im.crop((0, 0, 160, 160)).resize((152, 152), NEAREST), (96, 478))
        canvas.alpha_composite(t_im.crop((160, 0, 224, 64)).resize((56, 56), NEAREST), (144, 526))
        for k, (x, y, w, h), pos in [
            ("L", (224, 0, 72, 72), (1022, 514)),
            ("H", (368, 0, 72, 72), (1074, 462)),
            ("K", (296, 0, 72, 72), (1074, 566)),
            ("G", (440, 0, 72, 72), (1126, 514)),
            ("FIN", (160, 72, 80, 80), (930, 410)),
        ]:
            canvas.alpha_composite(t_im.crop((x, y, x + w, y + h)).resize((64, 64), NEAREST), pos)

    out_p = CATALOG / "arena_balen_abu_proof.png"
    canvas.convert("RGB").save(out_p, format="PNG")
    print(f"[proof] Wrote {out_p.relative_to(ROOT).as_posix()}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", default="all", choices=["all", "icons", "loading", "portraits", "arena", "fx", "ui", "sprites", "proofs"])
    parser.add_argument("--builds", default="lean,balanced,heavy")
    args = parser.parse_args()
    st = args.stage

    if st in ("all", "icons"):
        process_icons()
    if st in ("all", "loading"):
        process_loading()
    if st in ("all", "portraits"):
        process_portraits()
    if st in ("all", "arena"):
        process_arena()
    if st in ("all", "fx"):
        process_fx()
    if st in ("all", "ui"):
        process_ui_and_touch()
    if st in ("all", "sprites"):
        process_sprites([b.strip() for b in args.builds.split(",") if b.strip()])
    if st in ("all", "proofs"):
        build_icons_and_loading_proof()
        build_ui_kit_proof()
        build_arena_proof()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
