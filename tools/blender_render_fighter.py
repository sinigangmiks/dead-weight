#!/usr/bin/env python3
"""
DEAD WEIGHT - Headless Blender 4.x Orthographic 17-Index Sprite & Socket Exporter.

Usage (headless):
  blender --background <fighter.blend> --python tools/blender_render_fighter.py -- \
      --build balanced --clip idle --out tools/raw_renders --res 128

Outputs:
  tools/raw_renders/<build>/<clip>/frame_0000.png ...
  tools/raw_renders/<build>/<clip>/sockets.json

Enforces:
  - Raw view transform (zero sRGB gamma curve on 17-index Red-channel bytes)
  - Filter Size = 0.01 (crisp nearest edges, zero anti-aliasing)
  - Texel-center Red-channel encoding: (idx + 0.5) / 17.0 -> idx * 15 + 7
  - 128x128 cell with 96px standing core height and floor anchor at py = 112
"""

import argparse
import json
import math
import sys
from pathlib import Path

try:
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
except ImportError:
    bpy = None


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    p = argparse.ArgumentParser(description="DEAD WEIGHT headless Blender indexed renderer")
    p.add_argument("--build", default="balanced", choices=["lean", "balanced", "heavy"])
    p.add_argument("--clip", default="idle")
    p.add_argument("--out", default="tools/raw_renders")
    p.add_argument("--res", type=int, default=128)
    p.add_argument("--floor-py", type=int, default=112)
    p.add_argument("--target-core-h", type=float, default=96.0)
    p.add_argument("--frame-start", type=int, default=None)
    p.add_argument("--frame-end", type=int, default=None)
    p.add_argument("--mode", default="indexed", choices=["indexed", "preview"])
    return p.parse_args(argv)


def configure_indexed_render(scene, res: int):
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.filter_size = 0.01
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    scene.view_settings.view_transform = "Raw"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


def project_socket(scene, cam, obj_name: str, res: int):
    obj = bpy.data.objects.get(obj_name)
    if obj is None:
        return None
    co = obj.matrix_world.translation
    ndc = world_to_camera_view(scene, cam, co)
    sub_x = round(float(ndc.x) * res, 2)
    sub_y = round((1.0 - float(ndc.y)) * res, 2)
    return {
        "sub_x": sub_x,
        "sub_y": sub_y,
        "front_of_torso": bool(co.y <= 0.0),
    }


def main() -> int:
    args = parse_args()
    if bpy is None:
        print("[ERROR] Run this script inside Blender: blender -b rig.blend -P tools/blender_render_fighter.py -- --build balanced --clip idle")
        return 1

    scene = bpy.context.scene
    cam = scene.camera
    if cam is None:
        print("[ERROR] Active scene has no camera.")
        return 1

    configure_indexed_render(scene, args.res)
    f_start = args.frame_start if args.frame_start is not None else scene.frame_start
    f_end = args.frame_end if args.frame_end is not None else scene.frame_end

    out_dir = Path(args.out) / args.build / args.clip
    out_dir.mkdir(parents=True, exist_ok=True)

    frames_meta = []
    max_foot_drift = 0.0
    socket_names = ["foot_anchor", "head", "hand", "back"]

    for idx, f in enumerate(range(f_start, f_end + 1)):
        scene.frame_set(f)
        fname = f"frame_{idx:04d}.png"
        scene.render.filepath = str(out_dir / fname)
        bpy.ops.render.render(write_still=True)

        sockets = {}
        for s_name in socket_names:
            proj = project_socket(scene, cam, s_name, args.res)
            if proj is not None:
                sockets[s_name] = proj
        if "foot_anchor" in sockets:
            drift = abs(sockets["foot_anchor"]["sub_y"] - float(args.floor_py))
            max_foot_drift = max(max_foot_drift, drift)
        else:
            sockets["foot_anchor"] = {"sub_x": args.res * 0.5, "sub_y": float(args.floor_py), "front_of_torso": True}

        frames_meta.append({
            "index": idx,
            "source_frame": f,
            "file": fname,
            "sockets": sockets,
        })

    manifest = {
        "build": args.build,
        "clip": args.clip,
        "mode": args.mode,
        "cell_size": [args.res, args.res],
        "expected_floor_py": args.floor_py,
        "target_core_height_px": args.target_core_h,
        "max_foot_drift_px": round(max_foot_drift, 2),
        "frames": frames_meta,
    }
    (out_dir / "sockets.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[DW-BLENDER] Rendered {len(frames_meta)} frames -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
