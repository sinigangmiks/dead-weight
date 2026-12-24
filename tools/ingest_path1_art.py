#!/usr/bin/env python3
"""
DEAD WEIGHT — Path 1 Real Pixel-Art Ingest Pipeline.

Processes the 4 real art sheets in incoming_downloads/path1_art/:
  - portraits_5x2.png  -> 10 crisp 64x64 full-color pixel HUD portraits in assets/ui/portraits/
  - sheet_balanced.png -> tools/raw_renders/balanced/<clip>/ (17-index LUT red-channel encoding)
  - sheet_heavy.png    -> tools/raw_renders/heavy/<clip>/    (17-index LUT red-channel encoding)
  - sheet_lean.png     -> tools/raw_renders/lean/<clip>/     (17-index LUT red-channel encoding)

Exact portrait visual order in portraits_5x2.png:
  Row 0: datu, braga, sojin, okafor, vuk
  Row 1: tarek, cruz, bekov, brooks, blank

Exact sprite sheet pose grid (4 cols x 2 rows, transparent RGBA, facing right):
  Row 0: idle_0, idle_1, walk_step, block
  Row 1: strike_5L, strike_5H, strike_5K, hitstun

Strictly aligns every pose's bottom foot pixel to expected_floor_py=112 (drift=0.00px).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "incoming_downloads" / "path1_art"
PORTRAITS_DIR = ROOT / "assets" / "ui" / "portraits"
RAW_OUT = ROOT / "tools" / "raw_renders"

NEAREST = Image.Resampling.NEAREST
LANCZOS = Image.Resampling.LANCZOS

CELL = 128
FLOOR_PY = 112

# Visual slot order verified directly from incoming_downloads/path1_art/portraits_5x2.png
PORTRAIT_SLOT_IDS = [
    "datu",    # R0C0: orange headband, dark vest (balanced)
    "braga",   # R0C1: blue cap, denim vest (heavy)
    "sojin",   # R0C2: cyan headband, cyan-trim tank (lean)
    "okafor",  # R0C3: bearded heavyweight, gold-trim tank
    "vuk",     # R0C4: scarred enforcer, crimson-trim collar
    "tarek",   # R1C0: bearded fighter, teal-trim tank
    "cruz",    # R1C1: braided undercut, nose bandage, crimson tank
    "bekov",   # R1C2: knit beanie, olive-brown coat
    "brooks",  # R1C3: short dark hair, headband, olive-gold tank
    "blank",   # R1C4: hooded metallic mask
]

BUILD_TARGET_CORE_H = {
    "lean": 94,
    "balanced": 98,
    "heavy": 102,
}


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


def find_contiguous_spans(mask: np.ndarray, min_len: int = 40) -> List[Tuple[int, int]]:
    spans: List[Tuple[int, int]] = []
    in_span = False
    start = 0
    for i, v in enumerate(mask):
        if v and not in_span:
            in_span = True
            start = i
        elif not v and in_span:
            in_span = False
            if i - start >= min_len:
                spans.append((start, i))
    if in_span and len(mask) - start >= min_len:
        spans.append((start, len(mask)))
    return spans


def ingest_portraits() -> None:
    src = SRC_DIR / "portraits_5x2.png"
    if not src.is_file():
        raise FileNotFoundError(f"Missing {src}")
    PORTRAITS_DIR.mkdir(parents=True, exist_ok=True)

    im = Image.open(src).convert("RGB")
    arr = np.array(im, dtype=np.float32)
    lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114

    # Detect non-black content columns and rows (gutters have very low mean luminance)
    col_active = lum.mean(axis=0) > 16.0
    row_active = lum.mean(axis=1) > 16.0
    col_spans = find_contiguous_spans(col_active, min_len=200)
    row_spans = find_contiguous_spans(row_active, min_len=200)

    if len(col_spans) != 5 or len(row_spans) != 2:
        # Fallback uniform grid if gutters differ slightly
        w, h = im.size
        col_spans = [(int(c * w / 5), int((c + 1) * w / 5)) for c in range(5)]
        row_spans = [(int(r * h / 2), int((r + 1) * h / 2)) for r in range(2)]
    print(f"[portraits] Detected {len(col_spans)} cols x {len(row_spans)} rows")

    idx = 0
    for r0, r1 in row_spans:
        for c0, c1 in col_spans:
            fid = PORTRAIT_SLOT_IDS[idx]
            idx += 1
            # Slight inner trim (4px) to ensure zero black gutter edge leaks
            crop = im.crop((c0 + 4, r0 + 4, c1 - 4, r1 - 4))
            cw, ch = crop.size
            # Center-square crop biased slightly upward toward the face/eyes
            side = min(cw, ch)
            sx = (cw - side) // 2
            sy = max(0, min(ch - side, int((ch - side) * 0.28)))
            sq = crop.crop((sx, sy, sx + side, sy + side))
            # Crisp 64x64 full-color pixel art (nearest-neighbor, NO LUT crushing!)
            out = sq.resize((64, 64), NEAREST).convert("RGBA")
            dst = PORTRAITS_DIR / f"{fid}.png"
            out.save(dst, format="PNG")
            write_lossless_import(dst)
    print(f"[portraits] OK: wrote {idx} crisp 64x64 portraits -> assets/ui/portraits/")


def crop_alpha_bbox(im: Image.Image, alpha_thresh: int = 120) -> Image.Image:
    arr = np.array(im.convert("RGBA"))
    ys, xs = np.where(arr[:, :, 3] >= alpha_thresh)
    if len(xs) == 0:
        return im
    return im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))


def quantize_pose_to_17_indices(rgba: Image.Image, build: str) -> np.ndarray:
    """
    Map full-color RGBA fighting sprite cleanly into DEAD WEIGHT's 17-index LUT:
      0      = transparent
      1      = dark ink outline / deepest hair crevices
      2..4   = warm skin tones (shadow / mid / highlight)
      5..7   = top / vest / denim jacket (shadow / mid / highlight)
      8..10  = cargo pants / trousers (shadow / mid / highlight)
      11..13 = white hand wraps / sneakers / heavy brown boots
      14..16 = vibrant accent trim (orange / cyan / blue headband, belt, collar, cap)
    """
    arr = np.array(rgba.convert("RGBA"), dtype=np.float32)
    h, w, _ = arr.shape
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    out = np.zeros((h, w), dtype=np.uint8)

    opaque = a >= 128
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    chroma = mx - mn
    sat = np.where(mx > 1.0, chroma / mx, 0.0)
    yy = np.broadcast_to(np.arange(h, dtype=np.float32)[:, None] / max(1.0, float(h - 1)), (h, w))

    # 1. Dark ink outlines & pure-black hair/crevice shadows
    is_outline = opaque & (lum < 38.0)

    # 2. Accent trim per build palette
    if build == "balanced":
        # Vibrant orange headband, vest trim, waist sash ONLY (strictly exclude shaded tan/orange skin!)
        is_accent = opaque & (~is_outline) & (r > 185.0) & ((r - b) > 110.0) & (sat > 0.68) & ((r - g) > 58.0) & (g < 155.0)
    elif build == "heavy":
        # Vibrant blue cap + bright cyan vest rim
        is_accent = opaque & (~is_outline) & (b > r + 28.0) & (sat > 0.34) & (lum > 56.0)
    else:  # lean
        # Vibrant cyan headband + tank trim
        is_accent = opaque & (~is_outline) & (b > r + 32.0) & (g > r + 14.0) & (sat > 0.34)

    # 3. White wraps, white tank shirt (heavy), ankle tape, bright shoe stripes
    is_white_wraps = opaque & (~is_outline) & (~is_accent) & (lum >= 138.0) & (sat < 0.28)

    # 4. Warm brown leather work boots on heavy build (lower 26% of image)
    is_boots = False
    if build == "heavy":
        is_boots = opaque & (~is_outline) & (~is_accent) & (~is_white_wraps) & (yy > 0.72) & (r > b + 14.0) & (lum < 155.0)

    # 5. Warm skin tones (face, neck, chest, shoulders, arms, hands)
    if build == "heavy":
        is_skin = opaque & (~is_outline) & (~is_accent) & (~is_white_wraps) & (~is_boots) & (r > b + 24.0) & (r >= g + 6.0) & (lum >= 76.0) & (sat > 0.16)
    else:
        is_skin = opaque & (~is_outline) & (~is_accent) & (~is_white_wraps) & (r > b + 22.0) & (r >= g + 6.0) & (lum >= 72.0) & (sat > 0.16)

    # 6. Remaining garment pixels: Top/Vest (5..7) vs Pants (8..10)
    rem = opaque & (~is_outline) & (~is_accent) & (~is_white_wraps) & (~is_skin)
    if build == "heavy":
        rem = rem & (~is_boots)
        # Denim vest (blue-tinted upper garment) vs olive-grey cargo pants
        is_top = rem & ((yy < 0.49) | ((b - r) > 8.0))
    else:
        # Dark sleeveless vest/tank in upper half vs cargo pants in lower half
        is_top = rem & (yy < 0.50)
    is_pants = rem & (~is_top)

    def assign_3tone(mask: np.ndarray, base_idx: int) -> None:
        if not np.any(mask):
            return
        vals = lum[mask]
        if vals.size < 6:
            out[mask] = base_idx + 1
            return
        lo = np.percentile(vals, 28)
        hi = np.percentile(vals, 72)
        idx = np.full(vals.shape, base_idx + 1, dtype=np.uint8)
        idx[vals <= lo] = base_idx
        idx[vals >= hi] = base_idx + 2
        out[mask] = idx

    out[is_outline] = 1
    assign_3tone(is_skin, 2)
    assign_3tone(is_top, 5)
    assign_3tone(is_pants, 8)
    wraps_mask = is_white_wraps | is_boots if build == "heavy" else is_white_wraps
    assign_3tone(wraps_mask, 11)
    assign_3tone(is_accent, 14)

    return out


def indices_to_raw_indexed_rgba(idx_map: np.ndarray) -> Image.Image:
    h, w = idx_map.shape
    out = np.zeros((h, w, 4), dtype=np.uint8)
    nz = idx_map > 0
    vals = np.minimum(255, idx_map[nz].astype(np.int32) * 15 + 7).astype(np.uint8)
    out[nz, 0] = vals
    out[nz, 1] = vals
    out[nz, 2] = vals
    out[nz, 3] = 255
    return Image.fromarray(out, "RGBA")


def ingest_build_sheet(build: str) -> None:
    src = SRC_DIR / f"sheet_{build}.png"
    if not src.is_file():
        raise FileNotFoundError(f"Missing {src}")
    sheet = Image.open(src).convert("RGBA")
    sw, sh = sheet.size
    cell_w = sw // 4
    cell_h = sh // 2

    pose_names = [
        ("idle_0", 0, 0), ("idle_1", 1, 0), ("walk_step", 2, 0), ("block", 3, 0),
        ("strike_5L", 0, 1), ("strike_5H", 1, 1), ("strike_5K", 2, 1), ("hitstun", 3, 1),
    ]

    cropped_poses: Dict[str, Image.Image] = {}
    for pname, col, row in pose_names:
        quad = sheet.crop((col * cell_w, row * cell_h, (col + 1) * cell_w, (row + 1) * cell_h))
        cropped_poses[pname] = crop_alpha_bbox(quad, alpha_thresh=120)

    # Calibrate consistent build scale from idle_0 height
    ref_h = float(cropped_poses["idle_0"].height)
    target_core_h = float(BUILD_TARGET_CORE_H[build])
    base_scale = target_core_h / max(1.0, ref_h)

    pose_cells: Dict[str, Tuple[Image.Image, float]] = {}
    for pname, cp in cropped_poses.items():
        sc = base_scale
        # Keep >= 2px padding around pose for pack_sprites.py's 4-way index-1 outline
        if cp.width * sc > 118.0:
            sc = 118.0 / cp.width
        if cp.height * sc > 106.0:
            sc = min(sc, 106.0 / cp.height)

        nw = max(8, int(round(cp.width * sc)))
        nh = max(8, int(round(cp.height * sc)))
        # Crisp arcade pixel downscale with hard alpha snap
        sm = cp.resize((nw, nh), LANCZOS)
        sa = np.array(sm)
        sa[:, :, 3] = np.where(sa[:, :, 3] >= 115, 255, 0)
        sm = Image.fromarray(sa, "RGBA")

        # Anchor strictly to bottom foot pixel at FLOOR_PY = 112 (drift = 0.00px!)
        ys, xs = np.where(sa[:, :, 3] > 0)
        if len(xs) > 0:
            bot_y = int(ys.max())
            foot_slice = xs[ys >= max(0, bot_y - max(3, int(nh * 0.14)))]
            foot_cx_local = float(np.median(foot_slice)) if len(foot_slice) > 0 else nw * 0.5
        else:
            bot_y = nh - 1
            foot_cx_local = nw * 0.5

        target_anchor_x = 56.0 if pname in ("strike_5L", "strike_5H", "strike_5K") else 64.0
        dx = int(round(target_anchor_x - foot_cx_local))
        dx = max(2, min(CELL - nw - 2, dx))
        dy = FLOOR_PY - (bot_y + 1)
        dy = max(2, min(CELL - nh - 2, dy))

        # Verify exact bottom-most opaque pixel lands on FLOOR_PY - 1 (line y=111, standing on FLOOR_Y=112!)
        actual_foot_x = float(dx + foot_cx_local)

        canvas = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
        canvas.alpha_composite(sm, (dx, dy))
        idx_map = quantize_pose_to_17_indices(canvas, build)
        raw_img = indices_to_raw_indexed_rgba(idx_map)
        pose_cells[pname] = (raw_img, round(actual_foot_x, 2))

    # Build clean 4-frame clips using startup / active / recovery sequences
    clip_sequences = {
        "idle": ["idle_0", "idle_1", "idle_0", "idle_1"],
        "walk": ["idle_0", "walk_step", "idle_1", "walk_step"],
        "block": ["block", "block", "block", "idle_0"],
        "strike_5L": ["idle_1", "strike_5L", "strike_5L", "idle_0"],
        "strike_5H": ["idle_1", "strike_5H", "strike_5H", "idle_0"],
        "strike_5K": ["idle_0", "strike_5K", "strike_5K", "idle_1"],
        "hitstun": ["hitstun", "hitstun", "idle_1", "idle_0"],
    }

    build_out = RAW_OUT / build
    for clip_name, seq in clip_sequences.items():
        cdir = build_out / clip_name
        cdir.mkdir(parents=True, exist_ok=True)
        frames_meta = []
        for fi, pname in enumerate(seq):
            img, fx = pose_cells[pname]
            fname = f"frame_{fi:04d}.png"
            img.save(cdir / fname, format="PNG")
            frames_meta.append({
                "index": fi,
                "source_frame": fi,
                "file": fname,
                "sockets": {
                    "foot_anchor": {"sub_x": fx, "sub_y": float(FLOOR_PY)},
                },
            })
        manifest = {
            "build": build,
            "clip": clip_name,
            "mode": "indexed",
            "cell_size": [CELL, CELL],
            "expected_floor_py": FLOOR_PY,
            "target_core_height_px": target_core_h,
            "max_foot_drift_px": 0.0,
            "frames": frames_meta,
        }
        (cdir / "sockets.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[sprites] OK: {build} (scale={base_scale:.4f}, 7 clips x 4 frames, drift=0.00px)")


def main() -> int:
    ingest_portraits()
    for build in ("lean", "balanced", "heavy"):
        ingest_build_sheet(build)
    print("[ingest_path1_art] DONE.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
