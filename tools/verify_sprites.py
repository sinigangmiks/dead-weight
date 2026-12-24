#!/usr/bin/env python3
"""
DEAD WEIGHT - 17-Index Sprite Strip & LUT Verifier.

Checks every PNG under assets/sprites/verified/ (if present):
  - Dimensions <= 2048x2048
  - Non-transparent pixels encode red-channel texel centers i * 15 + 7 (i in 1..16)
  - Companion .import file enforces compress/mode=0, mipmaps/generate=false, fix_alpha_border=false

In M0 there are 0 verified sprites yet; passes cleanly with count=0.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import List

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SPRITES_DIR = ROOT / "assets" / "sprites" / "verified"
VALID_RED_VALUES = {0} | {i * 15 + 7 for i in range(1, 17)}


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

    print(f"[verify_sprites] OK: {len(pngs)} verified sprite(s) passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
