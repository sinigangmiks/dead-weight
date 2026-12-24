#!/usr/bin/env python3
"""
DEAD WEIGHT — M2 Balen-Abu Diesel Yard Arena Art Generator.

Generates 6 crisp industrial pixel-art PNG layers matching
data/arenas/balen_abu_yard.json and docs/ART_BIBLE.md:
  - bg_sky.png       (1560x380)
  - bg_far.png       (1560x320)
  - bg_mid.png       (1560x310) — calm low-saturation midground (Y=340..610)
  - crowd_strip.png  (1024x128) — 4-frame crowd silhouette atlas (256x128 each)
  - floor_bay.png    (1560x140) — stained concrete floor anchored at FLOOR_Y=610
  - fg_bumper.png    (1560x720) — left concrete/chain-link WALL + right barricade framing
All layers stay <= 2048x2048 and keep total size compact.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "arenas" / "balen_abu_yard"
PROOF_PATH = ROOT / "tools" / "asset_catalog" / "arena_balen_abu_proof.png"


def add_dither_band(img: Image.Image, y0: int, y1: int, c_top: tuple[int, int, int], c_bot: tuple[int, int, int], step: int = 2) -> None:
    px = img.load()
    w, _ = img.size
    h_span = max(1, y1 - y0)
    bayer = (
        (0, 8, 2, 10),
        (12, 4, 14, 6),
        (3, 11, 1, 9),
        (15, 7, 13, 5),
    )
    for y in range(y0, y1):
        t = (y - y0) / h_span
        for x in range(0, w, step):
            threshold = (bayer[(y // step) & 3][(x // step) & 3] + 0.5) / 16.0
            pick = c_bot if t > threshold else c_top
            for sx in range(step):
                if x + sx < w:
                    px[x + sx, y] = (*pick, 255)


def build_sky() -> None:
    w, h = 1560, 380
    img = Image.new("RGBA", (w, h), (26, 28, 34, 255))
    add_dither_band(img, 0, 140, (24, 26, 33), (44, 42, 42), step=2)
    add_dither_band(img, 140, 260, (44, 42, 42), (79, 64, 48), step=2)
    add_dither_band(img, 260, h, (79, 64, 48), (112, 86, 56), step=2)
    draw = ImageDraw.Draw(img)
    # Subtle dusty clouds / industrial haze bars
    rng = random.Random(101)
    for _ in range(18):
        cx = rng.randint(0, w - 180)
        cy = rng.randint(36, 260)
        cw = rng.randint(120, 320)
        ch = rng.randint(10, 26)
        draw.rectangle([cx, cy, cx + cw, cy + ch], fill=(64, 58, 52, 80))
    # Warm distant sodium glow orb (low contrast behind clouds)
    for r, a in [(130, 18), (92, 24), (58, 32)]:
        draw.ellipse([780 - r, 260 - r, 780 + r, 260 + r], fill=(214, 162, 92, a))
    img.save(OUT_DIR / "bg_sky.png", optimize=True)


def build_far() -> None:
    w, h = 1560, 320
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Distant mountain ridge / quarry rim
    pts = [(0, h)]
    for x in range(0, w + 40, 40):
        ry = 148 + int(math.sin(x * 0.0065) * 28 + math.cos(x * 0.017) * 14)
        pts.append((x, ry))
    pts.append((w, h))
    draw.polygon(pts, fill=(38, 39, 44, 255))

    # Distant fuel storage silos & corrugated warehouses (low-contrast slate)
    silos = [(90, 96, 150), (260, 118, 120), (520, 140, 210), (960, 128, 170), (1240, 90, 190)]
    for sx, sy, sw in silos:
        draw.rectangle([sx, sy, sx + sw, h], fill=(32, 34, 40, 255))
        draw.rectangle([sx, sy, sx + sw, sy + 6], fill=(96, 78, 54, 220))  # dusk rim highlight
        # Subtle panel seams
        for px in range(sx + 24, sx + sw, 28):
            draw.line([px, sy + 8, px, h], fill=(26, 28, 33, 255), width=2)

    # Gantry crane silhouette at center-right
    gx = 780
    draw.rectangle([gx, 34, gx + 14, h], fill=(30, 31, 36, 255))
    draw.rectangle([gx + 88, 34, gx + 102, h], fill=(30, 31, 36, 255))
    draw.rectangle([gx - 120, 38, gx + 230, 54], fill=(30, 31, 36, 255))
    for i in range(-100, 220, 28):
        draw.line([gx + i, 54, gx + i + 20, 38], fill=(42, 43, 48, 255), width=2)

    # Warm amber horizon lights (tiny pinpoint beacons)
    for lx in [140, 310, 610, 830, 1060, 1340]:
        draw.rectangle([lx, 175, lx + 4, 179], fill=(224, 166, 88, 200))

    img.save(OUT_DIR / "bg_far.png", optimize=True)


def build_mid() -> None:
    """Calm midground bay wall (Y=340..610 -> low saturation concrete & trusses)."""
    w, h = 1560, 310
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Concrete bay wall body (desaturated charcoal-slate so fighters pop cleanly!)
    draw.rectangle([0, 40, w, h], fill=(44, 46, 51, 255))
    # Subtle top steel eaves beam
    draw.rectangle([0, 30, w, 46], fill=(32, 34, 39, 255))
    draw.rectangle([0, 46, w, 50], fill=(78, 66, 50, 180))

    # Concrete pillar bays every 260px
    for bx in range(0, w + 1, 260):
        draw.rectangle([bx - 16, 42, bx + 16, h], fill=(36, 38, 43, 255))
        draw.rectangle([bx - 16, 42, bx - 13, h], fill=(56, 58, 64, 255))
        # Subtle recessed corrugated roller shutter between bays
        rx0 = bx + 28
        rx1 = bx + 232
        if rx1 < w:
            draw.rectangle([rx0, 92, rx1, h - 18], fill=(39, 41, 46, 255))
            for sy in range(104, h - 18, 12):
                draw.line([rx0, sy, rx1, sy], fill=(32, 34, 38, 255), width=2)

    # Subtle weathered stencil "BAY 04" / "ROUTE 9" geometric bars (low contrast)
    draw.rectangle([660, 118, 760, 124], fill=(82, 72, 58, 130))
    draw.rectangle([660, 130, 728, 136], fill=(82, 72, 58, 110))
    draw.rectangle([660, 142, 746, 148], fill=(82, 72, 58, 95))

    # Left boundary concrete+chain-link visual bay marker (x ~ 220..300 in 1560 world)
    # World playable min_x = -480 -> pixel x = 780 - 480 = 300!
    lx = 300
    draw.rectangle([0, 40, lx, h], fill=(34, 35, 39, 255))
    # Subtle yellow-ochre diagonal hazard stripe on left concrete wall
    for y in range(190, h, 24):
        draw.polygon([(lx - 18, y), (lx, y - 10), (lx, y + 4), (lx - 18, y + 14)], fill=(122, 92, 42, 200))
    # Chain-link cross-hatch above left wall
    for cx in range(40, lx - 12, 16):
        draw.line([cx, 48, cx + 64, 180], fill=(58, 61, 68, 140), width=1)
        draw.line([cx + 64, 48, cx, 180], fill=(58, 61, 68, 140), width=1)

    # Right boundary crowd barricade recess (x >= 780 + 480 = 1260)
    rx = 1260
    draw.rectangle([rx, 80, w, h], fill=(28, 29, 34, 255))
    draw.rectangle([rx - 10, 210, rx + 290, 224], fill=(64, 62, 60, 255))
    for px in range(rx, w, 48):
        draw.rectangle([px, 224, px + 8, h], fill=(48, 47, 46, 255))

    # Soft sodium overhead lamps (gentle ambient cones alpha-composited cleanly!)
    cone_overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    cone_draw = ImageDraw.Draw(cone_overlay)
    for fx in [420, 780, 1140]:
        draw.rectangle([fx - 26, 24, fx + 26, 36], fill=(22, 23, 27, 255))
        draw.rectangle([fx - 18, 34, fx + 18, 39], fill=(228, 180, 108, 230))
        cone_draw.polygon([(fx - 22, 40), (fx + 22, 40), (fx + 100, h), (fx - 100, h)], fill=(214, 168, 98, 22))
    img = Image.alpha_composite(img, cone_overlay)

    # Concrete grit noise
    rng = random.Random(202)
    px = img.load()
    for _ in range(3600):
        nx = rng.randint(0, w - 1)
        ny = rng.randint(46, h - 1)
        r, g, b, a = px[nx, ny]
        if a > 200:
            d = rng.randint(-6, 6)
            px[nx, ny] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)), a)

    img.save(OUT_DIR / "bg_mid.png", optimize=True)


def build_crowd_strip() -> None:
    """4-frame crowd silhouette atlas (1024x128 -> 256x128 per frame)."""
    fw, fh = 256, 128
    frames = 4
    img = Image.new("RGBA", (fw * frames, fh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    specs = [
        (16, 42, 34),
        (54, 34, 38),
        (96, 46, 34),
        (134, 30, 40),
        (178, 40, 36),
        (216, 48, 32),
    ]
    for fi in range(frames):
        ox = fi * fw
        for idx, (sx, base_y, bw) in enumerate(specs):
            bob = int(round(math.sin((fi / frames) * math.tau + idx * 1.1) * 4.0))
            head_x = ox + sx + bw // 2
            head_y = base_y + bob
            # Low-saturation dark silhouette + subtle warm rim
            sil = (24, 25, 30, 255)
            rim = (76, 66, 54, 220)
            draw.ellipse([head_x - 10, head_y, head_x + 10, head_y + 20], fill=sil)
            draw.arc([head_x - 10, head_y, head_x + 10, head_y + 20], start=190, end=350, fill=rim, width=2)
            draw.rectangle([ox + sx + 2, head_y + 20, ox + sx + bw - 2, fh], fill=sil)
            # Raised fist cheer on alternating frames
            if (idx + fi) % 3 == 0:
                ax = head_x + (14 if idx % 2 == 0 else -18)
                draw.rectangle([ax, head_y - 12, ax + 8, head_y + 24], fill=sil)
                draw.rectangle([ax, head_y - 14, ax + 8, head_y - 10], fill=rim)
    img.save(OUT_DIR / "crowd_strip.png", optimize=True)


def build_floor() -> None:
    """Stained concrete bay floor (1560x140), anchored cleanly at FLOOR_Y=610."""
    w, h = 1560, 140
    img = Image.new("RGBA", (w, h), (52, 53, 56, 255))
    draw = ImageDraw.Draw(img)

    # Top edge bevel right at FLOOR_Y
    draw.rectangle([0, 0, w, 6], fill=(78, 76, 72, 255))
    draw.rectangle([0, 6, w, 10], fill=(38, 39, 43, 255))
    draw.rectangle([0, 10, w, 46], fill=(56, 56, 58, 255))
    draw.rectangle([0, 46, w, h], fill=(42, 43, 47, 255))

    # Concrete slab joints
    for x in range(0, w, 130):
        draw.line([x, 0, x - 36, h], fill=(30, 31, 35, 255), width=2)

    # Painted play-boundary hazard stripes at x=300 (-480px wall) & x=1260 (+480px crowd)
    for bx, col in [(300, (186, 128, 44, 210)), (1260, (164, 72, 52, 210))]:
        draw.rectangle([bx - 6, 4, bx + 6, 46], fill=col)
        for dy in range(4, 46, 10):
            draw.rectangle([bx - 6, dy, bx + 6, dy + 4], fill=(32, 33, 36, 220))

    # Subtle oil puddles & drainage grate
    draw.ellipse([540, 22, 640, 38], fill=(34, 35, 39, 170))
    draw.ellipse([930, 18, 1020, 32], fill=(34, 35, 39, 150))
    draw.rectangle([740, 12, 820, 28], fill=(28, 29, 32, 255))
    for gx in range(746, 818, 8):
        draw.line([gx, 14, gx, 26], fill=(64, 65, 68, 255), width=2)

    # Subtle speckle grit
    rng = random.Random(303)
    px = img.load()
    for _ in range(4500):
        nx = rng.randint(0, w - 1)
        ny = rng.randint(0, h - 1)
        r, g, b, a = px[nx, ny]
        d = rng.randint(-8, 8)
        px[nx, ny] = (max(0, min(255, r + d)), max(0, min(255, g + d)), max(0, min(255, b + d)), a)

    img.save(OUT_DIR / "floor_bay.png", optimize=True)


def build_fg_bumper() -> None:
    """Minimal foreground framing bumper (left concrete/chain pillar + right barrier cap)."""
    w, h = 1560, 720
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    # Far-left edge I-beam (outside play X=-480 -> pixel x=300)
    draw.rectangle([0, 0, 72, h], fill=(18, 19, 23, 235))
    draw.rectangle([68, 0, 76, h], fill=(68, 56, 40, 200))
    # Far-right corner post edge
    draw.rectangle([w - 64, 0, w, h], fill=(18, 19, 23, 225))
    draw.rectangle([w - 68, 0, w - 62, h], fill=(68, 50, 42, 180))
    # Subtle bottom foreground girder shadow
    draw.rectangle([0, h - 16, w, h], fill=(14, 15, 18, 200))
    img.save(OUT_DIR / "fg_bumper.png", optimize=True)


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _apply_lut_2x(frame_rgba: Image.Image, palette_hex: list[str], is_p2: bool = False) -> Image.Image:
    lut: list[tuple[int, int, int, int]] = []
    for i in range(17):
        if i == 0 or i >= len(palette_hex):
            lut.append((0, 0, 0, 0))
            continue
        r, g, b = _hex_to_rgb(palette_hex[i])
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

    w, h = frame_rgba.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    src = frame_rgba.load()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            sr, _, _, sa = src[x, y]
            if sa < 128:
                continue
            idx = max(0, min(16, int((sr / 255.0) * 17.0)))
            dst[x, y] = lut[idx]
    return out.resize((w * 2, h * 2), Image.Resampling.NEAREST)


def build_proof_composite() -> None:
    """Exports tools/asset_catalog/arena_balen_abu_proof.png (1280x720 with P1 Datu & P2 Braga @ 2x)."""
    PROOF_PATH.parent.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGBA", (1280, 720), (24, 26, 32, 255))
    # World center x=640 corresponds to arena pixel x=780 -> paste offset = 640 - 780 = -140
    ox = -140
    layers = [
        ("bg_sky.png", (ox, 0)),
        ("bg_far.png", (ox, 80)),
        ("bg_mid.png", (ox, 300)),
        ("floor_bay.png", (ox, 610)),
    ]
    for fname, pos in layers:
        layer = Image.open(OUT_DIR / fname).convert("RGBA")
        canvas.alpha_composite(layer, pos)

    crowd_atlas = Image.open(OUT_DIR / "crowd_strip.png").convert("RGBA")
    crowd_f0 = crowd_atlas.crop((0, 0, 256, 128))
    canvas.alpha_composite(crowd_f0, (640 + 572 - 128, 546 - 64))

    roster_data = json.loads((ROOT / "data" / "roster.json").read_text(encoding="utf-8"))
    by_id = {f["id"]: f for f in roster_data.get("fighters", [])}
    strip_path = ROOT / "assets" / "sprites" / "verified" / "balanced" / "balanced_idle_strip.png"
    sockets = json.loads((ROOT / "assets" / "sprites" / "verified" / "balanced" / "sockets.json").read_text(encoding="utf-8"))
    f0_reg = sockets["clips"]["idle"]["frames"][0]["region"]
    strip_img = Image.open(strip_path).convert("RGBA")
    cell = strip_img.crop((f0_reg[0], f0_reg[1], f0_reg[0] + f0_reg[2], f0_reg[1] + f0_reg[3]))

    p1_img = _apply_lut_2x(cell, by_id["datu"]["palette_17_hex"], is_p2=False)
    p2_img = _apply_lut_2x(cell, by_id["braga"]["palette_17_hex"], is_p2=True).transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    draw = ImageDraw.Draw(canvas)
    foot_anchor_y_2x = 112 * 2 # 224 inside 256x256
    paste_y = 610 - foot_anchor_y_2x
    # Contact shadows & fighters centered at X = 640 +/- 160
    for cx, f_img, is_p2 in [(480, p1_img, False), (800, p2_img, True)]:
        draw.rectangle([cx - 44, 606, cx + 44, 614], fill=(0, 0, 0, 110))
        canvas.alpha_composite(f_img, (cx - 128, paste_y))
        my = 610 - 206
        if not is_p2:
            draw.polygon([(cx, my + 12), (cx - 9, my - 4), (cx + 9, my - 4)], fill=(224, 68, 56, 235))
        else:
            draw.polygon([(cx, my - 6), (cx + 9, my + 4), (cx, my + 14), (cx - 9, my + 4)], fill=(56, 204, 230, 235))

    fg = Image.open(OUT_DIR / "fg_bumper.png").convert("RGBA")
    canvas.alpha_composite(fg, (ox, 0))

    # Subtle reference line & caption
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([16, 16, 610, 44], fill=(14, 16, 20, 210), outline=(196, 132, 46, 220))
    draw.text((26, 24), "BALEN-ABU DIESEL YARD // 1280x720 PROOF | FLOOR_Y=610 | P1 DATU vs P2 BRAGA", fill=(242, 232, 212, 255))
    draw.line([(0, 340), (1280, 340)], fill=(196, 160, 92, 60), width=1)
    draw.line([(0, 610), (1280, 610)], fill=(196, 160, 92, 95), width=1)
    canvas.convert("RGB").save(PROOF_PATH, optimize=True)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_sky()
    build_far()
    build_mid()
    build_crowd_strip()
    build_floor()
    build_fg_bumper()
    build_proof_composite()
    total = sum(p.stat().st_size for p in OUT_DIR.glob("*.png"))
    print(f"[build_m2_arena_art] OK: wrote 6 PNGs to {OUT_DIR.relative_to(ROOT).as_posix()} ({total:,} bytes) + proof={PROOF_PATH.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
