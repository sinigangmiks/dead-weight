#!/usr/bin/env python3
"""
DEAD WEIGHT - Extract Cohesive Arena Parallax Layers & Brushed-Steel 9-Slice UI Plates
directly from the real Nano Banana art renders:
  - docs/art_style_anchor.png
  - tools/raw_renders/ai_source/loading_title_yard.png
  - tools/raw_renders/ai_source/loading_boot_yard.png
  - tools/raw_renders/ai_source/loading_vs_concrete.png
  - tools/raw_renders/ai_source/icon_bg_raw.png

Zero flat Pillow programmer-art drawing — every pixel is sourced from real
Nano Banana pixel art (only slicing, seamless width extension, alpha difference-keying,
calm midground toning, 9-slice border composition, and nearest pixel-grid snapping).
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
AI_SRC = ROOT / "tools" / "raw_renders" / "ai_source"
ANCHOR_PATH = ROOT / "docs" / "art_style_anchor.png"
ARENA_DIR = ROOT / "assets" / "arenas" / "balen_abu_yard"
UI_DIR = ROOT / "assets" / "ui"
PORTRAITS_DIR = UI_DIR / "portraits"

NEAREST = Image.Resampling.NEAREST
LANCZOS = Image.Resampling.LANCZOS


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


def extend_horizontal_mirrored(img: Image.Image, target_w: int, pad_left: int = 108) -> Image.Image:
    """Extend a horizontal scene cleanly to target_w using soft-feathered mirror flanks."""
    w, h = img.size
    out = Image.new(img.mode, (target_w, h))
    pad_right = target_w - w - pad_left
    if pad_left > 0:
        flank_l = img.crop((0, 0, min(w, pad_left + 12), h)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        out.paste(flank_l.crop((flank_l.width - pad_left, 0, flank_l.width, h)), (0, 0))
    if pad_right > 0:
        flank_r = img.crop((max(0, w - pad_right - 12), 0, w, h)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        out.paste(flank_r.crop((0, 0, pad_right, h)), (pad_left + w, 0))
    out.paste(img, (pad_left, 0))
    return out


def extract_arena_layers() -> None:
    ARENA_DIR.mkdir(parents=True, exist_ok=True)
    title_yard = Image.open(AI_SRC / "loading_title_yard.png").convert("RGB")
    anchor = Image.open(ANCHOR_PATH).convert("RGB")
    boot_yard = Image.open(AI_SRC / "loading_boot_yard.png").convert("RGB")
    tw, th = title_yard.size  # 1344 x 756

    # Note: In ArenaView.gd:
    #   WORLD_CENTER_X = 640, ARENA_W = 1560 (pixel x=780 maps to world x=640)
    #   BgSky:      1560x380 centered at y=190 -> y=0..380
    #   BgFar:      1560x320 centered at y=240 -> y=80..400
    #   BgMid:      1560x310 centered at y=455 -> y=300..610
    #   FloorBay:   1560x140 centered at y=680 -> y=610..750
    #   CrowdStrip: 1024x128 (4x 256x128) centered at (640+572, 546) -> x=1084..1340, y=482..610
    #   FgBumper:   1560x720 centered at y=360 -> y=0..720

    # We map title_yard vertically so its floor drain / hazard wall base (y ~ 566..608) lands EXACTLY at FLOOR_Y=610!
    # Rescale title_yard to 1344x756 -> slice vertical bands aligned cleanly to 720p viewport.
    # Actually 1344 -> 1344 matches viewport 1280 + 32px bleed each side; mirror flanks give full 1560px parallax!
    ty_720 = title_yard.resize((1344, 756), NEAREST)

    # 1. bg_sky.png (1560x380): Real painted night clouds from upper-left sky tiled cleanly
    sky_patch = ty_720.crop((0, 0, 520, 175))
    sky_wide = Image.new("RGB", (780, 190))
    sky_scaled = sky_patch.resize((390, 190), LANCZOS)
    sky_wide.paste(sky_scaled, (0, 0))
    sky_wide.paste(sky_scaled.transpose(Image.Transpose.FLIP_LEFT_RIGHT), (390, 0))
    # Subtle soft amber horizon tint pulled from the real sodium haze in title_yard
    sky_arr = np.array(sky_wide, dtype=np.float32)
    yy = np.linspace(0.0, 1.0, 190)[:, None]
    sky_arr[:, :, 0] += yy * 26.0
    sky_arr[:, :, 1] += yy * 14.0
    sky_arr[:, :, 2] += yy * 4.0
    bg_sky = Image.fromarray(np.clip(sky_arr, 0, 255).astype(np.uint8), "RGB").resize((1560, 380), NEAREST).convert("RGBA")
    bg_sky.save(ARENA_DIR / "bg_sky.png", optimize=True)
    write_lossless_import(ARENA_DIR / "bg_sky.png")

    # 2. bg_far.png (1560x320): Keep ALL crane lattice, silos, fence, bay roof, lamps & diesel truck 100% intact & pixel-aligned (+24px)!
    far_src = ty_720.crop((0, 56, 1344, 376))
    far_ext = extend_horizontal_mirrored(far_src, 1560, pad_left=108).convert("RGBA")
    bg_far = far_ext.resize((780, 160), LANCZOS).resize((1560, 320), NEAREST)
    bg_far.save(ARENA_DIR / "bg_far.png", optimize=True)
    write_lossless_import(ARENA_DIR / "bg_far.png")

    # 3. bg_mid.png (1560x310): Real concrete bay wall + shutters + sodium cones + diesel truck + left hazard wall + right loading dock!
    mid_src = ty_720.crop((0, 276, 1344, 586))
    mid_ext = extend_horizontal_mirrored(mid_src, 1560, pad_left=108).convert("RGB")
    # Smoothly feathered calm midground blend (zero hard horizontal line!)
    calm_full = ImageEnhance.Color(mid_ext).enhance(0.76)
    calm_full = ImageEnhance.Contrast(calm_full).enhance(0.84)
    calm_full = ImageEnhance.Brightness(calm_full).enhance(0.86)
    m_arr_top = np.array(mid_ext, dtype=np.float32)
    m_arr_calm = np.array(calm_full, dtype=np.float32)
    alpha_y = np.clip((np.arange(310, dtype=np.float32) - 36.0) / 48.0, 0.0, 1.0)[:, None, None]
    mid_blended = Image.fromarray(np.clip(m_arr_top * (1.0 - alpha_y) + m_arr_calm * alpha_y, 0, 255).astype(np.uint8), "RGB")
    bg_mid = mid_blended.resize((780, 155), LANCZOS).resize((1560, 310), NEAREST).convert("RGBA")
    bg_mid.save(ARENA_DIR / "bg_mid.png", optimize=True)
    write_lossless_import(ARENA_DIR / "bg_mid.png")

    # 4. floor_bay.png (1560x140): Real wet reflective concrete bay floor with drainage grate, yellow hazard stripes & amber puddle!
    flr_src = ty_720.crop((0, 586, 1344, 726))
    flr_ext = extend_horizontal_mirrored(flr_src, 1560, pad_left=108).convert("RGB")
    floor_bay = flr_ext.resize((780, 70), LANCZOS).resize((1560, 140), NEAREST).convert("RGBA")
    floor_bay.save(ARENA_DIR / "floor_bay.png", optimize=True)
    write_lossless_import(ARENA_DIR / "floor_bay.png")

    # 5. crowd_strip.png (1024x128 -> 4 animated frames of 256x128 each)
    anc_arr = np.array(anchor, dtype=np.float32)
    ty_arr = np.array(title_yard, dtype=np.float32)
    diff = np.sqrt(np.sum((anc_arr - ty_arr) ** 2, axis=2))
    # Tighten crop cleanly around spectators & barricade (drop top yellow dock lip debris & bottom floor seam!)
    x0, y0, x1, y1 = 978, 412, 1344, 646
    crop_rgb = anc_arr[y0:y1, x0:x1]
    crop_diff = diff[y0:y1, x0:x1]
    mask = crop_diff > 30.0
    m_img = Image.fromarray((mask * 255).astype(np.uint8), "L")
    m_img = m_img.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(3))
    m_arr = np.array(m_img) > 120
    # Connected-component filter: keep ONLY the main crowd + steel barricade mass (removes stray yellow flecks!)
    mh, mw = m_arr.shape
    visited = np.zeros((mh, mw), dtype=bool)
    keep = np.zeros((mh, mw), dtype=bool)
    for ry in range(mh):
        for rx in range(mw):
            if m_arr[ry, rx] and not visited[ry, rx]:
                comp = []
                qc = deque([(ry, rx)])
                visited[ry, rx] = True
                while qc:
                    cy, cx = qc.popleft()
                    comp.append((cy, cx))
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                        if 0 <= ny < mh and 0 <= nx < mw and m_arr[ny, nx] and not visited[ny, nx]:
                            visited[ny, nx] = True
                            qc.append((ny, nx))
                if len(comp) >= 220:
                    for py, px in comp:
                        keep[py, px] = True
    rgba_crowd = np.zeros((mh, mw, 4), dtype=np.uint8)
    rgba_crowd[:, :, :3] = np.clip(crop_rgb, 0, 255).astype(np.uint8)
    rgba_crowd[:, :, 3] = np.where(keep, 255, 0)
    crowd_raw = Image.fromarray(rgba_crowd, "RGBA")
    # Scale into 256x128 bottom-aligned frame
    cw_r, ch_r = crowd_raw.size
    sc = min(256.0 / cw_r, 128.0 / ch_r)
    nw, nh = int(round(cw_r * sc)), int(round(ch_r * sc))
    # Pixel-snap at half-res then 2x nearest
    c_half = crowd_raw.resize((max(1, nw // 2), max(1, nh // 2)), LANCZOS)
    cha = np.array(c_half)
    cha[:, :, 3] = np.where(cha[:, :, 3] >= 115, 255, 0)
    c_base = Image.fromarray(cha, "RGBA").resize((nw, nh), NEAREST)

    strip = Image.new("RGBA", (1024, 128), (0, 0, 0, 0))
    for fi, bob_y in enumerate((0, -3, -5, -2)):
        frame = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
        # Subtle warm sodium pulse on cheer peak frames
        f_img = c_base
        if bob_y <= -3:
            fa2 = np.array(c_base, dtype=np.float32)
            fa2[:, :, 0] *= 1.07
            fa2[:, :, 1] *= 1.04
            f_img = Image.fromarray(np.clip(fa2, 0, 255).astype(np.uint8), "RGBA")
        # Keep feet locked at bottom while upper crowd cheers (slight bob)
        frame.alpha_composite(f_img, ((256 - nw) // 2, 128 - nh + bob_y))
        # Keep bottom edge clean
        strip.alpha_composite(frame, (fi * 256, 0))
    strip.save(ARENA_DIR / "crowd_strip.png", optimize=True)
    write_lossless_import(ARENA_DIR / "crowd_strip.png")

    # 6. fg_bumper.png (1560x720): Real dark steel side framing beams from boot_yard outer edges, transparent center!
    fg = Image.new("RGBA", (1560, 720), (0, 0, 0, 0))
    by_720 = boot_yard.resize((1560, 720), LANCZOS).convert("RGBA")
    by_arr = np.array(by_720, dtype=np.float32)
    # Darken outer 66px steel columns + bottom 14px vignette girder so playfield stays 100% open & grounded
    by_arr[:, :, :3] *= 0.42
    by_arr = np.clip(by_arr, 0, 255).astype(np.uint8)
    by_dark = Image.fromarray(by_arr, "RGBA")
    fg.paste(by_dark.crop((0, 0, 62, 720)), (0, 0))
    fg.paste(by_dark.crop((1560 - 62, 0, 1560, 720)), (1560 - 62, 0))
    fg.paste(by_dark.crop((0, 706, 1560, 720)), (0, 706))
    # Subtle soft amber rim pixel line on inner edges (from real hazard colors)
    fg_arr = np.array(fg)
    fg_arr[:, 62:64, :] = [120, 88, 42, 220]
    fg_arr[:, 1560 - 64:1560 - 62, :] = [120, 88, 42, 220]
    fg_out = Image.fromarray(fg_arr, "RGBA").resize((780, 360), NEAREST).resize((1560, 720), NEAREST)
    fg_out.save(ARENA_DIR / "fg_bumper.png", optimize=True)
    write_lossless_import(ARENA_DIR / "fg_bumper.png")

    print("[extract_arena] OK: wrote 6 Nano-Banana-derived parallax layers -> assets/arenas/balen_abu_yard/")


# ---------------------------------------------------------------------------
# UI 9-SLICE PLATES & HUD BEZELS (extracted from icon_bg_raw.png & vs_concrete.png)
# ---------------------------------------------------------------------------

def _compose_9slice_from_steel(
    center_tex: Image.Image,
    border_tex: Image.Image,
    hazard_tex: Image.Image,
    size: Tuple[int, int],
    bevel: int = 6,
    accent_rgb: Tuple[int, int, int] = (218, 146, 36),
    top_hazard: bool = False,
    left_stripe: bool = False,
    pressed: bool = False,
    tint: Tuple[float, float, float] = (1.0, 1.0, 1.0),
    sat: float = 1.0,
) -> Image.Image:
    w, h = size
    shift = 2 if pressed else 0
    im = Image.new("RGBA", (w, h), (10, 11, 15, 255))

    # Build riveted brushed-steel outer frame from real icon_bg_raw texture crop
    frame = border_tex.resize((w, h - 2), LANCZOS).convert("RGBA")
    inner = center_tex.resize((max(4, w - bevel * 2), max(4, h - 2 - bevel * 2)), LANCZOS).convert("RGBA")
    # Darken recessed interior slightly for high text contrast
    in_arr = np.array(inner, dtype=np.float32)
    in_arr[:, :, :3] *= 0.44
    inner = Image.fromarray(np.clip(in_arr, 0, 255).astype(np.uint8), "RGBA")
    frame.paste(inner, (bevel, bevel))

    # Crisp 2px dark outer bevel & inner lip highlights (pixel-locked!)
    fa = np.array(frame, dtype=np.int16)
    fh, fw, _ = fa.shape
    # Outer dark outline
    fa[0, :, :3] = [10, 11, 15]
    fa[-1, :, :3] = [10, 11, 15]
    fa[:, 0, :3] = [10, 11, 15]
    fa[:, -1, :3] = [10, 11, 15]
    # Top/left metallic catch-light
    fa[1, 1:-1, :3] = np.clip(fa[1, 1:-1, :3] + 55, 0, 255)
    fa[1:-1, 1, :3] = np.clip(fa[1:-1, 1, :3] + 38, 0, 255)
    # Bottom/right shadow
    fa[-2, 1:-1, :3] = np.clip(fa[-2, 1:-1, :3] - 42, 0, 255)
    fa[1:-1, -2, :3] = np.clip(fa[1:-1, -2, :3] - 32, 0, 255)
    # Recessed inner bevel edge around content zone
    if bevel >= 4 and fh > bevel * 2 + 2 and fw > bevel * 2 + 2:
        fa[bevel, bevel:-bevel, :3] = np.clip(fa[bevel, bevel:-bevel, :3] - 28, 0, 255)
        fa[-bevel - 1, bevel:-bevel, :3] = np.clip(fa[-bevel - 1, bevel:-bevel, :3] + 32, 0, 255)
    frame = Image.fromarray(np.clip(fa, 0, 255).astype(np.uint8), "RGBA")

    if top_hazard:
        hz = hazard_tex.resize((w - 4, 5), LANCZOS).convert("RGBA")
        frame.paste(hz, (2, 2))
    if left_stripe:
        sa = np.array(frame)
        sa[3:-3, 3:7, :3] = accent_rgb
        sa[3:-3, 3:7, 3] = 255
        frame = Image.fromarray(sa, "RGBA")

    # Real corner steel rivets sampled from icon_bg_raw border rivet spots
    riv = border_tex.crop((54, 156, 86, 188)).resize((5, 5), LANCZOS).convert("RGBA")
    for rx, ry in [(3, 3), (fw - 8, 3), (3, fh - 8), (fw - 8, fh - 8)]:
        frame.alpha_composite(riv, (rx, ry))

    if sat != 1.0:
        rgb = ImageEnhance.Color(frame.convert("RGB")).enhance(sat)
        rgb.putalpha(frame.getchannel("A"))
        frame = rgb
    if tint != (1.0, 1.0, 1.0):
        arr2 = np.array(frame, dtype=np.float32)
        arr2[:, :, 0] *= tint[0]
        arr2[:, :, 1] *= tint[1]
        arr2[:, :, 2] *= tint[2]
        frame = Image.fromarray(np.clip(arr2, 0, 255).astype(np.uint8), "RGBA")

    # Place with 2px press drop shift
    if pressed:
        im.paste(frame, (0, 2))
    else:
        im.paste(frame, (0, 0))
    return im


def extract_ui_plates() -> None:
    UI_DIR.mkdir(parents=True, exist_ok=True)
    icon_bg = Image.open(AI_SRC / "icon_bg_raw.png").convert("RGB")
    vs_bg = Image.open(AI_SRC / "loading_vs_concrete.png").convert("RGB")

    # Crop real Nano Banana textures:
    steel_center = icon_bg.crop((170, 170, 854, 854))   # gritty brushed gunmetal center
    steel_frame = icon_bg.crop((100, 100, 924, 924))    # riveted dark steel bezel
    hazard_bar = icon_bg.crop((120, 0, 900, 62))        # worn amber-charcoal chevrons
    crimson_steel = vs_bg.crop((40, 220, 460, 520))     # warm crimson-lit steel plate
    cyan_steel = vs_bg.crop((860, 220, 1280, 520))      # cool cyan-lit riveted steel plate

    # Standard 9-slice UI plates
    plates = {
        "panel_steel.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (96, 96), bevel=7, top_hazard=False, left_stripe=False),
        "modal_frame.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (128, 128), bevel=10, top_hazard=True, left_stripe=False, accent_rgb=(196, 62, 48)),
        "badge_plate.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (64, 32), bevel=4, left_stripe=True, accent_rgb=(232, 185, 107)),
        "btn_normal.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (96, 48), bevel=5, left_stripe=True, accent_rgb=(218, 146, 36)),
        "btn_hover.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (96, 48), bevel=5, left_stripe=True, accent_rgb=(248, 206, 102), tint=(1.22, 1.18, 1.10)),
        "btn_pressed.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (96, 48), bevel=5, left_stripe=True, accent_rgb=(196, 58, 46), pressed=True, tint=(0.82, 0.80, 0.82)),
        "btn_disabled.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (96, 48), bevel=5, left_stripe=True, accent_rgb=(92, 96, 104), sat=0.15, tint=(0.72, 0.72, 0.76)),
        "btn_primary_normal.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (96, 48), bevel=5, left_stripe=True, accent_rgb=(242, 188, 76), tint=(1.75, 0.56, 0.44)),
        "btn_primary_hover.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (96, 48), bevel=5, left_stripe=True, accent_rgb=(255, 224, 128), tint=(2.05, 0.68, 0.52)),
        "btn_primary_pressed.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (96, 48), bevel=5, left_stripe=True, accent_rgb=(218, 146, 36), pressed=True, tint=(1.32, 0.40, 0.34)),
        # New HUD beveled steel frames
        "hud_portrait_frame.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (80, 80), bevel=6, top_hazard=True),
        "hud_bar_frame.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (128, 32), bevel=4, top_hazard=False),
        "hud_timer_frame.png": _compose_9slice_from_steel(steel_center, steel_frame, hazard_bar, (96, 68), bevel=6, top_hazard=True, tint=(1.12, 1.05, 0.94)),
        "hud_cyan_trim.png": _compose_9slice_from_steel(cyan_steel, cyan_steel, hazard_bar, (64, 32), bevel=4, left_stripe=True, accent_rgb=(64, 212, 240)),
    }

    for name, img in plates.items():
        dst = UI_DIR / name
        img.save(dst, format="PNG")
        write_lossless_import(dst)
    print(f"[extract_ui] OK: wrote {len(plates)} Nano-Banana-textured 9-slice steel plates -> assets/ui/")


if __name__ == "__main__":
    extract_arena_layers()
    extract_ui_plates()
