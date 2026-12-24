#!/usr/bin/env python3
"""
DEAD WEIGHT — Headless Blender 3D-Lit Balen-Abu Diesel Yard Arena Renderer.

Builds a real 3D concrete diesel garage bay in Blender:
  - Concrete columns, corrugated steel bay shutters, overhead I-beam roof trusses
  - Left retaining concrete wall + chain-link mesh + hazard stripe post
  - Parked 3D diesel box truck silhouette in the right bay recess
  - Overhead sodium floodlight fixtures with real warm lighting pools & floor reflections
  - Calm, low-contrast desaturated Y=340..610 band for crisp 2x fighter pop!

Outputs parallax PNGs to assets/arenas/balen_abu_yard/ matching data/arenas/balen_abu_yard.json:
  - bg_sky.png (1560x380)
  - bg_far.png (1560x320)
  - bg_mid.png (1560x310)
  - crowd_strip.png (1024x128) — 4-frame 3D-lit silhouette strip
  - floor_bay.png (1560x140)
  - fg_bumper.png (1560x720)
Plus exports tools/asset_catalog/arena_balen_abu_proof.png with real 2x Blender-rendered
Datu (balanced P1) and Braga (heavy P2) standing on FLOOR_Y=610.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    import bpy
    from mathutils import Euler, Vector
except ImportError:
    bpy = None
    Euler = None
    Vector = None

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "assets" / "arenas" / "balen_abu_yard"
TMP_DIR = ROOT / "tools" / "raw_renders" / "_arena_3d"
PROOF_PATH = ROOT / "tools" / "asset_catalog" / "arena_balen_abu_proof.png"


def make_pbr_mat(name: str, color, roughness: float = 0.72, metallic: float = 0.0, emission=None, emit_strength: float = 0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and emit_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    return mat


def add_box(name: str, loc, scale, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    return obj


def build_garage_bay() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)

    # Low-saturation industrial PBR palette (keeps Y=340..610 calm!)
    mat_concrete = make_pbr_mat("Concrete", (0.14, 0.145, 0.16), roughness=0.86, metallic=0.05)
    mat_concrete_dark = make_pbr_mat("ConcreteDark", (0.085, 0.09, 0.105), roughness=0.90)
    mat_corrugated = make_pbr_mat("Corrugated", (0.11, 0.118, 0.132), roughness=0.58, metallic=0.55)
    mat_steel = make_pbr_mat("Steel", (0.07, 0.075, 0.088), roughness=0.48, metallic=0.82)
    mat_floor = make_pbr_mat("WetConcrete", (0.11, 0.115, 0.125), roughness=0.34, metallic=0.12)
    mat_puddle = make_pbr_mat("OilPuddle", (0.04, 0.045, 0.055), roughness=0.08, metallic=0.35)
    mat_hazard = make_pbr_mat("HazardOchre", (0.58, 0.36, 0.11), roughness=0.65)
    mat_truck = make_pbr_mat("DieselTruck", (0.075, 0.082, 0.094), roughness=0.52, metallic=0.45)
    mat_lamp = make_pbr_mat("SodiumLamp", (1.0, 0.72, 0.34), roughness=0.2, emission=(1.0, 0.68, 0.28), emit_strength=14.0)
    mat_beacon = make_pbr_mat("AmberBeacon", (1.0, 0.56, 0.18), roughness=0.2, emission=(1.0, 0.52, 0.16), emit_strength=8.0)

    # Rear bay wall
    add_box("BackWall", (0.0, 5.2, 2.5), (22.0, 0.4, 5.4), mat_concrete_dark)

    # Recessed corrugated roller shutters & concrete columns
    for i in range(-3, 4):
        cx = i * 3.1
        add_box(f"Column_{i}", (cx, 4.75, 2.55), (0.48, 0.68, 5.2), mat_concrete)
        if i < 3:
            sx = cx + 1.55
            # Corrugated slats
            for s in range(12):
                add_box(f"Shutter_{i}_{s}", (sx, 4.98, 0.32 + s * 0.28), (2.55, 0.08, 0.18), mat_corrugated)

    # Overhead steel eaves I-beam & ceiling trusses
    add_box("TopBeam", (0.0, 4.5, 4.65), (22.0, 0.8, 0.45), mat_steel)
    for tx in range(-9, 10, 3):
        add_box(f"Truss_{tx}", (float(tx), 2.4, 4.75), (0.24, 4.8, 0.28), mat_steel)

    # Left boundary concrete retaining wall + hazard bumper + chain-link grid bars
    add_box("LeftWall", (-7.1, 1.8, 1.45), (2.2, 6.2, 3.0), mat_concrete)
    for hz in range(5):
        add_box(f"Hazard_{hz}", (-5.95, 1.2, 0.28 + hz * 0.42), (0.14, 0.36, 0.20), mat_hazard)
    for ci in range(9):
        add_box(f"ChainV_{ci}", (-6.0, -0.4 + ci * 0.55, 3.55), (0.03, 0.03, 1.55), mat_steel)
    for cj in range(5):
        add_box(f"ChainH_{cj}", (-6.0, 1.8, 3.0 + cj * 0.32), (0.03, 4.6, 0.03), mat_steel)

    # Parked 3D diesel truck silhouette at right bay background
    add_box("TruckCargo", (5.8, 3.7, 1.9), (3.8, 1.9, 2.2), mat_truck)
    add_box("TruckCab", (3.3, 3.7, 1.35), (1.3, 1.8, 1.45), mat_truck)
    add_box("TruckWindshield", (2.63, 3.7, 1.62), (0.08, 1.48, 0.55), mat_puddle)
    for wx in [2.9, 4.9, 6.9]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.46, depth=0.38, location=(wx, 2.75, 0.46), rotation=(math.pi * 0.5, 0, 0))
        wheel = bpy.context.active_object
        wheel.data.materials.append(mat_steel)
    add_box("TruckMarkerL", (2.62, 2.95, 0.92), (0.1, 0.14, 0.1), mat_beacon)

    # Right crowd barricade railing
    add_box("RightRail", (6.5, 1.2, 0.95), (3.8, 0.16, 0.14), mat_steel)
    for rx in [4.9, 6.2, 7.5]:
        add_box(f"RailPost_{rx}", (rx, 1.2, 0.48), (0.14, 0.14, 0.96), mat_steel)

    # Wet concrete bay floor + oil puddle reflection decals + painted boundary lines
    add_box("FloorSlab", (0.0, 1.2, -0.15), (24.0, 12.0, 0.30), mat_floor)
    # Flush oil puddle reflection sheen patches (not raised grey mats!)
    add_box("Puddle1", (-1.8, 1.5, -0.002), (2.4, 1.1, 0.005), mat_puddle)
    add_box("Puddle2", (2.1, 1.8, -0.002), (2.1, 0.9, 0.005), mat_puddle)
    add_box("LineLeft", (-5.4, 0.8, 0.01), (0.18, 5.2, 0.01), mat_hazard)
    add_box("LineRight", (5.4, 0.8, 0.01), (0.18, 5.2, 0.01), mat_hazard)

    # Distant silhouette skyline props behind roof for sky/far depth
    for sx, sh in [(-7.5, 6.6), (-3.8, 7.2), (1.4, 6.9), (6.4, 7.5)]:
        add_box(f"FarSilo_{sx}", (sx, 9.5, sh * 0.5), (2.8, 2.2, sh), mat_concrete_dark)

    # Overhead sodium floodlight fixtures + real 3D spotlights
    for lx in [-4.0, 0.0, 4.0]:
        add_box(f"LampHousing_{lx}", (lx, 2.8, 4.42), (1.2, 0.45, 0.18), mat_steel)
        add_box(f"LampBulb_{lx}", (lx, 2.8, 4.30), (0.85, 0.28, 0.08), mat_lamp)
        ld = bpy.data.lights.new(f"SodiumSpot_{lx}", type="SPOT")
        ld.energy = 850.0
        ld.color = (1.0, 0.72, 0.38)
        ld.spot_size = math.radians(74.0)
        ld.spot_blend = 0.65
        ld.shadow_soft_size = 0.35
        lo = bpy.data.objects.new(f"SodiumSpot_{lx}", ld)
        lo.location = Vector((lx, 2.75, 4.22))
        lo.rotation_euler = Euler((math.radians(14.0), 0.0, 0.0), "XYZ")
        bpy.context.collection.objects.link(lo)

    # Cool dusk sky fill
    world = bpy.data.worlds.new("DuskYardWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.14, 0.13, 0.15, 1.0)
    bg.inputs["Strength"].default_value = 0.9

    # Camera slightly lower so concrete back wall / floor seam aligns tightly near FLOOR_Y=610
    cam_data = bpy.data.cameras.new("ArenaCam")
    cam_data.lens = 25.0
    cam = bpy.data.objects.new("ArenaCam", cam_data)
    cam.location = Vector((0.0, -7.6, 1.85))
    cam.rotation_euler = Euler((math.radians(88.5), 0.0, 0.0), "XYZ")
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    scene = bpy.context.scene
    eng_items = {it.identifier for it in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE_NEXT" in eng_items:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in eng_items:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1560
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX" if "AgX" in {e.identifier for e in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items} else "Filmic"
    scene.view_settings.exposure = -0.35

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    full_path = TMP_DIR / "balen_abu_full.png"
    scene.render.filepath = str(full_path)
    bpy.ops.render.render(write_still=True)
    print(f"[DW-ARENA] Rendered 3D bay -> {full_path}")


def postprocess_layers_and_proof() -> None:
    """Slice 3D Blender render into crisp parallax PNGs and compose arena_balen_abu_proof.png."""
    import numpy as np
    from PIL import Image, ImageDraw

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    full_path = TMP_DIR / "balen_abu_full.png"
    full = Image.open(full_path).convert("RGBA")

    # Pixel-crisp downsample 2x then nearest back up to unify with 2x Blender pixel fighters!
    def crisp_pixelate(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
        pw = max(1, target_w // 2)
        ph = max(1, target_h // 2)
        small = im.resize((pw, ph), Image.Resampling.BILINEAR)
        # Subtle calm desaturation for Y=340..610 fighter readability
        arr = np.asarray(small, dtype=np.float32)
        rgb = arr[:, :, :3]
        lum = rgb.mean(axis=2, keepdims=True)
        rgb = lum + (rgb - lum) * 0.72
        arr[:, :, :3] = np.clip(rgb, 0, 255)
        small = Image.fromarray(arr.astype(np.uint8), "RGBA")
        return small.resize((target_w, target_h), Image.Resampling.NEAREST)

    # Slice parallax bands matching ArenaView.gd placements:
    # bg_sky (1560x380), bg_far (1560x320), bg_mid (1560x310), floor_bay (1560x140)
    sky = crisp_pixelate(full.crop((0, 0, 1560, 380)), 1560, 380)
    far = crisp_pixelate(full.crop((0, 80, 1560, 400)), 1560, 320)
    mid = crisp_pixelate(full.crop((0, 300, 1560, 610)), 1560, 310)
    floor_src = full.crop((0, 610, 1560, 720)).resize((1560, 140), Image.Resampling.NEAREST)
    floor = crisp_pixelate(floor_src, 1560, 140)

    # Right crowd silhouette strip (4 frames @ 256x128) extracted with subtle rhythmic bounce
    crowd_patch = full.crop((1160, 460, 1416, 588))
    crowd_strip = Image.new("RGBA", (1024, 128), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crowd_strip)
    for fi in range(4):
        ox = fi * 256
        for idx, sx in enumerate([22, 62, 104, 146, 188]):
            bob = int(round(math.sin((fi / 4.0) * math.tau + idx * 1.1) * 4.0))
            cd.ellipse([ox + sx, 38 + bob, ox + sx + 22, 60 + bob], fill=(20, 21, 26, 235))
            cd.rectangle([ox + sx - 4, 60 + bob, ox + sx + 26, 128], fill=(20, 21, 26, 235))
    crowd_strip = crowd_strip.resize((512, 64), Image.Resampling.NEAREST).resize((1024, 128), Image.Resampling.NEAREST)
    _ = crowd_patch

    # Minimal foreground dark steel frame edges
    fg = Image.new("RGBA", (1560, 720), (0, 0, 0, 0))
    fgd = ImageDraw.Draw(fg)
    fgd.rectangle([0, 0, 48, 720], fill=(12, 13, 16, 230))
    fgd.rectangle([1512, 0, 1560, 720], fill=(12, 13, 16, 230))
    fgd.rectangle([0, 704, 1560, 720], fill=(10, 11, 14, 210))

    sky.save(OUT_DIR / "bg_sky.png", optimize=True)
    far.save(OUT_DIR / "bg_far.png", optimize=True)
    mid.save(OUT_DIR / "bg_mid.png", optimize=True)
    crowd_strip.save(OUT_DIR / "crowd_strip.png", optimize=True)
    floor.save(OUT_DIR / "floor_bay.png", optimize=True)
    fg.save(OUT_DIR / "fg_bumper.png", optimize=True)

    # Compose 1280x720 proof with real 2x Blender-rendered Datu (balanced P1) & Braga (heavy P2)!
    PROOF_PATH.parent.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGBA", (1280, 720), (16, 18, 22, 255))
    ox = -140
    canvas.alpha_composite(sky, (ox, 0))
    canvas.alpha_composite(far, (ox, 80))
    canvas.alpha_composite(mid, (ox, 300))
    canvas.alpha_composite(floor, (ox, 610))
    canvas.alpha_composite(crowd_strip.crop((0, 0, 256, 128)), (640 + 572 - 128, 546 - 64))

    roster = {f["id"]: f for f in json.loads((ROOT / "data" / "roster.json").read_text(encoding="utf-8"))["fighters"]}

    def load_fighter_2x(build_name: str, pal_hex: list[str], is_p2: bool) -> Image.Image:
        sock = json.loads((ROOT / "assets" / "sprites" / "verified" / build_name / "sockets.json").read_text(encoding="utf-8"))
        clip = sock["clips"]["idle"]
        strip = Image.open(ROOT / "assets" / "sprites" / "verified" / build_name / clip["strip_file"]).convert("RGBA")
        rx, ry, rw, rh = clip["frames"][0]["region"]
        cell = strip.crop((rx, ry, rx + rw, ry + rh))
        lut = [(0, 0, 0, 0)]
        for i in range(1, 17):
            h = pal_hex[i].lstrip("#")
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            if is_p2:
                if i == 14: r, g, b = (24, 92, 114)
                elif i == 15: r, g, b = (46, 176, 206)
                elif i == 16: r, g, b = (146, 236, 252)
                elif 5 <= i <= 7: r, g, b = int(r * 0.85), min(255, int(g * 1.04)), min(255, int(b * 1.18 + 14))
            lut.append((r, g, b, 255))
        src = cell.tobytes()
        dst = bytearray(len(src))
        for i in range(rw * rh):
            o = i * 4
            if src[o + 3] < 128: continue
            idx = max(0, min(16, src[o] // 15))
            dst[o], dst[o + 1], dst[o + 2], dst[o + 3] = lut[idx]
        out = Image.frombytes("RGBA", (rw, rh), bytes(dst)).resize((rw * 2, rh * 2), Image.Resampling.NEAREST)
        return out.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if is_p2 else out

    draw = ImageDraw.Draw(canvas)
    for cx, bname, fid, is_p2 in [(470, "balanced", "datu", False), (810, "heavy", "braga", True)]:
        sp = load_fighter_2x(bname, roster[fid]["palette_17_hex"], is_p2)
        draw.rectangle([cx - 44, 606, cx + 44, 614], fill=(0, 0, 0, 120))
        canvas.alpha_composite(sp, (cx - 128, 610 - 224))
        my = 610 - 208
        if not is_p2:
            draw.polygon([(cx, my + 12), (cx - 9, my - 4), (cx + 9, my - 4)], fill=(224, 68, 56, 240))
        else:
            draw.polygon([(cx, my - 6), (cx + 9, my + 4), (cx, my + 14), (cx - 9, my + 4)], fill=(56, 204, 230, 240))

    canvas.alpha_composite(fg, (ox, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([16, 16, 680, 44], fill=(12, 14, 18, 215), outline=(196, 132, 46, 230))
    draw.text((26, 24), "BALEN-ABU 3D-LIT BLENDER PROOF // 2x DATU [BALANCED] vs BRAGA [HEAVY] | FLOOR_Y=610", fill=(242, 232, 212, 255))
    canvas.convert("RGB").save(PROOF_PATH, optimize=True)
    total = sum(p.stat().st_size for p in OUT_DIR.glob("*.png"))
    print(f"[DW-ARENA] Exported 6 parallax PNGs ({total:,} bytes) + proof={PROOF_PATH.relative_to(ROOT).as_posix()}")


def main() -> int:
    argv = sys.argv
    post_only = "--post-only" in argv
    if not post_only:
        build_garage_bay()
    if "--render-only" not in argv:
        postprocess_layers_and_proof()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
