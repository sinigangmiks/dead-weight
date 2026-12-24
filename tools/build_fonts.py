#!/usr/bin/env python3
"""
DEAD WEIGHT - Bespoke TrueType (.ttf) Font Generator & Specimen Proof Builder.

Compiles 3 original geometric/pixel-grid TTF fonts using fontTools:
  1. assets/fonts/DW_IronStencil.ttf   (Heavy compressed industrial stencil display >= 22px)
  2. assets/fonts/DW_ImpactPixel.ttf   (Aggressive italicized block-pixel combat callouts)
  3. assets/fonts/DW_LedgerUI.ttf      (Clean squared tactical geometric UI >= 14px)

Also renders:
  tools/asset_catalog/font_specimen_proof.png

Dependencies: Python 3.10+, fontTools, Pillow.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from PIL import Image, ImageDraw, ImageFont

# Crisp 5x7 pixel-grid master bitmap for A-Z, 0-9, and core UI punctuation.
GLYPHS_5X7: Dict[str, List[str]] = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "B": ["11110","10001","10001","11110","10001","10001","11110"],
    "C": ["01111","10000","10000","10000","10000","10000","01111"],
    "D": ["11110","10001","10001","10001","10001","10001","11110"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","10000"],
    "G": ["01111","10000","10000","10111","10001","10001","01111"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["11111","00100","00100","00100","00100","00100","11111"],
    "J": ["00111","00010","00010","00010","10010","10010","01100"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "M": ["10001","11011","10101","10101","10001","10001","10001"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","10000"],
    "Q": ["01110","10001","10001","10001","10101","10010","01101"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "U": ["10001","10001","10001","10001","10001","10001","01110"],
    "V": ["10001","10001","10001","10001","10001","01010","00100"],
    "W": ["10001","10001","10001","10101","10101","11011","10001"],
    "X": ["10001","10001","01010","00100","01010","10001","10001"],
    "Y": ["10001","10001","01010","00100","00100","00100","00100"],
    "Z": ["11111","00001","00010","00100","01000","10000","11111"],
    "0": ["01110","10011","10101","10101","11001","10001","01110"],
    "1": ["00100","01100","00100","00100","00100","00100","01110"],
    "2": ["01110","10001","00001","00110","01000","10000","11111"],
    "3": ["11110","00001","00001","01110","00001","00001","11110"],
    "4": ["00010","00110","01010","10010","11111","00010","00010"],
    "5": ["11111","10000","11110","00001","00001","10001","01110"],
    "6": ["01110","10000","11110","10001","10001","10001","01110"],
    "7": ["11111","00001","00010","00100","01000","01000","01000"],
    "8": ["01110","10001","10001","01110","10001","10001","01110"],
    "9": ["01110","10001","10001","01111","00001","00001","01110"],
    "!": ["00100","00100","00100","00100","00100","00000","00100"],
    "?": ["01110","10001","00001","00110","00100","00000","00100"],
    ".": ["00000","00000","00000","00000","00000","01100","01100"],
    ",": ["00000","00000","00000","00000","00110","00100","01000"],
    ":": ["00000","00100","00100","00000","00100","00100","00000"],
    "-": ["00000","00000","00000","11111","00000","00000","00000"],
    "_": ["00000","00000","00000","00000","00000","00000","11111"],
    "/": ["00001","00010","00010","00100","01000","01000","10000"],
    "+": ["00000","00100","00100","11111","00100","00100","00000"],
    "%": ["11001","11010","00010","00100","01000","01011","10011"],
    "[": ["01110","01000","01000","01000","01000","01000","01110"],
    "]": ["01110","00010","00010","00010","00010","00010","01110"],
    "(": ["00010","00100","01000","01000","01000","00100","00010"],
    ")": ["01000","00100","00010","00010","00010","00100","01000"],
    "|": ["00100","00100","00100","00100","00100","00100","00100"],
    "'": ["00100","00100","00000","00000","00000","00000","00000"],
    '"': ["01010","01010","00000","00000","00000","00000","00000"],
    "#": ["01010","11111","01010","01010","11111","01010","00000"],
    "&": ["01100","10010","10100","01000","10101","10010","01101"],
    "<": ["00010","00100","01000","10000","01000","00100","00010"],
    ">": ["01000","00100","00010","00001","00010","00100","01000"],
}


def draw_grid_glyph(
    rows: List[str],
    px_w: int,
    px_h: int,
    italic_slant: float = 0.0,
    stencil_gap: bool = False,
    lsb: int = 60,
):
    pen = TTGlyphPen(None)
    nrows = len(rows)
    for r_idx, row in enumerate(rows):
        y_bot = (nrows - 1 - r_idx) * px_h
        y_top = y_bot + px_h
        if stencil_gap and r_idx == 3:
            # Subtle horizontal metal bridge gap for IronStencil display look
            y_top = y_bot + int(px_h * 0.62)
        for c_idx, ch in enumerate(row):
            if ch != "1":
                continue
            x0 = lsb + c_idx * px_w
            x1 = x0 + px_w
            sx0_b = int(round(x0 + y_bot * italic_slant))
            sx1_b = int(round(x1 + y_bot * italic_slant))
            sx0_t = int(round(x0 + y_top * italic_slant))
            sx1_t = int(round(x1 + y_top * italic_slant))
            pen.moveTo((sx0_b, y_bot))
            pen.lineTo((sx1_b, y_bot))
            pen.lineTo((sx1_t, y_top))
            pen.lineTo((sx0_t, y_top))
            pen.closePath()
    return pen.glyph()


def build_ttf(
    out_path: Path,
    family_name: str,
    px_w: int,
    px_h: int,
    advance_pad: int,
    italic_slant: float = 0.0,
    stencil_gap: bool = False,
) -> dict:
    upm = 1024
    lsb = 56
    glyph_order = [".notdef", "space"]
    cmap: Dict[int, str] = {0x20: "space"}
    glyf = {
        ".notdef": draw_grid_glyph(["11111","10001","10001","10001","10001","10001","11111"], px_w, px_h, 0.0, False, lsb),
        "space": TTGlyphPen(None).glyph(),
    }
    adv = lsb + 5 * px_w + advance_pad
    metrics = {".notdef": (adv, lsb), "space": (int(adv * 0.62), 0)}

    for ch, rows in GLYPHS_5X7.items():
        gname = f"uni{ord(ch):04X}"
        glyph_order.append(gname)
        cmap[ord(ch)] = gname
        if "A" <= ch <= "Z":
            cmap[ord(ch.lower())] = gname  # Clean small-caps mapping (zero tofu on lowercase)
        glyf[gname] = draw_grid_glyph(rows, px_w, px_h, italic_slant, stencil_gap, lsb)
        metrics[gname] = (adv, lsb)

    ascent = 7 * px_h + 120
    descent = -160

    fb = FontBuilder(upm, isTTF=True)
    fb.setupGlyphOrder(glyph_order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyf)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ascent, descent=descent)
    fb.setupNameTable({
        "familyName": family_name,
        "styleName": "Italic" if italic_slant > 0 else "Regular",
        "uniqueFontIdentifier": f"DEADWEIGHT-{family_name}-1.0",
        "fullName": family_name,
        "version": "Version 1.000",
        "psName": family_name.replace(" ", ""),
    })
    fb.setupOS2(
        sTypoAscender=ascent,
        sTypoDescender=descent,
        usWinAscent=ascent,
        usWinDescent=abs(descent),
    )
    fb.setupPost()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fb.save(str(out_path))

    raw = out_path.read_bytes()
    return {
        "file": out_path.as_posix(),
        "family": family_name,
        "bytes": len(raw),
        "md5": hashlib.md5(raw).hexdigest(),
        "glyph_count": len(glyph_order),
        "license": "Original DEAD WEIGHT Font (Project Owned)",
    }


def render_specimen_proof(font_paths: Dict[str, Path], out_png: Path) -> None:
    w, h = 1120, 560
    img = Image.new("RGBA", (w, h), (18, 20, 25, 255))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rectangle([0, 0, w, 48], fill=(11, 13, 17, 255))
    f_stencil_32 = ImageFont.truetype(str(font_paths["stencil"]), 32)
    f_impact_28 = ImageFont.truetype(str(font_paths["impact"]), 28)
    f_ui_22 = ImageFont.truetype(str(font_paths["ui"]), 22)
    f_ui_16 = ImageFont.truetype(str(font_paths["ui"]), 16)
    f_ui_14 = ImageFont.truetype(str(font_paths["ui"]), 14)

    draw.text((20, 12), "DEAD WEIGHT  |  CUSTOM FONT SPECIMEN PROOF", fill=(235, 228, 212, 255), font=f_ui_16)

    y = 70
    samples = [
        ("DW_IronStencil.ttf (32px Display)", "DEAD WEIGHT // BALEN-ABU DIESEL YARD", f_stencil_32, (232, 185, 107, 255)),
        ("DW_ImpactPixel.ttf (28px Callouts)", "KO!  COUNTER!  GUARD BREAK!  WALL SPLAT!", f_impact_28, (224, 93, 68, 255)),
        ("DW_LedgerUI.ttf (22px Headers)", "DATU VS BRAGA  |  ROUND 2  |  99", f_ui_22, (242, 240, 232, 255)),
        ("DW_LedgerUI.ttf (16px Body)", "NEIAN_DATU LV.8  |  DAILY XP: 420 / 600  |  18MS 2F", f_ui_16, (203, 213, 225, 255)),
        ("DW_LedgerUI.ttf (14px Min Floor)", "CONCRETE KNUCKLES: +12% GUARD DMG / -6% MOVE SPEED  [185 / 200]", f_ui_14, (148, 163, 184, 255)),
    ]
    for label, text, fnt, col in samples:
        draw.rectangle([20, y, w - 20, y + 80], fill=(26, 29, 36, 255), outline=(52, 58, 69, 255), width=1)
        draw.text((34, y + 8), label, fill=(148, 163, 184, 255), font=f_ui_14)
        draw.text((34, y + 34), text, fill=col, font=fnt)
        y += 92

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")


def main() -> int:
    p = argparse.ArgumentParser(description="DEAD WEIGHT custom TTF font generator")
    p.add_argument("--out", default="assets/fonts")
    p.add_argument("--catalog", default="tools/asset_catalog")
    p.add_argument("--journal", default="tools/journals/font_journal.json")
    args = p.parse_args()

    out_dir = Path(args.out)
    catalog_dir = Path(args.catalog)
    if "assets" in [x.lower() for x in catalog_dir.resolve().parts]:
        print("[ERROR] --catalog must stay outside assets/", file=sys.stderr)
        return 1

    f_stencil = out_dir / "DW_IronStencil.ttf"
    f_impact = out_dir / "DW_ImpactPixel.ttf"
    f_ui = out_dir / "DW_LedgerUI.ttf"

    entries = [
        build_ttf(f_stencil, "DW IronStencil", px_w=108, px_h=124, advance_pad=90, italic_slant=0.0, stencil_gap=True),
        build_ttf(f_impact, "DW ImpactPixel", px_w=120, px_h=120, advance_pad=110, italic_slant=0.22, stencil_gap=False),
        build_ttf(f_ui, "DW LedgerUI", px_w=104, px_h=112, advance_pad=120, italic_slant=0.0, stencil_gap=False),
    ]

    journal_path = Path(args.journal)
    journal_path.parent.mkdir(parents=True, exist_ok=True)
    journal_path.write_text(json.dumps({
        "schema_version": 1,
        "generated_by": "tools/build_fonts.py",
        "fonts": entries,
    }, indent=2), encoding="utf-8")

    proof_png = catalog_dir / "font_specimen_proof.png"
    render_specimen_proof({"stencil": f_stencil, "impact": f_impact, "ui": f_ui}, proof_png)
    print(f"[DW-FONTS] Built 3 custom TTFs -> {out_dir} | {proof_png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
