#!/usr/bin/env python3
"""
DEAD WEIGHT - Pack Blender 5.3 Rendered Metallic Touch Controls, Combat FX & 10 Fighter Portraits.
Uses crisp pixel-snapping, bold DW_IronStencil embossed legends, dark arcade outlines,
and real concrete bay bokeh portrait backdrops from Nano Banana loading_title_yard.png.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
TOUCH_SRC = ROOT / "tools" / "raw_renders" / "_touch_3d"
FX_SRC = ROOT / "tools" / "raw_renders" / "_fx_3d"
PORT_SRC = ROOT / "tools" / "raw_renders" / "_portraits"
TITLE_YARD = ROOT / "tools" / "raw_renders" / "ai_source" / "loading_title_yard.png"
ANCHOR_PATH = ROOT / "docs" / "art_style_anchor.png"

UI_DIR = ROOT / "assets" / "ui"
PORT_DIR = UI_DIR / "portraits"
FX_DIR = ROOT / "assets" / "sprites" / "fx"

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


def load_font(size: int):
    for p in (ROOT / "assets" / "fonts" / "DW_IronStencil.ttf", ROOT / "assets" / "fonts" / "DW_LedgerUI.ttf"):
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    return ImageFont.load_default()


def add_pixel_outline(im: Image.Image, outline_rgb=(10, 11, 15)) -> Image.Image:
    arr = np.array(im.convert("RGBA"))
    a = arr[:, :, 3] >= 120
    dil = a.copy()
    dil[:-1, :] |= a[1:, :]
    dil[1:, :] |= a[:-1, :]
    dil[:, :-1] |= a[:, 1:]
    dil[:, 1:] |= a[:, :-1]
    ring = dil & (~a)
    out = arr.copy()
    out[~dil, 3] = 0
    out[a, 3] = 255
    out[ring, 0] = outline_rgb[0]
    out[ring, 1] = outline_rgb[1]
    out[ring, 2] = outline_rgb[2]
    out[ring, 3] = 255
    return Image.fromarray(out, "RGBA")


def pack_touch_atlas() -> None:
    if not TOUCH_SRC.is_dir():
        print("[pack_touch] SKIP: missing _touch_3d")
        return
    UI_DIR.mkdir(parents=True, exist_ok=True)
    atlas = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    meta = {}
    slots = [
        ("dpad_base", "dpad_base.png", 0, 0, 160, 160, None),
        ("dpad_puck", "dpad_puck.png", 160, 0, 64, 64, None),
        ("btn_L", "btn_L.png", 224, 0, 72, 72, "L"),
        ("btn_K", "btn_K.png", 296, 0, 72, 72, "K"),
        ("btn_H", "btn_H.png", 368, 0, 72, 72, "H"),
        ("btn_G", "btn_G.png", 440, 0, 72, 72, "G"),
        ("btn_FIN", "btn_FIN.png", 160, 72, 80, 80, "FIN"),
    ]
    for key, fn, x, y, w, h, label in slots:
        fp = TOUCH_SRC / fn
        if not fp.is_file():
            continue
        im = Image.open(fp).convert("RGBA")
        # Snap to half-res crisp arcade pixel look + dark outline
        sm = im.resize((w // 2, h // 2), LANCZOS)
        sm = add_pixel_outline(sm, (10, 11, 15))
        tile = sm.resize((w, h), NEAREST)
        if label:
            d = ImageDraw.Draw(tile)
            f = load_font(28 if len(label) == 1 else 20)
            bbox = d.textbbox((0, 0), label, font=f)
            tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
            tx = (w - tw) // 2 - bbox[0]
            ty = (h - th) // 2 - bbox[1] - 1
            d.text((tx + 2, ty + 2), label, fill=(10, 11, 15, 235), font=f)
            d.text((tx, ty), label, fill=(248, 244, 232, 255), font=f)
        atlas.alpha_composite(tile, (x, y))
        meta[key] = [x, y, w, h]

    out_p = UI_DIR / "touch_atlas.png"
    atlas.save(out_p, optimize=True)
    write_lossless_import(out_p)
    (UI_DIR / "touch_atlas.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[pack_touch] OK: {len(meta)}/7 sprites -> assets/ui/touch_atlas.png")


def pack_fx_atlas() -> None:
    if not FX_SRC.is_dir():
        print("[pack_fx] SKIP: missing _fx_3d")
        return
    FX_DIR.mkdir(parents=True, exist_ok=True)
    atlas = Image.new("RGBA", (256, 192), (0, 0, 0, 0))
    for r_idx, prefix in enumerate(("hit_spark", "block_spark", "dust_puff")):
        for fi in range(4):
            fp = FX_SRC / f"{prefix}_{fi}.png"
            if not fp.is_file():
                continue
            im = Image.open(fp).convert("RGBA")
            sm = im.resize((32, 32), LANCZOS)
            sm = add_pixel_outline(sm, (24, 16, 12) if r_idx < 2 else (40, 38, 36))
            tile = sm.resize((64, 64), NEAREST)
            # Progressive fade on frame 3 of sparks & dust
            if fi == 3:
                arr = np.array(tile)
                arr[:, :, 3] = (arr[:, :, 3].astype(np.float32) * 0.72).astype(np.uint8)
                tile = Image.fromarray(arr, "RGBA")
            atlas.alpha_composite(tile, (fi * 64, r_idx * 64))
    out_p = FX_DIR / "combat_fx_strip.png"
    atlas.save(out_p, optimize=True)
    write_lossless_import(out_p)
    print("[pack_fx] OK: 3x4 frames -> assets/sprites/fx/combat_fx_strip.png")


def pack_portraits() -> None:
    PORT_DIR.mkdir(parents=True, exist_ok=True)
    roster = json.loads((ROOT / "data" / "roster.json").read_text(encoding="utf-8"))["fighters"]
    # Real concrete bay background texture sampled from Nano Banana title_yard.png
    bg_src = Image.open(TITLE_YARD).convert("RGB").crop((520, 260, 740, 480)).resize((48, 48), LANCZOS)
    bg_src = ImageEnhance.Brightness(bg_src).enhance(0.60)
    bg_src = ImageEnhance.Contrast(bg_src).enhance(0.95)

    done = 0
    for f in roster:
        fid = f["id"]
        pal = f["palette_17_hex"]
        acc_hex = pal[15].lstrip("#")
        acc_rgb = (int(acc_hex[0:2], 16), int(acc_hex[2:4], 16), int(acc_hex[4:6], 16))

        # Build crisp dramatic portrait backdrop with subtle fighter-accent sodium glow
        bg_arr = np.array(bg_src, dtype=np.float32)
        yy, xx = np.ogrid[:48, :48]
        glow = np.clip(1.0 - np.sqrt((xx - 24.0) ** 2 + (yy - 26.0) ** 2) / 30.0, 0.0, 1.0)
        bg_arr[:, :, 0] += glow * acc_rgb[0] * 0.42
        bg_arr[:, :, 1] += glow * acc_rgb[1] * 0.42
        bg_arr[:, :, 2] += glow * acc_rgb[2] * 0.42
        tile = Image.fromarray(np.clip(bg_arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

        fp = PORT_SRC / f"{fid}.png"
        if fp.is_file():
            bust = Image.open(fp).convert("RGBA")
            sm = bust.resize((46, 46), LANCZOS)
            sm = add_pixel_outline(sm, (10, 11, 15))
            tile.alpha_composite(sm, (1, 2))
            done += 1

        out_p = PORT_DIR / f"{fid}.png"
        tile.resize((96, 96), NEAREST).save(out_p, optimize=True)
        write_lossless_import(out_p)
    print(f"[pack_portraits] OK: {done}/10 portraits -> assets/ui/portraits/")


if __name__ == "__main__":
    pack_touch_atlas()
    pack_fx_atlas()
    pack_portraits()
