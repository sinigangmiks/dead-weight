#!/usr/bin/env python3
"""
DEAD WEIGHT - 17-Index Sprite Strip, LUT Verifier & Palette Roster Proof Builder.

Checks every PNG under assets/sprites/verified/ (if present):
  - Dimensions <= 2048x2048
  - Non-transparent pixels encode red-channel texel centers i * 15 + 7 (i in 1..16)
  - Companion .import file enforces compress/mode=0, mipmaps/generate=false, fix_alpha_border=false

Also generates tools/asset_catalog/palette_roster_proof.png showing all 10 fighters
with their P1 17-index LUT and P2 Cyan/Ice mirror shift.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SPRITES_DIR = ROOT / "assets" / "sprites" / "verified"
ROSTER_PATH = ROOT / "data" / "roster.json"
PALETTE_PROOF_PATH = ROOT / "tools" / "asset_catalog" / "palette_roster_proof.png"
VALID_RED_VALUES = {0} | {i * 15 + 7 for i in range(1, 17)}


def hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    h = hex_str.strip().lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)) if len(h) >= 6 else (255, 0, 255)


def is_cool_accent(rgb: Tuple[int, int, int]) -> bool:
    r, g, b = rgb
    return (b - r) > 25 or ((g - r) > 45 and b > 90)


def make_p2_mirror_lut(p1_lut: List[Tuple[int, int, int]]) -> List[Tuple[int, int, int]]:
    out = list(p1_lut)
    if len(out) == 17:
        if is_cool_accent(out[15]):
            # P1 already wears cool blue/cyan/teal -> shift P2 mirror to warm Amber/Crimson.
            out[14] = (143, 38, 26)
            out[15] = (217, 78, 40)
            out[16] = (245, 164, 66)
            for idx in (5, 6, 7):
                r, g, b = out[idx]
                out[idx] = (min(255, int(r * 1.22 + 20)), max(0, int(g * 0.96)), max(0, int(b * 0.80)))
        else:
            # Mirror indices 14..16 (accent trim) to high-readability P2 Cyan/Ice.
            out[14] = (24, 92, 114)
            out[15] = (46, 176, 206)
            out[16] = (146, 236, 252)
            for idx in (5, 6, 7):
                r, g, b = out[idx]
                out[idx] = (max(0, int(r * 0.85)), min(255, int(g * 1.04)), min(255, int(b * 1.18 + 14)))
    return out


def load_proof_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    p = ROOT / "assets" / "fonts" / "DW_LedgerUI.ttf"
    if p.is_file():
        try:
            return ImageFont.truetype(str(p), size)
        except Exception:
            pass
    return ImageFont.load_default()


def generate_palette_roster_proof() -> bool:
    if not ROSTER_PATH.is_file():
        return False
    roster = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))
    fighters = roster.get("fighters", [])
    if not fighters:
        return False

    # Load per-build idle cells (lean / balanced / heavy) so all 10 fighters display their real build!
    build_idle_cells = {}
    for b_name in ("lean", "balanced", "heavy"):
        sock_path = SPRITES_DIR / b_name / "sockets.json"
        if not sock_path.is_file():
            continue
        sock = json.loads(sock_path.read_text(encoding="utf-8"))
        idle_clip = sock.get("clips", {}).get("idle")
        if idle_clip:
            strip_path = SPRITES_DIR / b_name / idle_clip["strip_file"]
            if strip_path.is_file():
                fx, fy, fw, fh = idle_clip["frames"][0]["region"]
                with Image.open(strip_path) as st_im:
                    build_idle_cells[b_name] = st_im.convert("RGBA").crop((fx, fy, fx + fw, fy + fh))
    fallback_cell = build_idle_cells.get("balanced") or (next(iter(build_idle_cells.values())) if build_idle_cells else None)

    cols = 5
    rows = (len(fighters) + cols - 1) // cols
    card_w, card_h = 264, 240
    header_h = 56
    pad = 16
    cw = pad + cols * (card_w + pad)
    ch = header_h + pad + rows * (card_h + pad)

    canvas = Image.new("RGBA", (cw, ch), (14, 16, 20, 255))
    draw = ImageDraw.Draw(canvas)
    f_title = load_proof_font(20)
    f_name = load_proof_font(15)
    f_sm = load_proof_font(11)

    draw.rectangle([0, 0, cw, header_h], fill=(10, 11, 15, 255))
    draw.line([(0, header_h), (cw, header_h)], fill=(196, 132, 43, 255), width=2)
    draw.text((20, 18), "DEAD WEIGHT | 10-FIGHTER 17-INDEX LUT PROOF (P1 + P2 CYAN/ICE MIRROR)", fill=(235, 228, 212, 255), font=f_title)

    def colorize(cell_im: Image.Image, lut: List[Tuple[int, int, int]]) -> Image.Image:
        w, h = cell_im.size
        src = cell_im.tobytes()
        dst = bytearray(len(src))
        for i in range(w * h):
            o = i * 4
            a = src[o + 3]
            if a < 128:
                continue
            idx = max(0, min(16, src[o] // 15))
            r, g, b = lut[idx]
            dst[o], dst[o + 1], dst[o + 2], dst[o + 3] = r, g, b, 255
        return Image.frombytes("RGBA", (w, h), bytes(dst))

    for i, f in enumerate(fighters):
        col = i % cols
        row = i // cols
        x0 = pad + col * (card_w + pad)
        y0 = header_h + pad + row * (card_h + pad)
        draw.rectangle([x0, y0, x0 + card_w, y0 + card_h], fill=(22, 25, 31, 255), outline=(56, 62, 74, 255), width=2)
        draw.text((x0 + 10, y0 + 8), f"{i + 1:02d}. {f['display_name']} [{f['body_build'].upper()}]", fill=(232, 185, 107, 255), font=f_name)

        p1_lut = [hex_to_rgb(c) for c in f["palette_17_hex"]]
        p2_lut = make_p2_mirror_lut(p1_lut)
        b_cell = build_idle_cells.get(str(f.get("body_build", "balanced")).lower(), fallback_cell)

        if b_cell is not None:
            p1_sp = colorize(b_cell, p1_lut)
            p2_sp = colorize(b_cell, p2_lut).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            canvas.alpha_composite(p1_sp, (x0 + 4, y0 + 30))
            canvas.alpha_composite(p2_sp, (x0 + 132, y0 + 30))
        draw.text((x0 + 50, y0 + 158), "P1", fill=(224, 109, 74, 255), font=f_sm)
        draw.text((x0 + 184, y0 + 158), "P2", fill=(111, 224, 238, 255), font=f_sm)

        # Draw 17-entry LUT swatch bars for P1 and P2
        sw = 14
        sx0 = x0 + 12
        for si in range(17):
            draw.rectangle([sx0 + si * sw, y0 + 180, sx0 + (si + 1) * sw - 1, y0 + 196], fill=(*p1_lut[si], 255))
            draw.rectangle([sx0 + si * sw, y0 + 202, sx0 + (si + 1) * sw - 1, y0 + 218], fill=(*p2_lut[si], 255))
        draw.text((x0 + 12, y0 + 222), f"ULT: {f['ultimate_id']}", fill=(148, 160, 176, 255), font=f_sm)

    PALETTE_PROOF_PATH.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(PALETTE_PROOF_PATH, format="PNG")
    return True


def verify_import_file(imp: Path, errors: List[str]) -> None:
    if not imp.is_file():
        errors.append(f"[sprite import missing] {imp.relative_to(ROOT).as_posix()}")
        return
    txt = imp.read_text(encoding="utf-8", errors="replace")
    checks = [
        ("compress/mode=0", r"compress/mode\s*=\s*0"),
        ("mipmaps/generate=false", r"mipmaps/generate\s*=\s*false"),
        ("fix_alpha_border=false", r"fix_alpha_border\s*=\s*false"),
    ]
    for label, pat in checks:
        if not re.search(pat, txt):
            errors.append(f"[sprite import guardrail] {imp.relative_to(ROOT).as_posix()} missing {label}")


def main() -> int:
    if not SPRITES_DIR.is_dir():
        print("[verify_sprites] OK: 0 sprites (directory absent in M0)")
        return 0

    pngs = sorted(SPRITES_DIR.rglob("*.png"))
    if not pngs:
        print("[verify_sprites] OK: 0 verified sprites present (M0 bare gate)")
        return 0

    errors: List[str] = []
    for png in pngs:
        rel = png.relative_to(ROOT).as_posix()
        with Image.open(png) as im:
            w, h = im.size
            if w > 2048 or h > 2048:
                errors.append(f"[sprite size] {rel}: {w}x{h} exceeds 2048x2048")
            rgba = im.convert("RGBA")
            # Sample non-transparent pixels for 17-index red channel lock
            bad = 0
            for r, _g, _b, a in rgba.getdata():
                if a > 0 and r not in VALID_RED_VALUES:
                    bad += 1
                    if bad >= 1:
                        break
            if bad:
                errors.append(f"[sprite lut encoding] {rel}: contains non-17-index red value")
        verify_import_file(Path(str(png) + ".import"), errors)

    if errors:
        print(f"[verify_sprites] FAIL ({len(errors)} issue(s)):")
        for e in errors:
            print("  ERROR:", e)
        return 1

    proof_ok = generate_palette_roster_proof()
    proof_msg = f" | proof={PALETTE_PROOF_PATH.relative_to(ROOT).as_posix()}" if proof_ok else ""
    print(f"[verify_sprites] OK: {len(pngs)} verified sprite(s) passed{proof_msg}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
