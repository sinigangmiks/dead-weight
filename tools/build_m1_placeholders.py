#!/usr/bin/env python3
"""
DEAD WEIGHT - Milestone 1 Placeholder Asset Generator.

Creates:
  1. 5 lean 1280x720 WebP loading cards in assets/loading/
  2. Starter industrial bass loop OGG (assets/music/albums/album01_route9_dust.ogg)
     + refreshes assets/music/albums/manifest.json if empty
  3. Raw 128x128 (96px core, 17-index Red-channel texel centers i * 15 + 7)
     starter fighter frames (idle, walk) in tools/raw_renders/balanced/
"""

from __future__ import annotations

import json
import math
import random
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
LOADING_DIR = ROOT / "assets" / "loading"
ALBUMS_DIR = ROOT / "assets" / "music" / "albums"
MANIFEST_PATH = ALBUMS_DIR / "manifest.json"
RAW_BALANCED = ROOT / "tools" / "raw_renders" / "balanced"

CELL_W, CELL_H = 128, 128
FLOOR_PY = 112


def idx_byte(i: int) -> int:
    return 0 if i <= 0 else i * 15 + 7


def _draw_concrete_base(w: int, h: int, top_rgb: Tuple[int, int, int], bot_rgb: Tuple[int, int, int], seed: int) -> Image.Image:
    im = Image.new("RGB", (w, h))
    px = im.load()
    rng = random.Random(seed)
    for y in range(h):
        t = y / float(max(1, h - 1))
        r0 = int(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * t)
        g0 = int(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * t)
        b0 = int(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * t)
        band = rng.randint(-3, 3)
        for x in range(w):
            n = band + rng.randint(-4, 4)
            px[x, y] = (
                max(0, min(255, r0 + n)),
                max(0, min(255, g0 + n)),
                max(0, min(255, b0 + n)),
            )
    return im


def _add_floodlight_cone(canvas: Image.Image, cx: int, cy: int, spread: int, color: Tuple[int, int, int], alpha: int) -> None:
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    for step in range(8, 0, -1):
        frac = step / 8.0
        a = int(alpha * (1.0 - frac * 0.72) * 0.35)
        sx = int(spread * frac)
        d.polygon([(cx - 18, cy), (cx + 18, cy), (cx + sx, 620), (cx - sx, 620)], fill=(*color, a))
    # Fixture lamp
    d.rectangle([cx - 26, cy - 8, cx + 26, cy + 4], fill=(22, 24, 28, 255))
    d.rectangle([cx - 18, cy + 2, cx + 18, cy + 8], fill=(*color, 220))
    merged = Image.alpha_composite(canvas.convert("RGBA"), overlay)
    canvas.paste(merged.convert("RGB"))


def _save_webp(im: Image.Image, filename: str) -> None:
    LOADING_DIR.mkdir(parents=True, exist_ok=True)
    out = LOADING_DIR / filename
    im.save(out, format="WEBP", quality=80, method=4)


def build_loading_cards() -> List[str]:
    cards: List[str] = []

    # 1. title_yard.webp (calm midground Y=340..610 so 2x fighter pops cleanly)
    im = _draw_concrete_base(1280, 720, (18, 22, 30), (30, 34, 42), seed=11)
    d = ImageDraw.Draw(im)
    # Distant warehouses & gantry cranes
    for x0, x1, yt in [(0, 190, 210), (210, 440, 260), (490, 710, 235), (760, 1020, 200), (1050, 1280, 240)]:
        d.rectangle([x0, yt, x1, 410], fill=(15, 18, 24))
    # Calm midground concrete wall (Y=340..610 low contrast!)
    d.rectangle([0, 340, 1280, 610], fill=(38, 41, 47))
    for x in range(0, 1280, 128):
        d.line([(x, 340), (x, 610)], fill=(31, 34, 40), width=2)
    # Chain-link fence silhouettes upper edge
    for x in range(0, 1280, 160):
        d.line([(x, 260), (x, 344)], fill=(20, 22, 27), width=4)
    d.line([(0, 265), (1280, 265)], fill=(24, 26, 32), width=3)
    # Wet industrial concrete floor (FLOOR_Y = 610)
    d.rectangle([0, 610, 1280, 720], fill=(22, 24, 29))
    d.line([(0, 610), (1280, 610)], fill=(86, 78, 66), width=3)
    for x in range(0, 1280, 160):
        d.line([(x, 610), (x - 90, 720)], fill=(16, 18, 22), width=2)
    # Sodium floodlights
    _add_floodlight_cone(im, 320, 88, 220, (232, 178, 92), 70)
    _add_floodlight_cone(im, 960, 88, 260, (232, 178, 92), 82)
    _save_webp(im, "title_yard.webp")
    cards.append("title_yard.webp")

    # 2. boot_yard.webp
    im = _draw_concrete_base(1280, 720, (12, 14, 18), (22, 25, 30), seed=12)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 360, 1280, 610], fill=(28, 30, 36))
    d.rectangle([0, 610, 1280, 720], fill=(16, 18, 22))
    d.line([(0, 610), (1280, 610)], fill=(70, 56, 44), width=2)
    _add_floodlight_cone(im, 640, 64, 340, (214, 148, 72), 62)
    _save_webp(im, "boot_yard.webp")
    cards.append("boot_yard.webp")

    # 3. vs_concrete.webp
    im = _draw_concrete_base(1280, 720, (20, 18, 22), (24, 28, 36), seed=13)
    d = ImageDraw.Draw(im)
    # Crimson vs Cyan industrial split seam
    d.polygon([(0, 0), (665, 0), (615, 720), (0, 720)], fill=(44, 22, 24))
    d.polygon([(665, 0), (1280, 0), (1280, 720), (615, 720)], fill=(18, 36, 44))
    d.line([(665, 0), (615, 720)], fill=(232, 185, 107), width=4)
    d.rectangle([0, 610, 1280, 720], fill=(18, 20, 25))
    _save_webp(im, "vs_concrete.webp")
    cards.append("vs_concrete.webp")

    # 4. practice_lab.webp
    im = _draw_concrete_base(1280, 720, (18, 22, 26), (26, 32, 38), seed=14)
    d = ImageDraw.Draw(im)
    for x in range(0, 1280, 64):
        d.line([(x, 0), (x, 610)], fill=(30, 38, 46), width=1)
    for y in range(0, 610, 64):
        d.line([(0, y), (1280, y)], fill=(30, 38, 46), width=1)
    d.rectangle([0, 610, 1280, 720], fill=(22, 26, 32))
    d.line([(0, 610), (1280, 610)], fill=(232, 185, 107), width=3)
    for x in range(128, 1280, 128):
        d.line([(x, 610), (x, 640)], fill=(196, 132, 43), width=2)
    _save_webp(im, "practice_lab.webp")
    cards.append("practice_lab.webp")

    # 5. locker_bay.webp
    im = _draw_concrete_base(1280, 720, (16, 18, 22), (24, 26, 31), seed=15)
    d = ImageDraw.Draw(im)
    for lx in range(60, 1220, 145):
        d.rectangle([lx, 120, lx + 128, 600], fill=(32, 36, 43), outline=(14, 16, 20), width=3)
        for vy in range(150, 210, 12):
            d.line([(lx + 24, vy), (lx + 104, vy)], fill=(18, 20, 25), width=3)
        d.rectangle([lx + 98, 340, lx + 106, 390], fill=(92, 98, 110))
    d.rectangle([0, 610, 1280, 720], fill=(20, 22, 27))
    _add_floodlight_cone(im, 420, 50, 260, (220, 188, 130), 48)
    _add_floodlight_cone(im, 860, 50, 260, (220, 188, 130), 48)
    _save_webp(im, "locker_bay.webp")
    cards.append("locker_bay.webp")

    return cards


def build_starter_music() -> str:
    ALBUMS_DIR.mkdir(parents=True, exist_ok=True)
    existing_oggs = sorted(ALBUMS_DIR.rglob("*.ogg"))
    target_ogg = ALBUMS_DIR / "album01_route9_dust.ogg"
    if existing_oggs:
        return f"kept existing ({len(existing_oggs)} ogg)"

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return "SKIPPED ogg synth (ffmpeg not on PATH)"

    # Synthesize 8-second seamless industrial bass loop @ 120 BPM (16 beats)
    sr = 44100
    dur = 8.0
    n_samples = int(sr * dur)
    rng = random.Random(909)
    notes_hz = [55.0, 55.0, 65.41, 55.0, 55.0, 49.0, 55.0, 73.42]
    buf = bytearray(n_samples * 2)

    for i in range(n_samples):
        t = i / float(sr)
        beat_pos = (t * 2.0) % 1.0
        step_idx = int(t * 2.0) % len(notes_hz)
        freq = notes_hz[step_idx]

        # Dusty saw-ish bass
        phase = (t * freq) % 1.0
        bass = math.sin(2.0 * math.pi * freq * t) * 0.65 + ((phase * 2.0 - 1.0) * 0.25)
        bass_env = math.exp(-beat_pos * 2.8) * 0.55 + 0.15

        # Industrial punch kick on every beat
        kick_freq = 115.0 * math.exp(-beat_pos * 18.0) + 42.0
        kick = math.sin(2.0 * math.pi * kick_freq * beat_pos) * math.exp(-beat_pos * 10.5) * 0.55

        # Off-beat metallic snare/hat dust
        hat_pos = (t * 4.0) % 1.0
        hat = (rng.random() * 2.0 - 1.0) * math.exp(-hat_pos * 26.0) * 0.12
        tape_hiss = (rng.random() * 2.0 - 1.0) * 0.015

        sig = bass * bass_env + kick + hat + tape_hiss
        # Soft saturation
        sig = math.tanh(sig * 1.35) * 0.82
        val = max(-32767, min(32767, int(sig * 32767.0)))
        struct.pack_into("<h", buf, i * 2, val)

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = Path(tf.name)
    try:
        with wave.open(str(tmp_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(bytes(buf))
        cmd = [
            ffmpeg, "-y", "-i", str(tmp_wav),
            "-ar", "44100", "-ac", "2",
            "-c:a", "libvorbis", "-b:a", "112k",
            str(target_ogg),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not target_ogg.is_file():
            return f"ffmpeg failed: {res.stderr.strip()[:120]}"
    finally:
        tmp_wav.unlink(missing_ok=True)

    # Refresh manifest immediately if empty
    manifest = {
        "schema_version": 1,
        "track_count": 1,
        "tracks": [
            {
                "id": "album01_route9_dust",
                "title": "Route 9 Dust (Loop)",
                "album": "album01",
                "path": "res://assets/music/albums/album01_route9_dust.ogg",
                "size_bytes": target_ogg.stat().st_size,
                "preview_start_sec": 0.0,
            }
        ],
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return f"generated {target_ogg.name} ({target_ogg.stat().st_size} bytes)"


def _draw_tapered_limb(
    grid: List[List[int]],
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    r0: float,
    r1: float,
    ramp: Tuple[int, int, int],
    shade_bias: float = 0.0,
) -> None:
    """Rasterizes a tapered capsule segment with 3-tone cel shading (light top-front)."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    len_sq = dx * dx + dy * dy
    max_r = max(r0, r1) + 1.5
    bx0 = max(0, int(math.floor(min(x0, x1) - max_r)))
    bx1 = min(CELL_W - 1, int(math.ceil(max(x0, x1) + max_r)))
    by0 = max(0, int(math.floor(min(y0, y1) - max_r)))
    by1 = min(CELL_H - 1, int(math.ceil(max(y0, y1) + max_r)))
    seg_len = math.sqrt(len_sq) if len_sq > 1e-6 else 1.0
    # Perpendicular normal pointing roughly upper-right (light direction)
    nx, ny = -dy / seg_len, dx / seg_len
    if nx * 0.6 + ny * -0.8 < 0.0:
        nx, ny = -nx, -ny
    for y in range(by0, by1 + 1):
        for x in range(bx0, bx1 + 1):
            t = 0.0 if len_sq < 1e-6 else max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / len_sq))
            cx = x0 + dx * t
            cy = y0 + dy * t
            rad = r0 + (r1 - r0) * t
            vx, vy = x - cx, y - cy
            dist = math.sqrt(vx * vx + vy * vy)
            if dist <= rad:
                # 3-tone cel shading along normal vs light
                proj = (vx * nx + vy * ny) / max(0.5, rad) + shade_bias
                if proj > 0.30:
                    grid[y][x] = ramp[2]
                elif proj < -0.26:
                    grid[y][x] = ramp[0]
                else:
                    grid[y][x] = ramp[1]


def _draw_poly_shaded(
    grid: List[List[int]],
    pts: List[Tuple[float, float]],
    ramp: Tuple[int, int, int],
    shade_bias: float = 0.0,
) -> None:
    """Scanline fills a convex/simple polygon with crisp 3-tone cel shading."""
    min_x = max(0, int(math.floor(min(p[0] for p in pts))))
    max_x = min(CELL_W - 1, int(math.ceil(max(p[0] for p in pts))))
    min_y = max(0, int(math.floor(min(p[1] for p in pts))))
    max_y = min(CELL_H - 1, int(math.ceil(max(p[1] for p in pts))))
    cx = sum(p[0] for p in pts) / float(len(pts))
    cy = sum(p[1] for p in pts) / float(len(pts))
    half_w = max(1.0, (max_x - min_x) * 0.5)
    half_h = max(1.0, (max_y - min_y) * 0.5)

    for y in range(min_y, max_y + 1):
        py = y + 0.5
        xs: List[float] = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= py < y2) or (y2 <= py < y1):
                frac = (py - y1) / (y2 - y1)
                xs.append(x1 + frac * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            sx0 = max(min_x, int(math.floor(xs[k])))
            sx1 = min(max_x, int(math.ceil(xs[k + 1])))
            for x in range(sx0, sx1 + 1):
                # Light comes from top-front (+X, -Y)
                lit = ((x - cx) / half_w) * 0.65 - ((y - cy) / half_h) * 0.55 + shade_bias
                if lit > 0.28:
                    grid[y][x] = ramp[2]
                elif lit < -0.22:
                    grid[y][x] = ramp[0]
                else:
                    grid[y][x] = ramp[1]


def _draw_ellipse_shaded(
    grid: List[List[int]],
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    ramp: Tuple[int, int, int],
    shade_bias: float = 0.0,
) -> None:
    x0 = max(0, int(math.floor(cx - rx - 1)))
    x1 = min(CELL_W - 1, int(math.ceil(cx + rx + 1)))
    y0 = max(0, int(math.floor(cy - ry - 1)))
    y1 = min(CELL_H - 1, int(math.ceil(cy + ry + 1)))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            nx = (x - cx) / max(0.5, rx)
            ny = (y - cy) / max(0.5, ry)
            if nx * nx + ny * ny <= 1.0:
                lit = nx * 0.62 - ny * 0.65 + shade_bias
                if lit > 0.28:
                    grid[y][x] = ramp[2]
                elif lit < -0.25:
                    grid[y][x] = ramp[0]
                else:
                    grid[y][x] = ramp[1]


def _draw_boot(grid: List[List[int]], ankle: Tuple[float, float], toe_len: float, facing: float = 1.0) -> None:
    ax, ay = ankle
    sole_y = float(FLOOR_PY - 1)
    # Tapered combat boot planted flush on Y = FLOOR_PY - 1 (111)
    pts = [
        (ax - 5.5 * facing, ay - 2.0),
        (ax + 4.5 * facing, ay - 1.0),
        (ax + toe_len * facing, sole_y - 4.0),
        (ax + (toe_len + 1.5) * facing, sole_y),
        (ax - 7.5 * facing, sole_y),
        (ax - 6.5 * facing, sole_y - 5.0),
    ]
    _draw_poly_shaded(grid, pts, (11, 12, 13))
    # Boot lace/sole accent highlight
    sx0 = int(round(min(ax - 7.0 * facing, ax + (toe_len + 1.0) * facing)))
    sx1 = int(round(max(ax - 7.0 * facing, ax + (toe_len + 1.0) * facing)))
    for x in range(max(0, sx0), min(CELL_W, sx1 + 1)):
        grid[FLOOR_PY - 1][x] = 11


def _draw_fist(grid: List[List[int]], center: Tuple[float, float], r: float, is_lead: bool) -> None:
    cx, cy = center
    # Taped street wraps (11..13) with accent knuckle strap (14..16)
    _draw_ellipse_shaded(grid, cx, cy, r * 1.15, r * 0.95, (11, 12, 13), shade_bias=0.18 if is_lead else -0.15)
    _draw_tapered_limb(grid, (cx - r * 0.65, cy + 0.5), (cx + r * 0.75, cy - 0.5), 1.9, 1.9, (14, 15, 16), shade_bias=0.15 if is_lead else -0.1)


def _draw_starter_fighter(pose: Dict[str, float]) -> Tuple[Image.Image, Dict[str, dict]]:
    """Draws a crisp 3/4 side-view street-fighting stance (96px core, feet flush at Y=112)."""
    grid: List[List[int]] = [[0] * CELL_W for _ in range(CELL_H)]

    SKIN = (2, 3, 4)
    TOP = (5, 6, 7)
    PANTS = (8, 9, 10)
    TRIM = (14, 15, 16)

    lean = pose["lean"]
    bob = pose["bob"]
    hip_x = 58.0 + pose["hip_dx"]
    hip_y = 63.0 + bob

    # Back leg (trailing left, knee bent outward slightly)
    b_hip = (hip_x - 6.0, hip_y)
    b_knee = (hip_x - 16.0 + pose["b_knee_dx"], 84.0 + bob * 0.45)
    b_ankle = (hip_x - 21.0 + pose["b_foot_dx"], 104.0)
    _draw_tapered_limb(grid, b_hip, b_knee, 8.2, 6.2, PANTS, shade_bias=-0.35)
    _draw_tapered_limb(grid, b_knee, b_ankle, 6.2, 4.4, PANTS, shade_bias=-0.35)
    _draw_boot(grid, b_ankle, toe_len=9.5)

    # Front leg (staggered forward right, strong bend)
    f_hip = (hip_x + 7.0, hip_y)
    f_knee = (hip_x + 20.0 + pose["f_knee_dx"], 82.0 + bob * 0.45)
    f_ankle = (hip_x + 16.0 + pose["f_foot_dx"], 104.0)
    _draw_tapered_limb(grid, f_hip, f_knee, 9.0, 6.6, PANTS, shade_bias=0.18)
    _draw_tapered_limb(grid, f_knee, f_ankle, 6.5, 4.5, PANTS, shade_bias=0.18)
    _draw_boot(grid, f_ankle, toe_len=11.0)

    # Angled shoulder line & torso (3/4 street-fighting lean)
    sh_cx = hip_x + 3.0 + lean
    sh_y = 39.0 + bob
    rear_sh = (sh_cx - 11.0, sh_y + 2.0)
    lead_sh = (sh_cx + 12.0, sh_y - 1.0)

    # Back arm (drawn behind torso for clean depth)
    r_elb = (rear_sh[0] + pose["r_elb_dx"], rear_sh[1] + 12.0 + pose["r_elb_dy"])
    r_fist = (rear_sh[0] + pose["r_fist_dx"], rear_sh[1] + pose["r_fist_dy"])
    _draw_tapered_limb(grid, rear_sh, r_elb, 5.2, 4.2, TOP, shade_bias=-0.35)
    _draw_tapered_limb(grid, r_elb, r_fist, 4.0, 3.2, SKIN, shade_bias=-0.30)
    _draw_fist(grid, r_fist, 4.8, is_lead=False)

    # Angled torso polygon (tapered waist to broad shoulders)
    torso_pts = [
        (hip_x - 10.0, hip_y + 2.0),
        (hip_x + 10.0, hip_y + 2.0),
        (lead_sh[0] + 5.0, lead_sh[1] - 3.0),
        (sh_cx + 1.0, sh_y - 6.0),
        (rear_sh[0] - 4.0, rear_sh[1] - 2.0),
    ]
    _draw_poly_shaded(grid, torso_pts, TOP, shade_bias=0.05)

    # Belt / waist accent sash + diagonal jacket trim stripe
    belt_pts = [
        (hip_x - 10.5, hip_y - 3.0),
        (hip_x + 10.5, hip_y - 2.5),
        (hip_x + 10.0, hip_y + 2.0),
        (hip_x - 10.0, hip_y + 1.5),
    ]
    _draw_poly_shaded(grid, belt_pts, TRIM, shade_bias=0.10)
    _draw_tapered_limb(grid, (lead_sh[0] + 2.0, lead_sh[1] + 1.0), (hip_x + 6.5, hip_y - 3.0), 1.8, 1.5, TRIM, shade_bias=0.25)

    # Angled neck & head facing 3/4 right (head top Y ~ 16)
    neck_base = (sh_cx + 1.0, sh_y - 5.0)
    head_c = (sh_cx + 4.0 + lean * 0.25, 25.0 + bob)
    _draw_tapered_limb(grid, neck_base, (head_c[0] - 1.5, head_c[1] + 5.0), 4.8, 4.2, SKIN, shade_bias=-0.1)
    # Jawline/cranium
    _draw_ellipse_shaded(grid, head_c[0], head_c[1], 8.8, 9.2, SKIN, shade_bias=0.15)
    # Hair swept back (3/4 silhouette)
    hair_pts = [
        (head_c[0] - 9.5, head_c[1] - 1.0),
        (head_c[0] - 6.0, head_c[1] - 10.0),
        (head_c[0] + 4.5, head_c[1] - 9.5),
        (head_c[0] + 9.2, head_c[1] - 4.0),
        (head_c[0] + 2.0, head_c[1] - 3.5),
        (head_c[0] - 4.0, head_c[1] - 1.5),
    ]
    _draw_poly_shaded(grid, hair_pts, TOP, shade_bias=0.05)
    # Headband accent strip
    _draw_tapered_limb(
        grid,
        (head_c[0] - 8.5, head_c[1] - 3.2),
        (head_c[0] + 8.5, head_c[1] - 4.2),
        1.7,
        1.5,
        TRIM,
        shade_bias=0.22,
    )
    # Crisp brow/eye shadow glint (facing +X)
    ex, ey = int(round(head_c[0] + 4.2)), int(round(head_c[1] - 0.5))
    if 0 <= ex < CELL_W - 1 and 0 <= ey < CELL_H:
        grid[ey][ex] = 5
        grid[ey][ex + 1] = 5

    # Front/lead arm (raised high guard or extended jab on strike_5L)
    l_elb = (lead_sh[0] + pose["l_elb_dx"], lead_sh[1] + pose["l_elb_dy"])
    l_fist = (lead_sh[0] + pose["l_fist_dx"], lead_sh[1] + pose["l_fist_dy"])
    # Upper sleeve + tapered muscular forearm
    _draw_tapered_limb(grid, lead_sh, l_elb, 6.0, 4.4, TOP, shade_bias=0.22)
    _draw_tapered_limb(grid, l_elb, l_fist, 4.4, 3.2, SKIN, shade_bias=0.25)
    _draw_fist(grid, l_fist, pose.get("l_fist_r", 5.2), is_lead=True)

    buf = bytearray(CELL_W * CELL_H * 4)
    for y in range(CELL_H):
        for x in range(CELL_W):
            idx = grid[y][x]
            if idx == 0:
                continue
            v = idx_byte(idx)
            o = (y * CELL_W + x) * 4
            buf[o] = buf[o + 1] = buf[o + 2] = v
            buf[o + 3] = 255
    im = Image.frombytes("RGBA", (CELL_W, CELL_H), bytes(buf))
    sockets = {
        "foot_anchor": {"sub_x": 58.0, "sub_y": float(FLOOR_PY)},
        "head": {"sub_x": round(head_c[0], 1), "sub_y": round(head_c[1], 1)},
        "lead_fist": {"sub_x": round(l_fist[0], 1), "sub_y": round(l_fist[1], 1)},
        "rear_fist": {"sub_x": round(r_fist[0], 1), "sub_y": round(r_fist[1], 1)},
    }
    return im, sockets


def build_raw_starter_frames() -> List[str]:
    base_pose = {
        "lean": 5.0,
        "bob": 0.0,
        "hip_dx": 0.0,
        "b_knee_dx": 0.0,
        "b_foot_dx": 0.0,
        "f_knee_dx": 0.0,
        "f_foot_dx": 0.0,
        "r_elb_dx": 14.0,
        "r_elb_dy": 2.0,
        "r_fist_dx": 28.0,
        "r_fist_dy": -6.0,
        "l_elb_dx": 4.0,
        "l_elb_dy": 14.0,
        "l_fist_dx": 18.0,
        "l_fist_dy": 1.0,
        "l_fist_r": 5.2,
    }

    def p(**overrides: float) -> Dict[str, float]:
        d = dict(base_pose)
        d.update(overrides)
        return d

    clips: Dict[str, List[Dict[str, float]]] = {
        "idle": [
            p(bob=0.0, lean=5.0, l_fist_dx=18.0, l_fist_dy=1.0),
            p(bob=1.5, lean=5.8, l_fist_dx=19.5, l_fist_dy=2.5, r_fist_dy=-4.5),
            p(bob=2.5, lean=6.2, l_fist_dx=20.0, l_fist_dy=3.5, r_fist_dy=-3.5),
            p(bob=1.0, lean=5.4, l_fist_dx=18.8, l_fist_dy=2.0),
        ],
        "walk": [
            p(bob=0.5, lean=6.5, b_foot_dx=-7.0, b_knee_dx=-5.0, f_foot_dx=7.0, f_knee_dx=5.0, l_fist_dx=19.0),
            p(bob=2.0, lean=5.5, b_foot_dx=0.0, b_knee_dx=-2.0, f_foot_dx=0.0, f_knee_dx=2.0, l_fist_dx=17.5),
            p(bob=0.5, lean=6.8, b_foot_dx=6.0, b_knee_dx=3.0, f_foot_dx=-6.0, f_knee_dx=-4.0, l_fist_dx=20.0),
            p(bob=2.0, lean=5.5, b_foot_dx=0.0, b_knee_dx=-1.0, f_foot_dx=1.0, f_knee_dx=1.0, l_fist_dx=18.0),
        ],
        "strike_5L": [
            # Anticipation coil
            p(bob=1.0, lean=2.0, hip_dx=-2.0, l_elb_dx=-3.0, l_elb_dy=12.0, l_fist_dx=9.0, l_fist_dy=3.0, r_fist_dx=24.0),
            # Fast straight lead jab snap
            p(bob=0.5, lean=10.5, hip_dx=4.0, f_knee_dx=4.0, l_elb_dx=21.0, l_elb_dy=1.0, l_fist_dx=40.0, l_fist_dy=-2.0, l_fist_r=5.8, r_fist_dx=21.0, r_fist_dy=-4.0),
            # Impact extension hold
            p(bob=1.0, lean=11.0, hip_dx=4.5, f_knee_dx=4.5, l_elb_dx=22.0, l_elb_dy=1.5, l_fist_dx=42.0, l_fist_dy=-1.5, l_fist_r=5.8, r_fist_dx=20.0, r_fist_dy=-3.5),
            # Guard recovery
            p(bob=0.5, lean=6.5, hip_dx=1.5, l_elb_dx=8.0, l_elb_dy=11.0, l_fist_dx=24.0, l_fist_dy=1.0),
        ],
    }

    out_info: List[str] = []
    for clip_name, poses in clips.items():
        cdir = RAW_BALANCED / clip_name
        cdir.mkdir(parents=True, exist_ok=True)
        frames_meta = []
        for fi, pose in enumerate(poses):
            im, sockets = _draw_starter_fighter(pose)
            fname = f"{clip_name}_{fi:02d}.png"
            im.save(cdir / fname, format="PNG")
            frames_meta.append({
                "file": fname,
                "source_frame": fi,
                "sockets": sockets,
            })
        manifest = {
            "clip": clip_name,
            "mode": "indexed",
            "cell_size": [CELL_W, CELL_H],
            "expected_floor_py": FLOOR_PY,
            "target_core_height_px": 96.0,
            "max_foot_drift_px": 0.0,
            "frames": frames_meta,
        }
        (cdir / "sockets.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        out_info.append(f"{clip_name}({len(poses)})")
    return out_info


def main() -> int:
    cards = build_loading_cards()
    music_status = build_starter_music()
    clips = build_raw_starter_frames()
    print(f"[build_m1_placeholders] OK: loading={len(cards)} music=({music_status}) raw_clips={','.join(clips)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
