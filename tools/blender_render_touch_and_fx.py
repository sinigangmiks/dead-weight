#!/usr/bin/env python3
"""
DEAD WEIGHT — Blender 5.3 3D PBR Metallic Arcade Touch Controls & Multi-Frame Combat FX Renderer.

Renders genuine 3D-lit beveled metallic arcade hardware (using Nano Banana's real
brushed-steel icon_bg_raw.png texture!) and multi-frame volumetric combat FX:
  - D-pad octagonal machined steel gate + knurled thumb puck
  - Beveled Sanwa-style metallic arcade plungers: L (cyan), K (amber), H (crimson), G (emerald), FIN (gold)
  - 4-frame incandescent starburst hit spark (row 0)
  - 4-frame electric cyan block/parry spark (row 1)
  - 4-frame billowing multi-sphere concrete dust puff (row 2)
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Tuple

import bmesh
import bpy
from mathutils import Euler, Vector

ROOT = Path(__file__).resolve().parent.parent
OUT_TOUCH = ROOT / "tools" / "raw_renders" / "_touch_3d"
OUT_FX = ROOT / "tools" / "raw_renders" / "_fx_3d"
STEEL_TEX_PATH = ROOT / "tools" / "raw_renders" / "ai_source" / "icon_bg_raw.png"


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_world_and_lights() -> None:
    world = bpy.data.worlds.new("StudioWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.04, 0.045, 0.055, 1.0)
        bg.inputs[1].default_value = 0.8

    # Warm overhead sodium key light + cool cyan rim fill
    key_data = bpy.data.lights.new("SodiumKey", "AREA")
    key_data.energy = 85.0
    key_data.color = (1.0, 0.82, 0.56)
    key_data.size = 3.2
    key_obj = bpy.data.objects.new("SodiumKey", key_data)
    key_obj.location = Vector((-1.6, -1.8, 3.8))
    key_obj.rotation_euler = Euler((0.45, -0.35, 0.0), "XYZ")
    bpy.context.collection.objects.link(key_obj)

    rim_data = bpy.data.lights.new("CyanRim", "AREA")
    rim_data.energy = 42.0
    rim_data.color = (0.45, 0.85, 1.0)
    rim_data.size = 2.8
    rim_obj = bpy.data.objects.new("CyanRim", rim_data)
    rim_obj.location = Vector((2.2, 1.6, 2.4))
    rim_obj.rotation_euler = Euler((-0.55, 0.65, 0.0), "XYZ")
    bpy.context.collection.objects.link(rim_obj)


def setup_ortho_top(res_w: int, res_h: int, ortho_scale: float = 2.35) -> None:
    scene = bpy.context.scene
    eng_items = {it.identifier for it in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in eng_items else "BLENDER_EEVEE_NEXT"
    if hasattr(scene, "eevee") and hasattr(scene.eevee, "taa_render_samples"):
        scene.eevee.taa_render_samples = 4
    scene.render.resolution_x = res_w
    scene.render.resolution_y = res_h
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"

    cam_d = bpy.data.cameras.new("TopCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = ortho_scale
    cam = bpy.data.objects.new("TopCam", cam_d)
    cam.location = Vector((0.0, 0.0, 5.0))
    cam.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
    bpy.context.collection.objects.link(cam)
    scene.camera = cam


def make_steel_mat(name: str, base_rgb: Tuple[float, float, float], metallic: float = 0.88, rough: float = 0.34, emit_str: float = 0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough
    if STEEL_TEX_PATH.is_file():
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(STEEL_TEX_PATH))
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 0.65
        mix.inputs[6].default_value = (*base_rgb, 1.0)
        nt.links.new(tex.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    if emit_str > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*base_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return mat


def make_emit_mat(name: str, rgb: Tuple[float, float, float], strength: float = 1.4) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*rgb, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def add_beveled_cyl(name: str, verts: int, radius: float, depth: float, z: float, mat, rot_z: float = 0.0, bevel_w: float = 0.05) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=(0.0, 0.0, z), rotation=(0.0, 0.0, rot_z))
    obj = bpy.context.active_object
    obj.name = name
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = bevel_w
    bev.segments = 2
    obj.data.materials.append(mat)
    return obj


def render_touch_assets() -> None:
    OUT_TOUCH.mkdir(parents=True, exist_ok=True)

    # 1. Octagonal machined steel D-pad base (160x160)
    clear_scene()
    setup_world_and_lights()
    setup_ortho_top(160, 160, 2.48)
    m_dark = make_steel_mat("DarkSteel", (0.28, 0.30, 0.34), 0.90, 0.38)
    m_rim = make_steel_mat("RimSteel", (0.64, 0.56, 0.42), 0.92, 0.28)
    m_amber = make_steel_mat("Brass", (0.94, 0.66, 0.22), 0.95, 0.22, emit_str=0.25)
    m_well = make_steel_mat("Well", (0.10, 0.11, 0.13), 0.65, 0.55)
    add_beveled_cyl("OuterOct", 8, 1.12, 0.18, 0.0, m_dark, math.pi / 8.0, 0.06)
    add_beveled_cyl("TrimRing", 8, 0.94, 0.22, 0.02, m_rim, math.pi / 8.0, 0.03)
    add_beveled_cyl("InnerWell", 24, 0.80, 0.25, 0.03, m_well, 0.0, 0.03)
    # 8 corner brass rivets + 4 directional raised steel chevrons
    for i in range(8):
        a = (i / 8.0) * math.tau + math.pi / 8.0
        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.055, location=(math.cos(a) * 1.00, math.sin(a) * 1.00, 0.12))
        bpy.context.active_object.data.materials.append(m_amber)
    for ang in (0.0, math.pi * 0.5, math.pi, math.pi * 1.5):
        bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.14, depth=0.22, location=(math.cos(ang) * 0.65, math.sin(ang) * 0.65, 0.16), rotation=(0.0, math.pi * 0.5, ang))
        c = bpy.context.active_object
        c.scale = (1.0, 0.85, 0.25)
        c.data.materials.append(m_amber)
    bpy.context.scene.render.filepath = str(OUT_TOUCH / "dpad_base.png")
    bpy.ops.render.render(write_still=True)

    # 2. Knurled metallic thumb puck (64x64)
    clear_scene()
    setup_world_and_lights()
    setup_ortho_top(64, 64, 1.85)
    m_puck = make_steel_mat("PuckSteel", (0.48, 0.50, 0.56), 0.92, 0.25)
    m_core = make_steel_mat("PuckCore", (0.95, 0.72, 0.26), 0.90, 0.20, emit_str=0.35)
    add_beveled_cyl("PuckBody", 24, 0.76, 0.26, 0.0, m_puck, 0.0, 0.07)
    add_beveled_cyl("PuckRing", 24, 0.50, 0.30, 0.02, m_core, 0.0, 0.04)
    add_beveled_cyl("PuckCenter", 24, 0.34, 0.32, 0.04, m_puck, 0.0, 0.05)
    bpy.context.scene.render.filepath = str(OUT_TOUCH / "dpad_puck.png")
    bpy.ops.render.render(write_still=True)

    # 3. 5 Beveled Sanwa-style Metallic Arcade Buttons
    specs = [
        ("btn_L", 72, (0.20, 0.68, 0.96)),
        ("btn_K", 72, (0.96, 0.68, 0.18)),
        ("btn_H", 72, (0.94, 0.26, 0.22)),
        ("btn_G", 72, (0.34, 0.86, 0.42)),
        ("btn_FIN", 80, (1.00, 0.78, 0.20)),
    ]
    for bname, res, rgb in specs:
        clear_scene()
        setup_world_and_lights()
        setup_ortho_top(res, res, 2.25)
        m_bez = make_steel_mat("BezSteel", (0.36, 0.38, 0.44), 0.94, 0.28)
        m_cap = make_steel_mat("Cap", rgb, 0.45, 0.18, emit_str=0.22)
        verts = 8 if bname == "btn_FIN" else 28
        rot_z = math.pi / 8.0 if bname == "btn_FIN" else 0.0
        add_beveled_cyl("Bezel", verts, 1.00, 0.22, 0.0, m_bez, rot_z, 0.06)
        add_beveled_cyl("CapInner", verts, 0.80, 0.28, 0.06, m_cap, rot_z, 0.08)
        # Tiny corner bezel bolts on FINISHER
        if bname == "btn_FIN":
            for i in range(8):
                a = (i / 8.0) * math.tau + math.pi / 8.0
                bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.055, location=(math.cos(a) * 0.88, math.sin(a) * 0.88, 0.14))
                bpy.context.active_object.data.materials.append(make_steel_mat("GoldBolt", (0.98, 0.80, 0.30), 0.95, 0.2))
        bpy.context.scene.render.filepath = str(OUT_TOUCH / f"{bname}.png")
        bpy.ops.render.render(write_still=True)


def render_fx_assets() -> None:
    OUT_FX.mkdir(parents=True, exist_ok=True)
    for row_name, col_main, col_core in [
        ("hit_spark", (0.96, 0.36, 0.14), (1.0, 0.96, 0.65)),
        ("block_spark", (0.20, 0.72, 1.0), (0.92, 0.98, 1.0)),
    ]:
        for fi in range(4):
            clear_scene()
            setup_ortho_top(64, 64, 2.4)
            m_out = make_emit_mat("Out", col_main, 1.25 - fi * 0.18)
            m_core = make_emit_mat("Core", col_core, 1.65 - fi * 0.25)
            sc = [0.55, 0.95, 1.15, 0.80][fi]
            # Sharp starburst rays
            n_rays = 8 if row_name == "hit_spark" else 6
            for ri in range(n_rays):
                ang = (ri / n_rays) * math.tau + fi * 0.22
                r_len = sc * (1.0 if ri % 2 == 0 else 0.65)
                r_off = 0.0 if fi < 2 else (fi - 1) * 0.28
                bpy.ops.mesh.primitive_cone_add(
                    vertices=4, radius1=0.14 * (1.15 - fi * 0.22), depth=r_len,
                    location=(math.cos(ang) * (r_len * 0.45 + r_off), math.sin(ang) * (r_len * 0.45 + r_off), 0.0),
                    rotation=(0.0, math.pi * 0.5, ang),
                )
                bpy.context.active_object.data.materials.append(m_out)
            if fi < 3:
                bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.38 * (1.0 - fi * 0.22), location=(0, 0, 0.1))
                bpy.context.active_object.data.materials.append(m_core)
            bpy.context.scene.render.filepath = str(OUT_FX / f"{row_name}_{fi}.png")
            bpy.ops.render.render(write_still=True)

    # Row 2: 4-frame concrete dust puff (3D multi-sphere cel-lit warm grey cloud!)
    for fi in range(4):
        clear_scene()
        setup_world_and_lights()
        setup_ortho_top(64, 64, 2.5)
        m_dust = make_steel_mat("Dust", (0.76 - fi * 0.06, 0.70 - fi * 0.05, 0.60 - fi * 0.04), metallic=0.0, rough=0.95)
        puffs = [
            (0.0, -0.25 + fi * 0.08, 0.42 - fi * 0.05),
            (-0.42 - fi * 0.16, -0.10 + fi * 0.12, 0.34 - fi * 0.04),
            (0.42 + fi * 0.16, -0.05 + fi * 0.10, 0.32 - fi * 0.05),
            (-0.18 - fi * 0.08, 0.26 + fi * 0.16, 0.30 - fi * 0.04),
            (0.24 + fi * 0.10, 0.22 + fi * 0.18, 0.26 - fi * 0.05),
        ]
        for px, py, pr in puffs:
            if pr > 0.08:
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=pr, location=(px, py, 0.0))
                bpy.context.active_object.data.materials.append(m_dust)
        bpy.context.scene.render.filepath = str(OUT_FX / f"dust_puff_{fi}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render_touch_assets()
    render_fx_assets()
    print("[blender_touch_fx] OK")
