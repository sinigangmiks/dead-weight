#!/usr/bin/env python3
"""
DEAD WEIGHT - Pixel-Steel 9-Slice UI Kit Generator & Proof Builder.

Generates scuffed industrial steel 9-slice StyleBoxTexture PNGs (<= 1024x1024)
into assets/ui/ and renders tools/asset_catalog/ui_kit_proof.png.
Dependencies: Python 3.10+ and Pillow.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
UI_DIR = ROOT / "assets" / "ui"
PROOF_PATH = ROOT / "tools" / "asset_catalog" / "ui_kit_proof.png"


def _add_steel_grain(img: Image.Image, seed: int, strength: int = 10, bounds: Tuple[int, int, int, int] | None = None) -> None:
    rng = random.Random(seed)
    px = img.load()
    w, h = img.size
    x0, y0, x1, y1 = bounds if bounds else (0, 0, w, h)
    for y in range(y0, y1):
        row_shift = rng.randint(-strength // 2, strength // 2)
        for x in range(x0, x1):
            r, g, b, a = px[x, y]
            if a < 10:
                continue
            n = row_shift + rng.randint(-strength // 2, strength // 2)
            # Subtle brushed horizontal steel streaks
            if rng.random() < 0.03:
                n += strength
            px[x, y] = (
                max(0, min(255, r + n)),
                max(0, min(255, g + n)),
                max(0, min(255, b + n)),
                a,
            )


def _draw_rivet(draw: ImageDraw.ImageDraw, cx: int, cy: int, base: Tuple[int, int, int], hi: Tuple[int, int, int]) -> None:
    draw.rectangle([cx - 1, cy - 1, cx + 1, cy + 1], fill=(*base, 255))
    draw.point((cx - 1, cy - 1), fill=(*hi, 255))
    draw.point((cx + 1, cy + 1), fill=(8, 9, 12, 255))


def make_panel_steel(size: Tuple[int, int] = (96, 96)) -> Image.Image:
    w, h = size
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Outer dark outline
    d.rectangle([0, 0, w - 1, h - 1], fill=(10, 11, 15, 255))
    # Bevel steel frame
    d.rectangle([2, 2, w - 3, h - 3], fill=(48, 53, 62, 255))
    d.line([(2, 2), (w - 3, 2)], fill=(96, 104, 118, 255), width=2)
    d.line([(2, 2), (2, h - 3)], fill=(78, 84, 96, 255), width=2)
    d.line([(2, h - 3), (w - 3, h - 3)], fill=(20, 22, 28, 255), width=2)
    d.line([(w - 3, 2), (w - 3, h - 3)], fill=(24, 27, 33, 255), width=2)
    # Inner recessed plate
    d.rectangle([6, 6, w - 7, h - 7], fill=(24, 27, 33, 246))
    d.rectangle([6, 6, w - 7, 7], fill=(14, 16, 20, 255))
    # Subtle amber scuffed corner ticks
    d.line([(2, 2), (10, 2)], fill=(196, 132, 43, 255), width=1)
    d.line([(2, 2), (2, 10)], fill=(196, 132, 43, 255), width=1)
    d.line([(w - 11, h - 3), (w - 3, h - 3)], fill=(179, 58, 46, 255), width=1)
    # Rivets
    for rx, ry in [(8, 8), (w - 9, 8), (8, h - 9), (w - 9, h - 9)]:
        _draw_rivet(d, rx, ry, (72, 78, 90), (140, 148, 162))
    _add_steel_grain(im, seed=101, strength=8, bounds=(2, 2, w - 2, h - 2))
    return im


def make_modal_frame(size: Tuple[int, int] = (128, 128)) -> Image.Image:
    w, h = size
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], fill=(8, 9, 12, 255))
    d.rectangle([2, 2, w - 3, h - 3], fill=(56, 62, 72, 255))
    d.rectangle([4, 4, w - 5, h - 5], fill=(34, 38, 46, 255))
    # Top steel highlight + industrial crimson top lip
    d.line([(2, 2), (w - 3, 2)], fill=(120, 128, 144, 255), width=2)
    d.line([(4, 4), (w - 5, 4)], fill=(179, 58, 46, 255), width=2)
    # Recessed interior
    d.rectangle([10, 10, w - 11, h - 11], fill=(16, 18, 23, 250))
    d.rectangle([9, 9, w - 10, h - 10], outline=(62, 68, 80, 255), width=1)
    # Hazard ticks at corners
    for cx in (2, w - 14):
        d.rectangle([cx, h - 5, cx + 11, h - 3], fill=(196, 132, 43, 255))
    for rx, ry in [(7, 7), (w - 8, 7), (7, h - 8), (w - 8, h - 8)]:
        _draw_rivet(d, rx, ry, (90, 98, 112), (168, 176, 190))
    _add_steel_grain(im, seed=202, strength=7, bounds=(2, 2, w - 2, h - 2))
    return im


def make_button(
    size: Tuple[int, int],
    body_rgb: Tuple[int, int, int],
    top_hi_rgb: Tuple[int, int, int],
    bot_sh_rgb: Tuple[int, int, int],
    accent_rgb: Tuple[int, int, int],
    pressed: bool = False,
    disabled: bool = False,
    seed: int = 300,
) -> Image.Image:
    w, h = size
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    shift = 2 if pressed else 0
    top = shift
    bot = h - 1 if pressed else h - 3

    # Drop shadow bed beneath unpressed button
    if not pressed:
        d.rectangle([0, h - 3, w - 1, h - 1], fill=(6, 7, 10, 235))
    else:
        # Recessed dark gap at top for authentic 2px physical press feel
        d.rectangle([0, 0, w - 1, 2], fill=(6, 7, 10, 235))

    # Outer outline
    d.rectangle([0, top, w - 1, bot], fill=(10, 11, 15, 255))
    # Main steel fill
    d.rectangle([2, top + 2, w - 3, bot - 2], fill=(*body_rgb, 255))
    # Bevel highlights/shadows
    d.line([(2, top + 2), (w - 3, top + 2)], fill=(*top_hi_rgb, 255), width=2)
    d.line([(2, top + 2), (2, bot - 2)], fill=(*top_hi_rgb, 255), width=1)
    d.line([(2, bot - 2), (w - 3, bot - 2)], fill=(*bot_sh_rgb, 255), width=2)
    d.line([(w - 3, top + 2), (w - 3, bot - 2)], fill=(*bot_sh_rgb, 255), width=1)
    # Left industrial stripe accent
    d.rectangle([3, top + 3, 7, bot - 3], fill=(*accent_rgb, 255))
    # Corner micro-rivets on right edge
    if not disabled:
        _draw_rivet(d, w - 7, top + 6, (80, 86, 98), (150, 158, 174))
        _draw_rivet(d, w - 7, bot - 6, (62, 66, 76), (118, 124, 136))
    _add_steel_grain(im, seed=seed, strength=5 if disabled else 9, bounds=(2, top + 2, w - 2, bot - 2))
    return im


def make_badge_plate(size: Tuple[int, int] = (64, 32)) -> Image.Image:
    w, h = size
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], fill=(10, 11, 15, 255))
    d.rectangle([1, 1, w - 2, h - 2], fill=(32, 36, 44, 245))
    d.line([(1, 1), (w - 2, 1)], fill=(90, 98, 112, 255), width=1)
    d.rectangle([1, 1, 4, h - 2], fill=(232, 185, 107, 255))
    d.line([(1, h - 2), (w - 2, h - 2)], fill=(18, 20, 25, 255), width=1)
    _add_steel_grain(im, seed=404, strength=6, bounds=(1, 1, w - 1, h - 1))
    return im


def write_ui_import(png_path: Path) -> None:
    res_src = "res://" + png_path.relative_to(ROOT).as_posix()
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


def build_proof(assets: dict[str, Image.Image]) -> None:
    PROOF_PATH.parent.mkdir(parents=True, exist_ok=True)
    cw, ch = 1120, 580
    canvas = Image.new("RGBA", (cw, ch), (14, 16, 20, 255))
    d = ImageDraw.Draw(canvas)

    f_title = load_font("assets/fonts/DW_IronStencil.ttf", 28)
    f_ui = load_font("assets/fonts/DW_LedgerUI.ttf", 16)
    f_sm = load_font("assets/fonts/DW_LedgerUI.ttf", 13)

    # Header
    d.rectangle([0, 0, cw, 56], fill=(10, 11, 15, 255))
    d.line([(0, 56), (cw, 56)], fill=(196, 132, 43, 255), width=2)
    d.text((24, 14), "DEAD WEIGHT | 9-SLICE PIXEL-STEEL UI KIT PROOF", fill=(235, 228, 212, 255), font=f_title)

    # Row 1: Panels & Badge
    d.text((24, 78), "PANEL & MODAL FRAMES (<= 1024x1024, LOSSLESS)", fill=(232, 185, 107, 255), font=f_sm)
    panel_big = assets["panel_steel"].resize((240, 130), Image.Resampling.NEAREST)
    canvas.alpha_composite(panel_big, (24, 102))
    d.text((46, 154), "panel_steel.png (96x96)", fill=(220, 224, 232, 255), font=f_sm)

    modal_big = assets["modal_frame"].resize((300, 150), Image.Resampling.NEAREST)
    canvas.alpha_composite(modal_big, (296, 102))
    d.text((322, 128), "modal_frame.png (128x128)", fill=(232, 185, 107, 255), font=f_sm)
    d.text((322, 154), "Sticky headers/footers live", fill=(203, 213, 225, 255), font=f_sm)
    d.text((322, 174), "strictly OUTSIDE ScrollContainer", fill=(203, 213, 225, 255), font=f_sm)

    badge_big = assets["badge_plate"].resize((240, 58), Image.Resampling.NEAREST)
    canvas.alpha_composite(badge_big, (630, 102))
    d.text((646, 122), "PROFILE: DATU // LV 01", fill=(235, 228, 212, 255), font=f_sm)
    d.text((630, 172), "badge_plate.png (64x32)", fill=(160, 168, 182, 255), font=f_sm)

    # Row 2: Standard Buttons (4 states)
    d.text((24, 290), "STANDARD BUTTONS (96x48, 2px PRESSED SHIFT)", fill=(232, 185, 107, 255), font=f_sm)
    btn_specs = [
        ("btn_normal", "NORMAL"),
        ("btn_hover", "HOVER"),
        ("btn_pressed", "PRESSED (+2px)"),
        ("btn_disabled", "DISABLED"),
    ]
    for i, (key, label) in enumerate(btn_specs):
        bx = 24 + i * 265
        scaled = assets[key].resize((240, 68), Image.Resampling.NEAREST)
        canvas.alpha_composite(scaled, (bx, 316))
        ty = 340 + (2 if key == "btn_pressed" else 0)
        col = (128, 134, 144, 255) if key == "btn_disabled" else (238, 240, 244, 255)
        d.text((bx + 26, ty), label, fill=col, font=f_ui)

    # Row 3: Primary CTA Buttons
    d.text((24, 420), "PRIMARY CTA BUTTONS (ENTER GAME >= 48px)", fill=(224, 109, 74, 255), font=f_sm)
    prim_specs = [
        ("btn_primary_normal", "ENTER GAME"),
        ("btn_primary_hover", "ENTER GAME [HOV]"),
        ("btn_primary_pressed", "ENTER GAME [+2px]"),
    ]
    for i, (key, label) in enumerate(prim_specs):
        bx = 24 + i * 320
        scaled = assets[key].resize((290, 74), Image.Resampling.NEAREST)
        canvas.alpha_composite(scaled, (bx, 446))
        ty = 472 + (2 if key == "btn_primary_pressed" else 0)
        d.text((bx + 26, ty), label, fill=(248, 244, 236, 255), font=f_ui)

    canvas.save(PROOF_PATH, format="PNG")


def main() -> int:
    UI_DIR.mkdir(parents=True, exist_ok=True)
    generated = {
        "panel_steel": make_panel_steel((96, 96)),
        "modal_frame": make_modal_frame((128, 128)),
        "badge_plate": make_badge_plate((64, 32)),
        "btn_normal": make_button(
            (96, 48), (38, 42, 50), (88, 96, 110), (18, 20, 25), (196, 132, 43), seed=301
        ),
        "btn_hover": make_button(
            (96, 48), (52, 58, 68), (124, 134, 150), (24, 27, 34), (234, 185, 93), seed=302
        ),
        "btn_pressed": make_button(
            (96, 48), (28, 31, 38), (56, 62, 72), (14, 16, 20), (179, 58, 46), pressed=True, seed=303
        ),
        "btn_disabled": make_button(
            (96, 48), (26, 28, 33), (44, 47, 54), (16, 18, 22), (72, 76, 84), disabled=True, seed=304
        ),
        "btn_primary_normal": make_button(
            (96, 48), (122, 34, 28), (198, 72, 58), (62, 16, 14), (234, 185, 93), seed=305
        ),
        "btn_primary_hover": make_button(
            (96, 48), (154, 44, 36), (228, 96, 76), (78, 20, 18), (248, 212, 128), seed=306
        ),
        "btn_primary_pressed": make_button(
            (96, 48), (94, 24, 20), (142, 46, 38), (44, 10, 8), (196, 132, 43), pressed=True, seed=307
        ),
    }

    for name, img in generated.items():
        w, h = img.size
        assert w <= 1024 and h <= 1024, f"{name} exceeds 1024x1024"
        out_path = UI_DIR / f"{name}.png"
        img.save(out_path, format="PNG")
        write_ui_import(out_path)

    build_proof(generated)
    print(f"[build_ui_frames] OK: {len(generated)} 9-slice plates -> assets/ui/ | proof -> {PROOF_PATH.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
