"""
BHARAT: OPEN WORLD — Blender 3.6 / 4.x Procedural PBR Asset Generator (.glb)
Run headless in GitHub Actions or inside Blender APK / Desktop Scripting:
  blender --background --python blender/generate_bharat_pbr_assets.py

Generates realistic multi-part beveled 3D assets with Principled BSDF PBR shaders,
procedural stone/paint bump & roughness variation, UV projection, and glTF 2.0 (.glb) export:
  - assets/buildings/jaipur_haveli.glb
  - assets/buildings/surya_pol_gate.glb
  - assets/vehicles/sedan_amber.glb
  - assets/vehicles/bike_alpha.glb
  - assets/vehicles/auto_rickshaw.glb
  - assets/characters/ragav_alpha.glb
"""

import os
import bpy
import bmesh

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_material(name, base_color, metallic=0.0, roughness=0.5, coat_weight=0.0, noise_scale=12.0, bump_strength=0.12):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat_weight

    tex_coord = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 6.0

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (max(0.05, roughness - 0.12), max(0.05, roughness - 0.12), max(0.05, roughness - 0.12), 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (min(0.98, roughness + 0.12), min(0.98, roughness + 0.12), min(0.98, roughness + 0.12), 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength

    links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_beveled_box(name, loc, dims, mat, bevel_width=0.06):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dims[0]
        v.co.y *= dims[1]
        v.co.z *= dims[2]
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel_width, segments=2, affect="EDGES")
    bm.to_mesh(mesh)
    bm.free()

    obj.location = loc
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


def export_selected_glb(rel_path):
    out_path = os.path.join(ROOT_DIR, rel_path)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
    )
    print("Exported Blender PBR GLB:", out_path)


def build_jaipur_haveli():
    clear_scene()
    pink = make_pbr_material("JaipurPinkSandstonePBR", (0.81, 0.46, 0.40), metallic=0.0, roughness=0.86, noise_scale=18.0, bump_strength=0.28)
    cream = make_pbr_material("SandstoneCreamTrimPBR", (0.93, 0.86, 0.74), metallic=0.05, roughness=0.72, noise_scale=14.0, bump_strength=0.14)
    add_beveled_box("HaveliMain", (0, 0, 5.5), (18.0, 15.0, 11.0), pink, 0.12)
    add_beveled_box("HaveliRoofTrim", (0, 0, 11.2), (18.8, 15.8, 0.7), cream, 0.08)
    add_beveled_box("ChhatriLeft", (-6.0, 5.0, 12.2), (3.2, 3.2, 2.4), pink, 0.10)
    add_beveled_box("ChhatriRight", (6.0, 5.0, 12.2), (3.2, 3.2, 2.4), pink, 0.10)
    export_selected_glb("assets/buildings/jaipur_haveli.glb")


def build_surya_pol_gate():
    clear_scene()
    pink = make_pbr_material("SuryaPolSandstonePBR", (0.84, 0.48, 0.42), metallic=0.0, roughness=0.86, noise_scale=16.0, bump_strength=0.30)
    add_beveled_box("LeftPillar", (-13.0, 0, 6.0), (6.0, 6.0, 12.0), pink, 0.15)
    add_beveled_box("RightPillar", (13.0, 0, 6.0), (6.0, 6.0, 12.0), pink, 0.15)
    add_beveled_box("ArchCrown", (0, 0, 12.2), (32.0, 6.0, 4.2), pink, 0.15)
    export_selected_glb("assets/buildings/surya_pol_gate.glb")


def build_sedan_amber():
    clear_scene()
    paint = make_pbr_material("MetallicSaffronPaintPBR", (0.86, 0.44, 0.12), metallic=0.85, roughness=0.22, coat_weight=0.9, noise_scale=40.0, bump_strength=0.02)
    glass = make_pbr_material("TintedAutoGlassPBR", (0.06, 0.09, 0.13), metallic=0.15, roughness=0.08, coat_weight=1.0, bump_strength=0.0)
    tire = make_pbr_material("TireRubberPBR", (0.07, 0.07, 0.08), metallic=0.0, roughness=0.90, noise_scale=55.0, bump_strength=0.25)

    add_beveled_box("Chassis", (0, 0, 0.62), (1.88, 4.28, 0.66), paint, 0.10)
    add_beveled_box("Cabin", (0, 0.18, 1.18), (1.56, 2.05, 0.56), glass, 0.08)
    for wx in (-0.88, 0.88):
        for wy in (-1.32, 1.32):
            add_beveled_box(f"Wheel_{wx}_{wy}", (wx, wy, 0.34), (0.28, 0.68, 0.68), tire, 0.08)
    export_selected_glb("assets/vehicles/sedan_amber.glb")


def build_bike_alpha():
    clear_scene()
    steel = make_pbr_material("MatteCarbonSteelPBR", (0.14, 0.16, 0.20), metallic=0.75, roughness=0.36, bump_strength=0.05)
    tank = make_pbr_material("AlphaTankPaintPBR", (0.86, 0.44, 0.12), metallic=0.82, roughness=0.20, coat_weight=0.9, bump_strength=0.02)
    tire = make_pbr_material("BikeTirePBR", (0.06, 0.06, 0.07), metallic=0.0, roughness=0.88, bump_strength=0.22)
    add_beveled_box("Frame", (0, 0, 0.52), (0.42, 1.85, 0.52), steel, 0.06)
    add_beveled_box("Tank", (0, -0.22, 0.86), (0.44, 0.62, 0.28), tank, 0.07)
    add_beveled_box("WheelFront", (0, -0.76, 0.32), (0.18, 0.64, 0.64), tire, 0.06)
    add_beveled_box("WheelRear", (0, 0.76, 0.32), (0.18, 0.64, 0.64), tire, 0.06)
    export_selected_glb("assets/vehicles/bike_alpha.glb")


def build_auto_rickshaw():
    clear_scene()
    green = make_pbr_material("AutoGreenBodyPBR", (0.08, 0.46, 0.22), metallic=0.45, roughness=0.35, coat_weight=0.4, bump_strength=0.04)
    yellow = make_pbr_material("AutoYellowCanopyPBR", (0.95, 0.74, 0.12), metallic=0.05, roughness=0.68, bump_strength=0.14)
    tire = make_pbr_material("AutoTirePBR", (0.07, 0.07, 0.08), metallic=0.0, roughness=0.90, bump_strength=0.22)
    add_beveled_box("LowerBody", (0, 0, 0.56), (1.38, 2.55, 0.68), green, 0.08)
    add_beveled_box("Canopy", (0, 0.12, 1.32), (1.34, 2.15, 0.86), yellow, 0.08)
    for loc in [(0, -0.98, 0.24), (-0.62, 0.82, 0.24), (0.62, 0.82, 0.24)]:
        add_beveled_box("Wheel", loc, (0.18, 0.48, 0.48), tire, 0.05)
    export_selected_glb("assets/vehicles/auto_rickshaw.glb")


def build_ragav_alpha():
    clear_scene()
    jacket = make_pbr_material("AlphaLeatherJacketPBR", (0.10, 0.11, 0.15), metallic=0.12, roughness=0.48, bump_strength=0.10)
    denim = make_pbr_material("DarkDenimPBR", (0.12, 0.15, 0.22), metallic=0.0, roughness=0.82, bump_strength=0.14)
    skin = make_pbr_material("SkinTonePBR", (0.72, 0.50, 0.37), metallic=0.0, roughness=0.62, bump_strength=0.04)
    add_beveled_box("Torso", (0, 0, 1.10), (0.50, 0.28, 0.62), jacket, 0.05)
    add_beveled_box("LegL", (-0.13, 0, 0.42), (0.20, 0.22, 0.84), denim, 0.04)
    add_beveled_box("LegR", (0.13, 0, 0.42), (0.20, 0.22, 0.84), denim, 0.04)
    add_beveled_box("Head", (0, 0, 1.58), (0.24, 0.24, 0.28), skin, 0.05)
    export_selected_glb("assets/characters/ragav_alpha.glb")


def main():
    build_jaipur_haveli()
    build_surya_pol_gate()
    build_sedan_amber()
    build_bike_alpha()
    build_auto_rickshaw()
    build_ragav_alpha()


if __name__ == "__main__":
    main()
