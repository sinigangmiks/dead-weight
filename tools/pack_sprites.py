#!/usr/bin/env python3
"""
DEAD WEIGHT - Companion Indexed Sprite Outliner, Strip Packer, .import Writer & 4-Box Proof Builder.
Dependencies: Python 3.10+ and Pillow (no NumPy required).
"""

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

PALETTE_COUNT = 17
OUTLINE_INDEX = 1
DEFAULT_CELL_RES = 128
DEFAULT_EXTRUDE = 1
DEFAULT_PADDING = 2
MAX_ATLAS_DIM = 2048
MIN_INDEX_BYTE_TOLERANCE = 3

FALLBACK_PALETTES: Dict[str, List[str]] = {
    "lean": [
        "#000000", "#0A0B0F", "#6E4836", "#9D6B53", "#C79276",
        "#203040", "#304860", "#4A6984", "#1B1D24", "#2B2F3A", "#414756",
        "#3A3D45", "#8B909B", "#D8DCE3", "#1A6E7A", "#2FA4B3", "#6FE0EE",
    ],
    "balanced": [
        "#000000", "#0A0B0F", "#66402B", "#946144", "#BE8967",
        "#1F2227", "#333840", "#4D5561", "#1A1B1E", "#2D3036", "#454A54",
        "#3A3B3D", "#77797C", "#B4B7BC", "#6E1E1B", "#B33A2E", "#E06D4A",
    ],
    "heavy": [
        "#000000", "#0A0B0F", "#7D5540", "#B07C5F", "#D9A889",
        "#23252B", "#3A3E47", "#565B68", "#181A1F", "#282C33", "#3E434D",
        "#2B241E", "#5A493A", "#8A715B", "#7A4D16", "#C4842B", "#EAB95D",
    ],
}

BUILD_SORT_ORDER = {"lean": 0, "balanced": 1, "heavy": 2}
RESAMPLE_NEAREST = getattr(Image, "Resampling", Image).NEAREST


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="DEAD WEIGHT indexed sprite packer & verifier")
    parser.add_argument("--raw", default="tools/raw_renders")
    parser.add_argument("--out", default="assets/sprites/verified")
    parser.add_argument("--catalog", default="tools/asset_catalog")
    parser.add_argument("--roster", default="data/roster.json")
    parser.add_argument("--builds", default="ALL")
    parser.add_argument("--extrude", type=int, default=DEFAULT_EXTRUDE)
    parser.add_argument("--pad", type=int, default=DEFAULT_PADDING)
    parser.add_argument("--max-atlas", type=int, default=MAX_ATLAS_DIM)
    parser.add_argument("--target-rendered-h", type=float, default=192.0)
    parser.add_argument("--outline-8way", action="store_true")
    parser.add_argument("--allow-preview", action="store_true")
    parser.add_argument("--snap-alpha", action="store_true")
    parser.add_argument("--index-tolerance", type=int, default=MIN_INDEX_BYTE_TOLERANCE)
    parser.add_argument("--foot-drift-limit", type=float, default=1.5)
    return parser.parse_args()


def index_to_byte(idx: int) -> int:
    return 0 if idx <= 0 else min(255, idx * 15 + 7)


def find_project_root(start_path: Path) -> Path:
    cur = start_path.resolve()
    for parent in [cur, *cur.parents]:
        if (parent / "project.godot").is_file():
            return parent
    return Path.cwd().resolve()


def to_res_path(file_path: Path, project_root: Path) -> str:
    try:
        return "res://" + file_path.resolve().relative_to(project_root).as_posix()
    except ValueError:
        return "res://" + file_path.as_posix().lstrip("./")


def decode_indexed_frame(img_path: Path, expected_size: Tuple[int, int], tolerance: int, allow_preview: bool, snap_alpha: bool):
    with Image.open(img_path) as im:
        rgba = im.convert("RGBA")
        if rgba.size != expected_size:
            raise ValueError(f"{img_path}: size {rgba.size} != expected cell {expected_size}")
        w, h = rgba.size
        raw = rgba.tobytes()

    total_px = w * h
    indices = bytearray(total_px)
    opaque_count = translucent_count = drifted_count = 0
    for i in range(total_px):
        o = i * 4
        r, a = raw[o], raw[o + 3]
        if 0 < a < 250:
            translucent_count += 1
        if a < 128:
            indices[i] = 0
            continue
        opaque_count += 1
        if allow_preview:
            lum = (r * 3 + raw[o + 1] * 6 + raw[o + 2]) // 10
            indices[i] = max(2, min(16, 2 + (lum * 14) // 255))
            continue
        idx = r // 15
        if idx <= 0:
            drifted_count += 1
            indices[i] = 2
            continue
        if idx >= PALETTE_COUNT:
            idx = PALETTE_COUNT - 1
        if abs(r - index_to_byte(idx)) > tolerance:
            drifted_count += 1
        indices[i] = idx
    return indices, round(translucent_count / max(1, opaque_count + translucent_count), 4), drifted_count, translucent_count


def stamp_outline(indices: bytearray, w: int, h: int, eight_way: bool):
    out = bytearray(indices)
    clipped_fg = 0
    for x in range(w):
        if indices[x] >= 2: clipped_fg += 1
        if indices[(h - 1) * w + x] >= 2: clipped_fg += 1
    for y in range(1, h - 1):
        if indices[y * w] >= 2: clipped_fg += 1
        if indices[y * w + (w - 1)] >= 2: clipped_fg += 1
    offsets = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if eight_way:
        offsets += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
    for y in range(h):
        row = y * w
        for x in range(w):
            if indices[row + x] != 0:
                continue
            for dx, dy in offsets:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and indices[ny * w + nx] >= 2:
                    out[row + x] = OUTLINE_INDEX
                    break
    return out, clipped_fg


def indices_to_indexed_rgba(indices: bytearray) -> bytearray:
    out = bytearray(len(indices) * 4)
    for i, idx in enumerate(indices):
        if idx == 0:
            continue
        v = index_to_byte(idx)
        o = i * 4
        out[o] = out[o + 1] = out[o + 2] = v
        out[o + 3] = 255
    return out


def compute_bbox(indices: bytearray, w: int, h: int):
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        row = y * w
        for x in range(w):
            if indices[row + x] != 0:
                if x < min_x: min_x = x
                if x > max_x: max_x = x
                if y < min_y: min_y = y
                if y > max_y: max_y = y
    return None if max_x < min_x else (min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)


def union_bbox(a, b):
    if a is None: return b
    if b is None: return a
    x1, y1 = min(a[0], b[0]), min(a[1], b[1])
    x2, y2 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
    return (x1, y1, x2 - x1, y2 - y1)


def compute_stance_width_bottom_25pct(indices: bytearray, w: int, h: int, core_rect):
    _, cy, _, ch = core_rect
    y_start = max(0, cy + int(math.floor(ch * 0.75)))
    y_end = min(h, cy + ch)
    min_x, max_x = w, -1
    for y in range(y_start, y_end):
        row = y * w
        for x in range(w):
            if indices[row + x] != 0:
                if x < min_x: min_x = x
                if x > max_x: max_x = x
    return (max_x - min_x + 1) if max_x >= min_x else 0


def blit_with_extrusion(atlas: bytearray, atlas_w: int, frame_rgba: bytearray, fw: int, fh: int, dst_x: int, dst_y: int, extrude: int):
    for y in range(fh):
        s = y * fw * 4
        d = ((dst_y + y) * atlas_w + dst_x) * 4
        atlas[d : d + fw * 4] = frame_rgba[s : s + fw * 4]
    if extrude <= 0:
        return
    top_row = frame_rgba[0 : fw * 4]
    bot_row = frame_rgba[(fh - 1) * fw * 4 : fh * fw * 4]
    for e in range(1, extrude + 1):
        t_dst = ((dst_y - e) * atlas_w + dst_x) * 4
        b_dst = ((dst_y + fh - 1 + e) * atlas_w + dst_x) * 4
        atlas[t_dst : t_dst + fw * 4] = top_row
        atlas[b_dst : b_dst + fw * 4] = bot_row
    for y in range(-extrude, fh + extrude):
        sy = min(fh - 1, max(0, y))
        l_px = frame_rgba[sy * fw * 4 : sy * fw * 4 + 4]
        r_px = frame_rgba[(sy * fw + fw - 1) * 4 : (sy * fw + fw - 1) * 4 + 4]
        for e in range(1, extrude + 1):
            l_dst = ((dst_y + y) * atlas_w + (dst_x - e)) * 4
            r_dst = ((dst_y + y) * atlas_w + (dst_x + fw - 1 + e)) * 4
            atlas[l_dst : l_dst + 4] = l_px
            atlas[r_dst : r_dst + 4] = r_px


def write_godot_import(png_path: Path, project_root: Path) -> Path:
    res_src = to_res_path(png_path, project_root)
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
    imp = Path(str(png_path) + ".import")
    imp.write_text(txt, encoding="utf-8", newline="\n")
    return imp


def hex_to_rgb(hex_str: str):
    h = hex_str.strip().lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)) if len(h) >= 6 else (255, 0, 255)


def load_proof_palettes(roster_path: Path):
    palettes = {k: [hex_to_rgb(c) for c in v] for k, v in FALLBACK_PALETTES.items()}
    if roster_path.is_file():
        try:
            seen = set()
            for f in json.loads(roster_path.read_text(encoding="utf-8")).get("fighters", []):
                b = str(f.get("body_build", "")).lower()
                hl = f.get("palette_17_hex", [])
                if b and b not in seen and len(hl) == PALETTE_COUNT:
                    palettes[b] = [hex_to_rgb(c) for c in hl]
                    seen.add(b)
        except Exception:
            pass
    return palettes


def colorize_indices_preview(indices: bytearray, w: int, h: int, lut):
    buf = bytearray(w * h * 4)
    for i, idx in enumerate(indices):
        if idx == 0:
            continue
        r, g, b = lut[min(PALETTE_COUNT - 1, idx)]
        o = i * 4
        buf[o], buf[o + 1], buf[o + 2], buf[o + 3] = r, g, b, 255
    return Image.frombytes("RGBA", (w, h), bytes(buf))


def load_proof_font(size: int):
    for p in [Path("assets/fonts/DW_LedgerUI.ttf"), Path("C:/Windows/Fonts/consola.ttf")]:
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size)
            except Exception:
                pass
    return ImageFont.load_default()


def generate_lineup_proof(proof_items: List[dict], roster_path: Path, out_path: Path):
    if not proof_items:
        return
    palettes = load_proof_palettes(roster_path)
    font_title, font_sm = load_proof_font(15), load_proof_font(11)
    panel_w, header_h, floor_y, footer_h = 340, 46, 330, 128
    canvas_w, canvas_h = max(panel_w * len(proof_items) + 40, 520), floor_y + footer_h
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (20, 22, 27, 255))
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.rectangle([0, 0, canvas_w, header_h], fill=(12, 14, 18, 255))
    draw.text((20, 14), "DEAD WEIGHT | 4-BOX SPRITE LINEUP PROOF (2x INTEGER)", fill=(235, 228, 212, 255), font=font_title)
    draw.line([(0, floor_y), (canvas_w, floor_y)], fill=(232, 185, 107, 255), width=2)

    for idx, item in enumerate(proof_items):
        rep = item["report"]
        build = rep["actor_id"]
        cw, ch = item["cell_size"]
        scale = float(rep["scale_factor"])
        panel_cx = 20 + idx * panel_w + panel_w // 2
        lut = palettes.get(build, palettes["balanced"])
        sprite_2x = colorize_indices_preview(item["idle_indices"], cw, ch, lut).resize(
            (int(round(cw * scale)), int(round(ch * scale))), resample=RESAMPLE_NEAREST
        )
        cell_left = int(round(panel_cx - rep["foot_anchor_x"] * scale))
        cell_top = int(round(floor_y - rep["foot_anchor_y"] * scale))
        canvas.alpha_composite(sprite_2x, (cell_left, cell_top))
        bx, by, bw, bh = rep["core_body_rect"]
        draw.rectangle([cell_left + bx * scale, cell_top + by * scale, cell_left + (bx + bw) * scale, cell_top + (by + bh) * scale], outline=(245, 158, 11, 240), width=2)
        lx, ly = 20 + idx * panel_w + 18, floor_y + 20
        draw.text((lx, ly), f"BUILD: {build.upper()} | CORE {bw}x{bh} -> {rep['rendered_h']:.0f}px", fill=(232, 185, 107, 255), font=font_sm)
        draw.text((lx, ly + 18), f"STANCE25: {rep['stance_width_bottom_25pct']}px | DRIFT: {rep['max_clip_foot_drift_px']:.2f}px", fill=(203, 213, 225, 255), font=font_sm)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG")


def discover_builds(raw_root: Path, filter_arg: str):
    all_dirs = sorted(
        [
            d for d in raw_root.iterdir()
            if d.is_dir() and not d.name.startswith("_")
            and any(c.is_dir() and (c / "sockets.json").is_file() for c in d.iterdir())
        ],
        key=lambda d: (BUILD_SORT_ORDER.get(d.name.lower(), 99), d.name.lower()),
    )
    if filter_arg.strip().upper() == "ALL":
        return all_dirs
    wanted = {b.strip().lower() for b in filter_arg.split(",") if b.strip()}
    return [d for d in all_dirs if d.name.lower() in wanted]


def pack_build(build_dir: Path, args: argparse.Namespace, project_root: Path):
    build_id = build_dir.name.lower()
    clip_dirs = sorted([d for d in build_dir.iterdir() if d.is_dir() and (d / "sockets.json").is_file()])
    if not clip_dirs:
        raise RuntimeError(f"No clip folders with sockets.json found under {build_dir}")
    out_build_dir = Path(args.out) / build_id
    out_build_dir.mkdir(parents=True, exist_ok=True)

    cell_size, expected_floor_py, target_core_h = (DEFAULT_CELL_RES, DEFAULT_CELL_RES), 112, 96.0
    max_foot_drift = max_glow_ratio = 0.0
    total_clipped_edge_px = total_drifted_bytes = max_strip_dim = 0
    full_clip_union = None
    clips_meta, clip_idle_cache = {}, {}

    for clip_dir in clip_dirs:
        src_manifest = json.loads((clip_dir / "sockets.json").read_text(encoding="utf-8"))
        clip_name = str(src_manifest.get("clip", clip_dir.name))
        if str(src_manifest.get("mode", "indexed")) != "indexed" and not args.allow_preview:
            raise RuntimeError(f"{clip_dir}: mode != indexed")
        cw, ch = int(src_manifest["cell_size"][0]), int(src_manifest["cell_size"][1])
        cell_size = (cw, ch)
        expected_floor_py = int(src_manifest.get("expected_floor_py", ch - 16))
        target_core_h = float(src_manifest.get("target_core_height_px", 96.0))
        max_foot_drift = max(max_foot_drift, float(src_manifest.get("max_foot_drift_px", 0.0)))
        packed_frames = []
        for f_meta in src_manifest.get("frames", []):
            raw_indices, glow_ratio, drifted_px, _ = decode_indexed_frame(clip_dir / f_meta["file"], (cw, ch), args.index_tolerance, args.allow_preview, args.snap_alpha)
            max_glow_ratio = max(max_glow_ratio, glow_ratio)
            total_drifted_bytes += drifted_px
            stamped, clipped_px = stamp_outline(raw_indices, cw, ch, args.outline_8way)
            total_clipped_edge_px += clipped_px
            full_clip_union = union_bbox(full_clip_union, compute_bbox(stamped, cw, ch))
            packed_frames.append((stamped, f_meta))

        step_x, step_y = cw + 2 * args.extrude + args.pad, ch + 2 * args.extrude + args.pad
        n_frames = len(packed_frames)
        cols = min(n_frames, max(1, (args.max_atlas - args.pad) // step_x))
        rows = int(math.ceil(n_frames / float(cols)))
        strip_w, strip_h = args.pad + cols * step_x, args.pad + rows * step_y
        if strip_w > args.max_atlas or strip_h > args.max_atlas:
            raise RuntimeError(f"{build_id}/{clip_name}: atlas {strip_w}x{strip_h} exceeds {args.max_atlas}")
        max_strip_dim = max(max_strip_dim, strip_w, strip_h)

        atlas_rgba = bytearray(strip_w * strip_h * 4)
        out_frames_meta = []
        for fi, (stamped, f_meta) in enumerate(packed_frames):
            fx = args.pad + args.extrude + (fi % cols) * step_x
            fy = args.pad + args.extrude + (fi // cols) * step_y
            blit_with_extrusion(atlas_rgba, strip_w, indices_to_indexed_rgba(stamped), cw, ch, fx, fy, args.extrude)
            out_frames_meta.append({"index": fi, "source_frame": f_meta.get("source_frame", fi), "region": [fx, fy, cw, ch], "sockets": f_meta.get("sockets", {})})

        strip_filename = f"{build_id}_{clip_name}_strip.png"
        strip_path = out_build_dir / strip_filename
        Image.frombytes("RGBA", (strip_w, strip_h), bytes(atlas_rgba)).save(strip_path, format="PNG")
        write_godot_import(strip_path, project_root)
        clips_meta[clip_name] = {"strip_file": strip_filename, "strip_size": [strip_w, strip_h], "frame_count": n_frames, "cols": cols, "rows": rows, "step_x": step_x, "step_y": step_y, "frames": out_frames_meta}
        clip_idle_cache[clip_name] = (packed_frames[0][0], packed_frames[0][1].get("sockets", {}))

    if total_drifted_bytes > 0 and not args.allow_preview:
        raise RuntimeError(f"{build_id}: {total_drifted_bytes} pixels off 17-index grid")

    (out_build_dir / "sockets.json").write_text(json.dumps({
        "build": build_id, "cell_size": [cell_size[0], cell_size[1]], "padding": args.pad, "extrude": args.extrude,
        "palette_count": PALETTE_COUNT, "outline_index": OUTLINE_INDEX, "expected_floor_py": expected_floor_py,
        "target_core_height_px": target_core_h, "max_foot_drift_px": round(max_foot_drift, 2), "clips": clips_meta,
    }, indent=2), encoding="utf-8")

    idle_name = "idle" if "idle" in clip_idle_cache else sorted(clip_idle_cache.keys())[0]
    idle_indices, idle_sockets = clip_idle_cache[idle_name]
    core_rect = compute_bbox(idle_indices, cell_size[0], cell_size[1])
    if full_clip_union is None:
        full_clip_union = core_rect
    foot_meta = idle_sockets.get("foot_anchor", {})
    foot_anchor_x = float(foot_meta.get("sub_x", core_rect[0] + core_rect[2] * 0.5))
    foot_anchor_y = float(foot_meta.get("sub_y", expected_floor_py))
    stance_25 = compute_stance_width_bottom_25pct(idle_indices, cell_size[0], cell_size[1], core_rect)
    scale_factor = round(args.target_rendered_h / max(1.0, target_core_h), 4)
    report = {
        "actor_id": build_id, "tier": "fighter_base", "core_body_rect": list(core_rect),
        "foot_anchor_x": round(foot_anchor_x, 2), "foot_anchor_y": round(foot_anchor_y, 2),
        "max_clip_foot_drift_px": round(max_foot_drift, 2), "stance_width_bottom_25pct": stance_25,
        "weapon_reach_x": max(0, (full_clip_union[0] + full_clip_union[2]) - (core_rect[0] + core_rect[2])),
        "full_clip_rect": list(full_clip_union), "glow_ratio": max_glow_ratio,
        "scale_factor": scale_factor, "rendered_h": round(core_rect[3] * scale_factor, 2),
        "overhead_y_offset": round(-((foot_anchor_y - core_rect[1]) * scale_factor + 14.0), 1),
        "base_ring_r": round(max(12.0, stance_25 * 0.5 * scale_factor), 2),
        "cell_size": [cell_size[0], cell_size[1]], "clips_packed": len(clips_meta),
        "max_strip_dim": max_strip_dim, "clipped_edge_pixels": total_clipped_edge_px,
    }
    return report, {"report": report, "cell_size": cell_size, "idle_indices": idle_indices, "idle_sockets": idle_sockets}


def main() -> int:
    args = parse_args()
    raw_root = Path(args.raw)
    if not raw_root.is_dir():
        print(f"[ERROR] Raw renders directory not found: {raw_root}", file=sys.stderr)
        return 1
    build_dirs = discover_builds(raw_root, args.builds)
    if not build_dirs:
        print(f"[ERROR] No build dirs under {raw_root}", file=sys.stderr)
        return 1
    project_root = find_project_root(Path(args.out))
    catalog_dir = Path(args.catalog)
    if "assets" in [p.lower() for p in catalog_dir.resolve().parts]:
        print("[ERROR] --catalog must stay outside assets/", file=sys.stderr)
        return 1
    catalog_dir.mkdir(parents=True, exist_ok=True)
    reports, proof_items = [], []
    for b_dir in build_dirs:
        rep, pl = pack_build(b_dir, args, project_root)
        reports.append(rep)
        proof_items.append(pl)
    (catalog_dir / "bounds_report.json").write_text(json.dumps({"schema_version": 1, "generated_by": "tools/pack_sprites.py", "actors": reports}, indent=2), encoding="utf-8")
    generate_lineup_proof(proof_items, Path(args.roster), catalog_dir / "lineup_proof.png")
    print(f"[DW-PACK] Packed {len(reports)} build(s) cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
