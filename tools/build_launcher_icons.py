#!/usr/bin/env python3
"""
DEAD WEIGHT - Procedural Industrial Launcher Icon Generator (Pillow).

Generates:
  - icon.png                       (512x512 RGBA)
  - assets/ui/icon_192.png         (192x192 RGBA)
  - assets/ui/icon_adaptive_fg.png (432x432 RGBA, emblem inside 264x264 safe circle)
  - assets/ui/icon_adaptive_bg.png (432x432 RGBA, industrial concrete/hazard backdrop)
  - assets/ui/icon_monochrome.png  (432x432 RGBA, Android 13+ white silhouette inside 264x264 safe circle)
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
UI_DIR = ROOT / "assets" / "ui"

# Industrial "Dead Ledger" palette
BG_DARK = (18, 19, 22, 255)
BG_STEEL = (32, 35, 40, 255)
HAZARD_AMBER = (218, 146, 36, 255)
CRIMSON = (196, 38, 46, 255)
STEEL_LIGHT = (214, 218, 224, 255)
STEEL_MID = (120, 126, 136, 255)
OUTLINE = (10, 10, 12, 255)
WHITE = (255, 255, 255, 255)


def make_background(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), BG_DARK)
    draw = ImageDraw.Draw(img)

    # Subtle diagonal concrete/steel ribs
    step = max(8, size // 12)
    for x in range(-size, size * 2, step):
        draw.line([(x, 0), (x + size, size)], fill=(25, 27, 32, 255), width=max(2, size // 96))

    # Brushed steel frame border
    pad = max(6, size // 28)
    draw.rectangle([pad, pad, size - pad, size - pad], outline=BG_STEEL, width=max(4, size // 48))

    # Corner hazard chevron bars (top-left & bottom-right)
    bar_h = max(6, size // 22)
    draw.rectangle([0, 0, size, bar_h], fill=(28, 30, 34, 255))
    draw.rectangle([0, size - bar_h, size, size], fill=(28, 30, 34, 255))
    stripe_w = max(8, size // 18)
    for x in range(-bar_h, size + bar_h, stripe_w * 2):
        draw.polygon(
            [(x, 0), (x + stripe_w, 0), (x + stripe_w - bar_h, bar_h), (x - bar_h, bar_h)],
            fill=HAZARD_AMBER,
        )
        draw.polygon(
            [
                (x, size - bar_h),
                (x + stripe_w, size - bar_h),
                (x + stripe_w - bar_h, size),
                (x - bar_h, size),
            ],
            fill=HAZARD_AMBER,
        )

    # Inner dark vignette plate
    inset = int(size * 0.14)
    draw.rounded_rectangle(
        [inset, inset, size - inset, size - inset],
        radius=int(size * 0.06),
        fill=(14, 15, 18, 220),
        outline=(54, 58, 66, 255),
        width=max(2, size // 108),
    )
    return img


def draw_weight_emblem(canvas: Image.Image, cx: int, cy: int, diameter: int, monochrome: bool = False) -> None:
    """Draw original 'DEAD WEIGHT' steel kettle/knuckle-plate emblem strictly within `diameter`."""
    draw = ImageDraw.Draw(canvas)
    r = diameter * 0.5
    s = diameter / 264.0  # normalized to 264px adaptive safe circle

    # Outer octagonal iron weight plate
    oct_pts = [
        (cx - r * 0.38, cy - r * 0.78),
        (cx + r * 0.38, cy - r * 0.78),
        (cx + r * 0.80, cy - r * 0.36),
        (cx + r * 0.80, cy + r * 0.38),
        (cx + r * 0.38, cy + r * 0.80),
        (cx - r * 0.38, cy + r * 0.80),
        (cx - r * 0.80, cy + r * 0.38),
        (cx - r * 0.80, cy - r * 0.36),
    ]

    if monochrome:
        draw.polygon(oct_pts, fill=WHITE)
        # Cut out interior slot & bold "DW" bars using alpha=0
        bar_w = int(round(16 * s))
        draw.rectangle(
            [cx - r * 0.46, cy - r * 0.44, cx + r * 0.46, cy + r * 0.44],
            fill=(0, 0, 0, 0),
        )
        # Inner solid iron bar cross + crimson slash silhouette
        draw.rectangle([cx - r * 0.32, cy - r * 0.24, cx + r * 0.32, cy + r * 0.24], fill=WHITE)
        # Diagonal crack cut
        draw.line(
            [(cx - r * 0.52, cy + r * 0.50), (cx + r * 0.52, cy - r * 0.50)],
            fill=(0, 0, 0, 0),
            width=max(8, bar_w),
        )
        # Top handle arch
        draw.rectangle([cx - r * 0.26, cy - r * 0.90, cx + r * 0.26, cy - r * 0.74], fill=WHITE)
        return

    # Full-color industrial emblem
    draw.polygon(oct_pts, fill=STEEL_MID, outline=OUTLINE)
    # Bevel inner octagon
    in_scale = 0.84
    in_pts = [(cx + (px - cx) * in_scale, cy + (py - cy) * in_scale) for (px, py) in oct_pts]
    draw.polygon(in_pts, fill=(38, 42, 48, 255), outline=OUTLINE)

    # Top handle lug
    draw.rounded_rectangle(
        [cx - r * 0.28, cy - r * 0.92, cx + r * 0.28, cy - r * 0.72],
        radius=max(3, int(6 * s)),
        fill=STEEL_LIGHT,
        outline=OUTLINE,
        width=max(2, int(4 * s)),
    )

    # Crimson diagonal impact stripe
    draw.polygon(
        [
            (cx - r * 0.56, cy + r * 0.36),
            (cx + r * 0.36, cy - r * 0.56),
            (cx + r * 0.58, cy - r * 0.34),
            (cx - r * 0.34, cy + r * 0.58),
        ],
        fill=CRIMSON,
        outline=OUTLINE,
    )

    # Heavy block "DW" geometric monogram centered on plate
    stroke = max(4, int(11 * s))
    # D (left)
    dx0, dy0 = cx - int(62 * s), cy - int(34 * s)
    dx1, dy1 = cx - int(10 * s), cy + int(34 * s)
    draw.rectangle([dx0, dy0, dx0 + stroke, dy1], fill=STEEL_LIGHT)
    draw.rectangle([dx0, dy0, dx1 - stroke, dy0 + stroke], fill=STEEL_LIGHT)
    draw.rectangle([dx0, dy1 - stroke, dx1 - stroke, dy1], fill=STEEL_LIGHT)
    draw.rectangle([dx1 - stroke, dy0 + stroke, dx1, dy1 - stroke], fill=STEEL_LIGHT)

    # W (right)
    wx0, wy0 = cx + int(8 * s), cy - int(34 * s)
    wx1, wy1 = cx + int(68 * s), cy + int(34 * s)
    wmid = (wx0 + wx1) // 2
    draw.rectangle([wx0, wy0, wx0 + stroke, wy1], fill=STEEL_LIGHT)
    draw.rectangle([wx1 - stroke, wy0, wx1, wy1], fill=STEEL_LIGHT)
    draw.rectangle([wx0, wy1 - stroke, wx1, wy1], fill=STEEL_LIGHT)
    draw.rectangle([wmid - stroke // 2, wy0 + int(16 * s), wmid + (stroke - stroke // 2), wy1], fill=STEEL_LIGHT)

    # Four corner rivet bolts
    riv_r = max(2, int(6 * s))
    for rx, ry in [
        (cx - r * 0.56, cy - r * 0.24),
        (cx + r * 0.56, cy - r * 0.24),
        (cx - r * 0.56, cy + r * 0.24),
        (cx + r * 0.56, cy + r * 0.24),
    ]:
        draw.ellipse([rx - riv_r, ry - riv_r, rx + riv_r, ry + riv_r], fill=HAZARD_AMBER, outline=OUTLINE)


def main() -> None:
    UI_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Adaptive background (432x432)
    adaptive_bg = make_background(432)
    adaptive_bg.save(UI_DIR / "icon_adaptive_bg.png")

    # 2. Adaptive foreground (432x432, emblem strictly inside 264x264 safe circle)
    adaptive_fg = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    draw_weight_emblem(adaptive_fg, 216, 216, 240, monochrome=False)
    adaptive_fg.save(UI_DIR / "icon_adaptive_fg.png")

    # 3. Android 13+ monochrome themed icon (432x432, safe circle 264x264)
    mono = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
    draw_weight_emblem(mono, 216, 216, 240, monochrome=True)
    mono.save(UI_DIR / "icon_monochrome.png")

    # 4. Main icon.png (512x512)
    icon_512 = make_background(512)
    draw_weight_emblem(icon_512, 256, 256, 360, monochrome=False)
    icon_512.save(ROOT / "icon.png")

    # 5. Android legacy main_192x192
    icon_192 = icon_512.resize((192, 192), Image.Resampling.LANCZOS)
    icon_192.save(UI_DIR / "icon_192.png")

    print("Generated launcher icons:")
    for p in [
        ROOT / "icon.png",
        UI_DIR / "icon_192.png",
        UI_DIR / "icon_adaptive_fg.png",
        UI_DIR / "icon_adaptive_bg.png",
        UI_DIR / "icon_monochrome.png",
    ]:
        print(f"  {p.relative_to(ROOT)} ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
