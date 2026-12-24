#!/usr/bin/env python3
"""
DEAD WEIGHT — Blender 5.3 Headless 3D-to-2D Fighter Builder (v2: Voxel-Remeshed Anatomy).

Upgrades the previous disconnected-tube rig into continuous, organically welded
muscular 3/4 street-fighting silhouettes using Voxel Remesh + Smooth modifiers:
  - Continuous skin anatomy (traps, broad deltoids, sculpted pecs, biceps/triceps,
    forearms, neck, jaw/chin/brow/nose/ear head) — zero sausage seams!
  - Distinct outfits, hair & headgear per body build:
      * lean     (agile kickboxer: swept spiky hair, cropped vest, cuffed cargos, high-tops)
      * balanced (Datu mechanic-boxer: tousled hair + trailing headband, open vest, cargos, sneakers)
      * heavy    (Braga dockworker: tied bandana headscarf, heavy brow/jaw, tank top, work boots)
  - 7 clips x 4 frames = 28 frames per build (84 total indexed sprite frames)
  - Exact 17-index Red-channel LUT cel-shading (idx * 15 + 7), foot_anchor strictly locked to y=112
  - Optional --portraits flag renders 10 unique 3D-lit fighter bust portraits (96x96)
    into assets/ui/portraits/ using each fighter's TRUE 17-index LUT + bay lighting!
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parent.parent
ROSTER_PATH = ROOT / "data" / "roster.json"
PORTRAITS_DIR = ROOT / "assets" / "ui" / "portraits"

BUILDS: Dict[str, Dict[str, float]] = {
    "lean": {
        "shoulder_w": 0.90,
        "chest_w": 0.86,
        "waist_w": 0.78,
        "hip_w": 0.88,
        "arm_r": 0.88,
        "leg_r": 0.90,
        "head_s": 0.95,
        "height_s": 0.98,
        "stance_spread": 0.96,
    },
    "balanced": {
        "shoulder_w": 1.08,
        "chest_w": 1.06,
        "waist_w": 0.92,
        "hip_w": 1.00,
        "arm_r": 1.12,
        "leg_r": 1.04,
        "head_s": 1.00,
        "height_s": 1.00,
        "stance_spread": 1.06,
    },
    "heavy": {
        "shoulder_w": 1.36,
        "chest_w": 1.38,
        "waist_w": 1.24,
        "hip_w": 1.20,
        "arm_r": 1.40,
        "leg_r": 1.22,
        "head_s": 1.06,
        "height_s": 1.04,
        "stance_spread": 1.18,
    },
}

CLIPS = ["idle", "walk", "strike_5L", "strike_5H", "strike_5K", "block", "hitstun"]
KEY_LIGHT_DIR = Vector((-0.56, -0.62, 0.55)).normalized()


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    p = argparse.ArgumentParser(description="DEAD WEIGHT Blender 5.3 fighter & portrait renderer")
    p.add_argument("--builds", default="ALL")
    p.add_argument("--out", default=str(ROOT / "tools" / "raw_renders"))
    p.add_argument("--res", type=int, default=128)
    p.add_argument("--floor-py", type=int, default=112)
    p.add_argument("--target-core-h", type=float, default=96.0)
    p.add_argument("--portraits", action="store_true")
    p.add_argument("--skip-sprites", action="store_true")
    return p.parse_args(argv)


def index_val(idx: int) -> float:
    return float(idx * 15 + 7) / 255.0


def hex_to_lin(h: str) -> Tuple[float, float, float, float]:
    h = h.strip().lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    # sRGB to linear
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), 1.0)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_cel_material(name: str, i_shadow: int, i_mid: int, i_hi: int) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    el0 = ramp.color_ramp.elements[0]
    el0.position = 0.0
    v_sh = index_val(i_shadow)
    el0.color = (v_sh, v_sh, v_sh, 1.0)
    el1 = ramp.color_ramp.elements[1]
    el1.position = 0.34
    v_md = index_val(i_mid)
    el1.color = (v_md, v_md, v_md, 1.0)
    el2 = ramp.color_ramp.elements.new(0.68)
    v_hi = index_val(i_hi)
    el2.color = (v_hi, v_hi, v_hi, 1.0)

    map_rng = nt.nodes.new("ShaderNodeMapRange")
    map_rng.inputs["From Min"].default_value = -1.0
    map_rng.inputs["From Max"].default_value = 1.0

    dot_node = nt.nodes.new("ShaderNodeVectorMath")
    dot_node.operation = "DOT_PRODUCT"
    dot_node.inputs[1].default_value = (KEY_LIGHT_DIR.x, KEY_LIGHT_DIR.y, KEY_LIGHT_DIR.z)

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    nt.links.new(geom.outputs["Normal"], dot_node.inputs[0])
    nt.links.new(dot_node.outputs["Value"], map_rng.inputs["Value"])
    nt.links.new(map_rng.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out_node.inputs["Surface"])
    return mat


def make_rgb_cel_material(name: str, c_sh: str, c_md: str, c_hi: str, rim_hex: str = "#E8B96B") -> bpy.types.Material:
    """Rich 3-band RGB cel shader + warm sodium rim highlight for fighter portraits."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    el0 = ramp.color_ramp.elements[0]
    el0.position = 0.0
    el0.color = hex_to_lin(c_sh)
    el1 = ramp.color_ramp.elements[1]
    el1.position = 0.35
    el1.color = hex_to_lin(c_md)
    el2 = ramp.color_ramp.elements.new(0.68)
    el2.color = hex_to_lin(c_hi)

    map_rng = nt.nodes.new("ShaderNodeMapRange")
    map_rng.inputs["From Min"].default_value = -1.0
    map_rng.inputs["From Max"].default_value = 1.0

    dot_node = nt.nodes.new("ShaderNodeVectorMath")
    dot_node.operation = "DOT_PRODUCT"
    dot_node.inputs[1].default_value = (KEY_LIGHT_DIR.x, KEY_LIGHT_DIR.y, KEY_LIGHT_DIR.z)
    geom = nt.nodes.new("ShaderNodeNewGeometry")

    # Warm directional rim highlight from top-right sodium light
    rim_dot = nt.nodes.new("ShaderNodeVectorMath")
    rim_dot.operation = "DOT_PRODUCT"
    rim_dot.inputs[1].default_value = (0.68, 0.25, 0.68)
    rim_ramp = nt.nodes.new("ShaderNodeValToRGB")
    rim_ramp.color_ramp.interpolation = "CONSTANT"
    rim_ramp.color_ramp.elements[0].position = 0.0
    rim_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    rim_ramp.color_ramp.elements[1].position = 0.78
    rim_ramp.color_ramp.elements[1].color = (0.35, 0.35, 0.35, 1.0)

    mix_rim = nt.nodes.new("ShaderNodeMix")
    mix_rim.data_type = "RGBA"
    mix_rim.blend_type = "ADD"
    mix_rim.inputs[7].default_value = hex_to_lin(rim_hex)

    nt.links.new(geom.outputs["Normal"], dot_node.inputs[0])
    nt.links.new(dot_node.outputs["Value"], map_rng.inputs["Value"])
    nt.links.new(map_rng.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(geom.outputs["Normal"], rim_dot.inputs[0])
    nt.links.new(rim_dot.outputs["Value"], rim_ramp.inputs["Fac"])
    nt.links.new(rim_ramp.outputs["Color"], mix_rim.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix_rim.inputs[6])
    nt.links.new(mix_rim.outputs[2], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out_node.inputs["Surface"])
    return mat


def add_ellipsoid(name: str, center: Vector, scale: Tuple[float, float, float], rot_euler: Tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=10, radius=1.0)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.scale = scale
    obj.rotation_euler = Euler(rot_euler, "XYZ")
    bpy.context.collection.objects.link(obj)
    return obj


def add_loft(name: str, p_start: Vector, p_end: Vector, radii: List[Tuple[float, float, float]], segments: int = 12) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    axis = p_end - p_start
    length = max(0.001, axis.length)
    z_dir = axis.normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(z_dir.y) < 0.92 else Vector((1.0, 0.0, 0.0))
    x_dir = z_dir.cross(ref).normalized()
    y_dir = z_dir.cross(x_dir).normalized()
    ring_verts = []
    for t, rx, ry in radii:
        c = p_start + z_dir * (t * length)
        row = []
        for s in range(segments):
            ang = (float(s) / float(segments)) * math.tau
            row.append(bm.verts.new(c + x_dir * (math.cos(ang) * rx) + y_dir * (math.sin(ang) * ry)))
        ring_verts.append(row)
    for ri in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[ri], ring_verts[ri + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
    bm.faces.new(list(reversed(ring_verts[0])))
    bm.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def remesh_and_assign(objs: List[bpy.types.Object], name: str, mat: bpy.types.Material, voxel_size: float = 0.017, smooth_iters: int = 5) -> bpy.types.Object:
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    merged = bpy.context.view_layer.objects.active
    merged.name = name
    rm = merged.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel_size
    rm.use_smooth_shade = True
    sm = merged.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.58
    sm.iterations = smooth_iters
    merged.data.materials.clear()
    merged.data.materials.append(mat)
    for poly in merged.data.polygons:
        poly.use_smooth = True
    return merged


def make_pose(bp: Dict[str, float], clip: str, frame_idx: int) -> Dict[str, Vector]:
    hs = bp["height_s"]
    sw = bp["shoulder_w"]
    st = bp["stance_spread"]
    t = [0.0, 0.55, 1.0, 0.45][frame_idx % 4]

    bob = -0.042 * t if clip == "idle" else 0.0
    pelvis = Vector((0.0, 0.0, 0.90 * hs + bob))
    chest = Vector((0.06, 0.0, 1.38 * hs + bob * 1.15))
    head = Vector((0.14, 0.0, 1.72 * hs + bob * 1.2))

    # Lead side (left = closer to camera y < 0), rear side (right = slightly behind y > 0)
    sh_l = chest + Vector((0.14 * sw, -0.22 * sw, 0.05))
    sh_r = chest + Vector((-0.11 * sw, 0.22 * sw, 0.05))
    el_l = sh_l + Vector((0.18, -0.06, -0.28))
    ha_l = el_l + Vector((0.26, -0.02, 0.25))
    el_r = sh_r + Vector((0.28, 0.04, -0.24))
    ha_r = el_r + Vector((0.22, -0.04, 0.30))

    hip_l = pelvis + Vector((0.09 * st, -0.115, -0.04))
    kn_l = Vector((0.28 * st, -0.12, 0.47 * hs + bob * 0.4))
    ft_l = Vector((0.32 * st, -0.12, 0.0))

    hip_r = pelvis + Vector((-0.10 * st, 0.115, -0.04))
    kn_r = Vector((-0.25 * st, 0.12, 0.47 * hs + bob * 0.4))
    ft_r = Vector((-0.36 * st, 0.12, 0.0))

    if clip == "idle":
        ha_l.x += 0.028 * t
        ha_l.z -= 0.022 * t
        ha_r.x += 0.018 * t
        ha_r.z -= 0.016 * t
        chest.x += 0.018 * t
    elif clip == "walk":
        swing = math.sin((frame_idx / 4.0) * math.tau)
        ft_l.x = 0.22 * st + swing * 0.26
        kn_l.x = 0.20 * st + swing * 0.17
        ft_r.x = -0.22 * st - swing * 0.26
        kn_r.x = -0.18 * st - swing * 0.17
        ft_l.z = max(0.0, swing * 0.09)
        ft_r.z = max(0.0, -swing * 0.09)
        chest.z += abs(swing) * 0.032
        ha_l.x -= swing * 0.06
        ha_r.x += swing * 0.06
    elif clip == "strike_5L":
        ext = [0.22, 0.94, 1.0, 0.42][frame_idx]
        chest.x += 0.09 * ext
        head.x += 0.06 * ext
        sh_l.x += 0.08 * ext
        el_l = sh_l + Vector((0.20 + 0.24 * ext, -0.04, -0.28 + 0.26 * ext))
        ha_l = el_l + Vector((0.26 + 0.26 * ext, -0.02, 0.25 - 0.24 * ext))
        el_r = sh_r + Vector((0.20, 0.06, -0.26))
        ha_r = el_r + Vector((0.18, -0.02, 0.30))
    elif clip == "strike_5H":
        ext = [0.0, 0.86, 1.0, 0.38][frame_idx]
        wind = 1.0 if frame_idx == 0 else 0.0
        pelvis.x += 0.10 * ext - 0.06 * wind
        chest.x += 0.20 * ext - 0.09 * wind
        head.x += 0.15 * ext - 0.06 * wind
        sh_r.x += 0.16 * ext - 0.08 * wind
        el_r = sh_r + Vector((0.26 + 0.38 * ext - 0.32 * wind, -0.08 * ext, -0.24 + 0.26 * ext))
        ha_r = el_r + Vector((0.22 + 0.32 * ext - 0.14 * wind, -0.10 * ext, 0.26 - 0.24 * ext))
        el_l = sh_l + Vector((0.04 - 0.10 * ext, -0.12, -0.28))
        ha_l = el_l + Vector((0.12 - 0.12 * ext, 0.02, 0.28))
    elif clip == "strike_5K":
        ext = [0.16, 0.90, 1.0, 0.40][frame_idx]
        chest.x -= 0.14 * ext
        head.x -= 0.12 * ext
        kn_l = hip_l + Vector((0.24 + 0.34 * ext, -0.04, -0.44 + 0.48 * ext))
        ft_l = kn_l + Vector((0.06 + 0.50 * ext, 0.0, -0.46 + 0.48 * ext))
        ft_r = Vector((-0.28 * st, 0.12, 0.0))
        kn_r = Vector((-0.20 * st, 0.12, 0.47 * hs))
        ha_l.x -= 0.14 * ext
        ha_l.z += 0.08 * ext
    elif clip == "block":
        crunch = [0.6, 1.0, 0.9, 0.5][frame_idx]
        chest.x -= 0.06 * crunch
        chest.z -= 0.06 * crunch
        head.x -= 0.08 * crunch
        head.z -= 0.08 * crunch
        el_l = sh_l + Vector((0.26, -0.06, -0.12))
        ha_l = el_l + Vector((0.06, 0.08, 0.34))
        el_r = sh_r + Vector((0.30, -0.04, -0.10))
        ha_r = el_r + Vector((0.04, -0.08, 0.34))
    elif clip == "hitstun":
        recoil = [0.7, 1.0, 0.65, 0.25][frame_idx]
        pelvis.x -= 0.07 * recoil
        chest.x -= 0.22 * recoil
        chest.z -= 0.05 * recoil
        head.x -= 0.34 * recoil
        head.z -= 0.07 * recoil
        el_l = sh_l + Vector((-0.14 * recoil, -0.12, -0.26))
        ha_l = el_l + Vector((-0.12 * recoil, -0.08, 0.20))
        el_r = sh_r + Vector((-0.18 * recoil, 0.14, -0.24))
        ha_r = el_r + Vector((-0.10 * recoil, 0.08, 0.22))

    return {
        "pelvis": pelvis, "chest": chest, "head": head,
        "sh_l": sh_l, "el_l": el_l, "ha_l": ha_l,
        "sh_r": sh_r, "el_r": el_r, "ha_r": ha_r,
        "hip_l": hip_l, "kn_l": kn_l, "ft_l": ft_l,
        "hip_r": hip_r, "kn_r": kn_r, "ft_r": ft_r,
    }


def _add_head_sculpt(head: Vector, hd: float, build_name: str, mat_skin, mat_hair, mat_accent, hair_style: str = "default") -> None:
    """Build heroic anime/arcade-proportioned head (jawline, chin, nose bridge, brow, ears) + distinct hair/headgear."""
    skin_parts = [
        add_ellipsoid("Cranium", head + Vector((-0.01 * hd, 0.0, 0.03 * hd)), (0.118 * hd, 0.102 * hd, 0.122 * hd)),
        # Square jaw + strong chin pointing forward (+X)
        add_ellipsoid("Jaw", head + Vector((0.025 * hd, 0.0, -0.068 * hd)), (0.098 * hd, 0.082 * hd, 0.076 * hd), (0.0, 0.24, 0.0)),
        # Brow ridge
        add_ellipsoid("Brow", head + Vector((0.095 * hd, 0.0, 0.025 * hd)), (0.042 * hd, 0.078 * hd, 0.028 * hd)),
        # Nose bridge (gives unmistakable crisp fighting-game side profile!)
        add_ellipsoid("Nose", head + Vector((0.128 * hd, 0.0, -0.012 * hd)), (0.036 * hd, 0.022 * hd, 0.038 * hd), (0.0, -0.35, 0.0)),
        # Ears
        add_ellipsoid("EarL", head + Vector((-0.02 * hd, -0.098 * hd, -0.005 * hd)), (0.028 * hd, 0.018 * hd, 0.038 * hd)),
        add_ellipsoid("EarR", head + Vector((-0.02 * hd, 0.098 * hd, -0.005 * hd)), (0.028 * hd, 0.018 * hd, 0.038 * hd)),
    ]
    remesh_and_assign(skin_parts, "SculptedHead", mat_skin, voxel_size=0.013, smooth_iters=4)

    # Distinct Hair / Headgear silhouettes
    hair_parts = []
    acc_parts = []
    if hair_style == "headscarf" or (hair_style == "default" and build_name == "heavy"):
        # Braga / heavy dockworker tied bandana cap covering crown + knotted tail behind
        acc_parts.append(add_ellipsoid("BandanaCap", head + Vector((-0.012 * hd, 0.0, 0.055 * hd)), (0.128 * hd, 0.112 * hd, 0.098 * hd)))
        acc_parts.append(add_loft("BandanaRim", head + Vector((0.0, 0, 0.025 * hd)), head + Vector((0.0, 0, 0.072 * hd)), [(0.0, 0.132 * hd, 0.116 * hd), (1.0, 0.128 * hd, 0.112 * hd)], 12))
        acc_parts.append(add_loft("Knot1", head + Vector((-0.12 * hd, -0.01, 0.04 * hd)), head + Vector((-0.26 * hd, -0.02, -0.03 * hd)), [(0.0, 0.038 * hd, 0.024 * hd), (1.0, 0.012 * hd, 0.009 * hd)], 8))
        acc_parts.append(add_loft("Knot2", head + Vector((-0.12 * hd, 0.02, 0.025 * hd)), head + Vector((-0.23 * hd, 0.04, -0.09 * hd)), [(0.0, 0.032 * hd, 0.020 * hd), (1.0, 0.010 * hd, 0.008 * hd)], 8))
    elif hair_style == "spiky" or (hair_style == "default" and build_name == "lean"):
        # Lean agile streetfighter spiky swept hair + thin sharp headband
        hair_parts.append(add_ellipsoid("HairBase", head + Vector((-0.018 * hd, 0.0, 0.068 * hd)), (0.128 * hd, 0.112 * hd, 0.094 * hd)))
        for ang, dx, dz, ln in [(-0.4, -0.14, 0.14, 0.12), (-0.1, -0.08, 0.19, 0.13), (0.3, 0.04, 0.17, 0.11), (-0.7, -0.18, 0.06, 0.11)]:
            hair_parts.append(add_loft(f"Spike_{ang}", head + Vector((dx * 0.4 * hd, 0, dz * 0.55 * hd)), head + Vector((dx * hd, 0, (dz + ln * 0.5) * hd)), [(0.0, 0.056 * hd, 0.052 * hd), (1.0, 0.010 * hd, 0.010 * hd)], 8))
        acc_parts.append(add_loft("Headband", head + Vector((0.0, 0, 0.028 * hd)), head + Vector((0.0, 0, 0.062 * hd)), [(0.0, 0.132 * hd, 0.115 * hd), (1.0, 0.130 * hd, 0.113 * hd)], 12))
        acc_parts.append(add_loft("Tail1", head + Vector((-0.12 * hd, -0.01, 0.042 * hd)), head + Vector((-0.30 * hd, -0.02, 0.015 * hd)), [(0.0, 0.028 * hd, 0.018 * hd), (0.6, 0.022 * hd, 0.014 * hd), (1.0, 0.009 * hd, 0.006 * hd)], 8))
    else:
        # Balanced (Datu) rugged tousled street hair + classic fluttering crimson headband
        hair_parts.append(add_ellipsoid("HairCrown", head + Vector((-0.015 * hd, 0.0, 0.066 * hd)), (0.132 * hd, 0.114 * hd, 0.098 * hd)))
        hair_parts.append(add_ellipsoid("HairBack", head + Vector((-0.095 * hd, 0.0, 0.018 * hd)), (0.072 * hd, 0.098 * hd, 0.078 * hd)))
        hair_parts.append(add_loft("Fringe", head + Vector((0.05 * hd, -0.02 * hd, 0.10 * hd)), head + Vector((0.125 * hd, -0.03 * hd, 0.045 * hd)), [(0.0, 0.052 * hd, 0.068 * hd), (1.0, 0.018 * hd, 0.025 * hd)], 8))
        hair_parts.append(add_loft("SpikeB", head + Vector((-0.08 * hd, 0, 0.12 * hd)), head + Vector((-0.19 * hd, 0, 0.15 * hd)), [(0.0, 0.054 * hd, 0.058 * hd), (1.0, 0.014 * hd, 0.014 * hd)], 8))
        acc_parts.append(add_loft("Band", head + Vector((0.0, 0, 0.022 * hd)), head + Vector((0.0, 0, 0.060 * hd)), [(0.0, 0.134 * hd, 0.116 * hd), (1.0, 0.132 * hd, 0.114 * hd)], 12))
        acc_parts.append(add_loft("BandTailA", head + Vector((-0.12 * hd, -0.01, 0.042 * hd)), head + Vector((-0.34 * hd, -0.02, 0.06 * hd)), [(0.0, 0.030 * hd, 0.016 * hd), (0.6, 0.026 * hd, 0.012 * hd), (1.0, 0.010 * hd, 0.006 * hd)], 8))
        acc_parts.append(add_loft("BandTailB", head + Vector((-0.12 * hd, 0.02, 0.032 * hd)), head + Vector((-0.28 * hd, 0.03, -0.04 * hd)), [(0.0, 0.024 * hd, 0.014 * hd), (1.0, 0.008 * hd, 0.006 * hd)], 8))

    if hair_parts:
        remesh_and_assign(hair_parts, "SculptedHair", mat_hair, voxel_size=0.015, smooth_iters=3)
    if acc_parts:
        remesh_and_assign(acc_parts, "SculptedHeadgear", mat_accent, voxel_size=0.014, smooth_iters=3)


def build_posed_fighter(bp: Dict[str, float], pose: Dict[str, Vector], build_name: str, mats: Dict[str, bpy.types.Material]) -> Dict[str, Vector]:
    mat_skin = mats["skin"]
    mat_top = mats["top"]
    mat_pants = mats["pants"]
    mat_wraps = mats["wraps"]
    mat_accent = mats["accent"]

    hs = bp["height_s"]
    sw = bp["shoulder_w"]
    cw = bp["chest_w"]
    ww = bp["waist_w"]
    hw = bp["hip_w"]
    ar = bp["arm_r"]
    lr = bp["leg_r"]
    hd = bp["head_s"]

    pelvis = pose["pelvis"]
    chest = pose["chest"]
    head = pose["head"]
    sh_l, el_l, ha_l = pose["sh_l"], pose["el_l"], pose["ha_l"]
    sh_r, el_r, ha_r = pose["sh_r"], pose["el_r"], pose["ha_r"]
    hip_l, kn_l, ft_l = pose["hip_l"], pose["kn_l"], pose["ft_l"]
    hip_r, kn_r, ft_r = pose["hip_r"], pose["kn_r"], pose["ft_r"]

    # 1. CONTINUOUS VOXEL-REMESHED SKIN (upper chest, traps, neck, delts, biceps, forearms!)
    skin_objs = [
        add_loft("NeckCore", chest + Vector((0.0, 0.0, -0.02)), head - Vector((0.0, 0.0, 0.07 * hd)), [(0.0, 0.105 * cw, 0.115 * cw), (1.0, 0.068 * hd, 0.070 * hd)], 10),
        add_ellipsoid("TrapCap", chest + Vector((-0.02, 0.0, 0.08)), (0.135 * cw, 0.235 * sw, 0.064)),
        add_ellipsoid("UpperChestSkin", chest + Vector((0.05, 0.0, 0.0)), (0.175 * cw, 0.245 * sw, 0.145 * hs)),
    ]
    for tag, sh, el, ha in (("L", sh_l, el_l, ha_l), ("R", sh_r, el_r, ha_r)):
        # Round heroic deltoid overlapping torso -> bicep -> elbow -> thick forearm!
        skin_objs.append(add_ellipsoid(f"Delt_{tag}", sh + Vector((0.0, 0.0, 0.02)), (0.105 * ar, 0.115 * ar, 0.118 * ar)))
        skin_objs.append(add_loft(f"UA_{tag}", sh, el, [(0.0, 0.095 * ar, 0.092 * ar), (0.45, 0.102 * ar, 0.096 * ar), (1.0, 0.072 * ar, 0.070 * ar)], 10))
        skin_objs.append(add_ellipsoid(f"Elb_{tag}", el, (0.068 * ar, 0.066 * ar, 0.066 * ar)))
        skin_objs.append(add_loft(f"FA_{tag}", el, ha, [(0.0, 0.078 * ar, 0.072 * ar), (0.35, 0.084 * ar, 0.078 * ar), (1.0, 0.058 * ar, 0.055 * ar)], 10))
    remesh_and_assign(skin_objs, "FighterSkinBody", mat_skin, voxel_size=0.019, smooth_iters=5)

    # 2. SCULPTED HEAD + DISTINCT HAIR/HEADGEAR
    _add_head_sculpt(head, hd, build_name, mat_skin, mat_top, mat_accent)

    # 3. FITTED TOP (vest/tank layered cleanly around core chest & waist with raised collar / straps!)
    top_objs = [
        add_loft(
            "TorsoVest", pelvis + Vector((0.0, 0.0, 0.04)), chest + Vector((0.0, 0.0, 0.06)),
            [
                (0.0, 0.155 * ww, 0.180 * ww),
                (0.32, 0.175 * cw, 0.198 * cw),
                (0.72, 0.210 * cw, 0.242 * sw),
                (1.0, 0.172 * cw, 0.196 * sw),
            ], 12,
        ),
    ]
    if build_name != "heavy":
        # Raised street-mechanic vest collar flap (lean & balanced)
        top_objs.append(add_loft("VestCollar", chest + Vector((-0.02, 0.0, 0.04)), chest + Vector((-0.03, 0.0, 0.14)), [(0.0, 0.155 * cw, 0.175 * sw), (1.0, 0.135 * cw, 0.165 * sw)], 10))
    remesh_and_assign(top_objs, "FighterVest", mat_top, voxel_size=0.018, smooth_iters=4)

    # 4. CONTINUOUS VOXEL-REMESHED CARGO PANTS (pelvis + knees + cuffs + side cargo pockets!)
    pants_objs = [
        add_ellipsoid("PelvisCore", pelvis + Vector((0.0, 0.0, -0.05)), (0.190 * hw, 0.220 * hw, 0.145 * hs)),
    ]
    for tag, hip, kn, ft in (("L", hip_l, kn_l, ft_l), ("R", hip_r, kn_r, ft_r)):
        pants_objs.append(add_loft(f"Thigh_{tag}", hip, kn, [(0.0, 0.142 * lr, 0.136 * lr), (0.45, 0.154 * lr, 0.146 * lr), (1.0, 0.118 * lr, 0.114 * lr)], 10))
        # Cargo side pocket bulge on outer thigh
        mid_th = hip.lerp(kn, 0.45) + Vector((0.0, -0.10 * lr if tag == "L" else 0.10 * lr, 0.0))
        pants_objs.append(add_ellipsoid(f"Pocket_{tag}", mid_th, (0.075 * lr, 0.042 * lr, 0.088 * lr)))
        pants_objs.append(add_ellipsoid(f"Knee_{tag}", kn, (0.116 * lr, 0.112 * lr, 0.112 * lr)))
        pants_objs.append(add_loft(f"Shin_{tag}", kn, ft + Vector((0.0, 0.0, 0.11)), [(0.0, 0.122 * lr, 0.116 * lr), (0.55, 0.132 * lr, 0.124 * lr), (1.0, 0.098 * lr, 0.094 * lr)], 10))
    remesh_and_assign(pants_objs, "FighterPants", mat_pants, voxel_size=0.019, smooth_iters=4)

    # 5. ACCENT BELT + WRIST WRAPS (vivid crimson / amber trim!)
    belt_objs = [
        add_loft("Belt", pelvis - Vector((0.0, 0.0, 0.025)), pelvis + Vector((0.0, 0.0, 0.052)), [(0.0, 0.178 * hw, 0.205 * hw), (1.0, 0.172 * ww, 0.198 * ww)], 12),
    ]
    for tag, el, ha in (("L", el_l, ha_l), ("R", el_r, ha_r)):
        wdir = (ha - el).normalized()
        belt_objs.append(add_loft(f"Wrist_{tag}", ha - wdir * 0.085, ha - wdir * 0.005, [(0.0, 0.068 * ar, 0.065 * ar), (1.0, 0.072 * ar, 0.068 * ar)], 10))
    remesh_and_assign(belt_objs, "FighterAccents", mat_accent, voxel_size=0.016, smooth_iters=3)

    # 6. TAPED BOXING FISTS + CHUNKY SNEAKERS / WORK BOOTS (grounded flat on z=0.0!)
    wrap_objs = []
    for tag, el, ha in (("L", el_l, ha_l), ("R", el_r, ha_r)):
        wdir = (ha - el).normalized()
        wrap_objs.append(add_ellipsoid(f"Fist_{tag}", ha + wdir * 0.068, (0.098 * ar, 0.084 * ar, 0.086 * ar)))
        wrap_objs.append(add_ellipsoid(f"Thumb_{tag}", ha + wdir * 0.035 + Vector((0.0, -0.055 * ar, -0.03)), (0.046 * ar, 0.036 * ar, 0.040 * ar)))
    for tag, ft in (("L", ft_l), ("R", ft_r)):
        boot_h = 0.082 if build_name == "heavy" else 0.068
        heel = Vector((ft.x - 0.085 * lr, ft.y, max(0.0, ft.z) + boot_h))
        toe = Vector((ft.x + 0.195 * lr, ft.y, max(0.0, ft.z) + boot_h * 0.85))
        wrap_objs.append(add_loft(f"Boot_{tag}", heel, toe, [(0.0, 0.088 * lr, 0.082 * lr), (0.45, 0.092 * lr, 0.088 * lr), (1.0, 0.072 * lr, 0.072 * lr)], 10))
        wrap_objs.append(add_ellipsoid(f"Ankle_{tag}", Vector((ft.x - 0.02 * lr, ft.y, max(0.0, ft.z) + boot_h + 0.06)), (0.090 * lr, 0.085 * lr, 0.078 * lr)))
    remesh_and_assign(wrap_objs, "FighterWrapsAndBoots", mat_wraps, voxel_size=0.016, smooth_iters=3)

    return {
        "foot_anchor": Vector((0.0, 0.0, 0.0)),
        "head": head,
        "hand": ha_l,
        "back": chest + Vector((-0.20, 0.0, 0.0)),
    }


def configure_ortho_camera(res: int, floor_py: int) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.48
    cam = bpy.data.objects.new("OrthoCam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam_z = cam_data.ortho_scale * ((float(floor_py) / float(res)) - 0.5)
    cam.location = Vector((0.06, -5.0, cam_z))
    cam.rotation_euler = Euler((math.pi * 0.5, 0.0, 0.0), "XYZ")
    bpy.context.scene.camera = cam
    return cam


def configure_render(res: int) -> None:
    scene = bpy.context.scene
    eng_items = {it.identifier for it in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE" in eng_items:
        scene.render.engine = "BLENDER_EEVEE"
    elif "BLENDER_EEVEE_NEXT" in eng_items:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    else:
        scene.render.engine = "CYCLES"
    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = 1
        if hasattr(scene.eevee, "use_bloom"):
            scene.eevee.use_bloom = False
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.filter_size = 0.01
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Raw"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


def project_pt(scene, cam, pt: Vector, res: int) -> Dict[str, object]:
    ndc = world_to_camera_view(scene, cam, pt)
    return {
        "sub_x": round(float(ndc.x) * res, 2),
        "sub_y": round((1.0 - float(ndc.y)) * res, 2),
        "front_of_torso": bool(pt.y <= 0.0),
    }


def render_build(build_name: str, args: argparse.Namespace) -> None:
    bp = BUILDS[build_name]
    out_root = Path(args.out).resolve() / build_name
    for clip in CLIPS:
        clip_dir = out_root / clip
        clip_dir.mkdir(parents=True, exist_ok=True)
        frames_meta = []
        max_drift = 0.0
        for fi in range(4):
            clear_scene()
            mats = {
                "skin": make_cel_material("MatSkin", 2, 3, 4),
                "top": make_cel_material("MatTop", 5, 6, 7),
                "pants": make_cel_material("MatPants", 8, 9, 10),
                "wraps": make_cel_material("MatWraps", 11, 12, 13),
                "accent": make_cel_material("MatAccent", 14, 15, 16),
            }
            pose = make_pose(bp, clip, fi)
            sock_pts = build_posed_fighter(bp, pose, build_name, mats)
            cam = configure_ortho_camera(args.res, args.floor_py)
            configure_render(args.res)
            scene = bpy.context.scene
            fname = f"frame_{fi:04d}.png"
            scene.render.filepath = str(clip_dir / fname)
            bpy.ops.render.render(write_still=True)

            sock_out = {k: project_pt(scene, cam, v, args.res) for k, v in sock_pts.items()}
            drift = abs(float(sock_out["foot_anchor"]["sub_y"]) - float(args.floor_py))
            max_drift = max(max_drift, drift)
            frames_meta.append({"index": fi, "source_frame": fi, "file": fname, "sockets": sock_out})

        manifest = {
            "build": build_name,
            "clip": clip,
            "mode": "indexed",
            "cell_size": [args.res, args.res],
            "expected_floor_py": args.floor_py,
            "target_core_height_px": args.target_core_h,
            "max_foot_drift_px": round(max_drift, 2),
            "frames": frames_meta,
        }
        (clip_dir / "sockets.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"[DW-BLENDER-V2] {build_name}/{clip}: 4 frames (drift={max_drift:.2f}px)")


def render_portraits() -> None:
    """Render all 10 unique 3D-lit fighter bust portraits into tools/raw_renders/_portraits/<id>.png."""
    out_dir = ROOT / "tools" / "raw_renders" / "_portraits"
    out_dir.mkdir(parents=True, exist_ok=True)
    roster = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))["fighters"]
    hair_map = {
        "datu": "default", "braga": "headscarf", "brooks": "spiky",
        "vuk": "headscarf", "sojin": "spiky", "okafor": "headscarf",
        "cruz": "spiky", "tarek": "default", "bekov": "headscarf", "blank": "default",
    }
    for f in roster:
        fid = f["id"]
        bname = str(f["body_build"]).lower()
        bp = BUILDS[bname]
        pal = f["palette_17_hex"]
        clear_scene()
        rim = pal[16] if fid == "blank" else "#E8B96B"
        mats = {
            "skin": make_rgb_cel_material("PSkin", pal[2], pal[3], pal[4], rim),
            "top": make_rgb_cel_material("PTop", pal[5], pal[6], pal[7], rim),
            "pants": make_rgb_cel_material("PPants", pal[8], pal[9], pal[10], rim),
            "wraps": make_rgb_cel_material("PWraps", pal[11], pal[12], pal[13], rim),
            "accent": make_rgb_cel_material("PAcc", pal[14], pal[15], pal[16], rim),
        }
        pose = make_pose(bp, "idle", 0)
        hs, sw, cw = bp["height_s"], bp["shoulder_w"], bp["chest_w"]
        hd = bp["head_s"]
        chest, head = pose["chest"], pose["head"]
        # Bust-only shoulders/traps/chest/head (super fast, ultra crisp!)
        bust_skin = [
            add_loft("PNeck", chest + Vector((0, 0, -0.04)), head - Vector((0, 0, 0.07 * hd)), [(0.0, 0.105 * cw, 0.115 * cw), (1.0, 0.070 * hd, 0.072 * hd)], 12),
            add_ellipsoid("PTrap", chest + Vector((-0.02, 0, 0.07)), (0.14 * cw, 0.24 * sw, 0.070)),
            add_ellipsoid("PChest", chest + Vector((0.05, 0, -0.02)), (0.18 * cw, 0.26 * sw, 0.16)),
            add_ellipsoid("PDeltL", pose["sh_l"], (0.11 * bp["arm_r"], 0.12 * bp["arm_r"], 0.12 * bp["arm_r"])),
            add_ellipsoid("PDeltR", pose["sh_r"], (0.11 * bp["arm_r"], 0.12 * bp["arm_r"], 0.12 * bp["arm_r"])),
        ]
        remesh_and_assign(bust_skin, "PBustSkin", mats["skin"], voxel_size=0.015, smooth_iters=4)
        _add_head_sculpt(head, hd, bname, mats["skin"], mats["top"], mats["accent"], hair_style=hair_map.get(fid, "default"))
        # Vest torso
        vest = [
            add_loft("PVest", chest + Vector((0, 0, -0.25)), chest + Vector((0, 0, 0.08)), [(0.0, 0.18 * cw, 0.22 * sw), (0.7, 0.22 * cw, 0.26 * sw), (1.0, 0.18 * cw, 0.21 * sw)], 12)
        ]
        if bname != "heavy":
            vest.append(add_loft("PCollar", chest + Vector((-0.02, 0, 0.04)), chest + Vector((-0.03, 0, 0.14)), [(0.0, 0.155 * cw, 0.18 * sw), (1.0, 0.14 * cw, 0.17 * sw)], 10))
        remesh_and_assign(vest, "PVestObj", mats["top"], voxel_size=0.015, smooth_iters=3)

        # Add crisp dark arcade eyes & stern brow line under the brow ridge so portraits read unmistakably!
        m_eye = make_rgb_cel_material("PEye", "#0A0B0F", "#14161D", "#222630", "#0A0B0F")
        for ey in (-0.044 * hd, 0.044 * hd):
            eye_obj = add_ellipsoid(f"Eye_{ey}", head + Vector((0.108 * hd, ey, 0.008 * hd)), (0.020 * hd, 0.024 * hd, 0.012 * hd))
            eye_obj.data.materials.append(m_eye)

        # Dramatic front-3/4 portrait camera looking straight at fighter's face & eyes!
        cam_data = bpy.data.cameras.new("PortCam")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = 0.56
        cam = bpy.data.objects.new("PortCam", cam_data)
        bpy.context.collection.objects.link(cam)
        target = head + Vector((0.03, 0.0, -0.035))
        cam.location = target + Vector((1.45, -1.15, 0.12))
        direction = target - cam.location
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.camera = cam

        configure_render(128)
        scene = bpy.context.scene
        scene.render.filepath = str(out_dir / f"{fid}.png")
        bpy.ops.render.render(write_still=True)
        print(f"[DW-PORTRAIT] Rendered {fid}.png ({bname})")


def main() -> int:
    args = parse_args()
    if not args.skip_sprites:
        wanted = list(BUILDS.keys()) if args.builds.strip().upper() == "ALL" else [b.strip().lower() for b in args.builds.split(",") if b.strip()]
        for b in wanted:
            render_build(b, args)
    if args.portraits:
        render_portraits()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
