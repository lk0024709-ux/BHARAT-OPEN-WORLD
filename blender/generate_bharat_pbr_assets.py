"""
BHARAT: OPEN WORLD — Blender 3.6 / 4.x Procedural PBR Asset Generator (bpy + bmesh)
Builds curved, lathed, arched & multi-part beveled 3D assets with Principled BSDF PBR,
clearcoat metallic car paint, emissive headlights, onion chhatri domes & smooth shading:
  - assets/buildings/jaipur_haveli.glb
  - assets/buildings/surya_pol_gate.glb
  - assets/vehicles/sedan_amber.glb
  - assets/vehicles/bike_alpha.glb
  - assets/vehicles/auto_rickshaw.glb
  - assets/characters/ragav_alpha.glb

Run headless:
  blender --background --python blender/generate_bharat_pbr_assets.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def make_pbr_material(
    name,
    base_color,
    metallic=0.0,
    roughness=0.5,
    coat_weight=0.0,
    noise_scale=12.0,
    bump_strength=0.12,
    emission_color=None,
    emission_strength=0.0,
):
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
    if emission_color and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission_color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if bump_strength > 0.0:
        tex_coord = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 6.0

        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        lo = max(0.05, roughness - 0.12)
        hi = min(0.98, roughness + 0.12)
        ramp.color_ramp.elements[0].color = (lo, lo, lo, 1.0)
        ramp.color_ramp.elements[1].position = 0.80
        ramp.color_ramp.elements[1].color = (hi, hi, hi, 1.0)

        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength

        links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _finish_mesh(name, bm, loc, mat, smooth=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = smooth
    return obj


def add_beveled_box(name, loc, dims, mat, bevel_width=0.06):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dims[0]
        v.co.y *= dims[1]
        v.co.z *= dims[2]
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel_width, segments=2, affect="EDGES")
    return _finish_mesh(name, bm, loc, mat, smooth=True)


def add_cylinder(name, p_start, p_end, r1, r2, segs, mat):
    a = Vector(p_start)
    b = Vector(p_end)
    vec = b - a
    length = vec.length
    if length < 1e-5:
        return None
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=length)
    mid = (a + b) * 0.5
    rot = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    return _finish_mesh(name, bm, mid, mat, smooth=True)


def add_lathe_z(name, loc, profile_rz, segs, mat):
    """Spin a (radius, z) profile around Blender Z-up axis."""
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0.0, z)) for (r, z) in profile_rz]
    edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
    bmesh.ops.spin(bm, geom=verts + edges, cent=(0, 0, 0), axis=(0, 0, 1), angle=2.0 * math.pi, steps=segs, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    return _finish_mesh(name, bm, loc, mat, smooth=True)


def add_wheel_x(name, loc, radius, width, segs, tire_mat, rim_mat):
    hw = width * 0.5
    rim_r = radius * 0.62
    bm = bmesh.new()
    prof = [
        (rim_r, -hw * 0.85), (radius * 0.94, -hw), (radius, -hw * 0.7),
        (radius, hw * 0.7), (radius * 0.94, hw), (rim_r, hw * 0.85),
    ]
    verts = [bm.verts.new((x, r, 0.0)) for (r, x) in prof]
    edges = [bm.edges.new((verts[i], verts[i + 1])) for i in range(len(verts) - 1)]
    bmesh.ops.spin(bm, geom=verts + edges, cent=(0, 0, 0), axis=(1, 0, 0), angle=2.0 * math.pi, steps=segs, use_merge=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    _finish_mesh(name + "_Tire", bm, loc, tire_mat, smooth=True)

    add_cylinder(
        name + "_Rim",
        (loc[0] - hw * 0.55, loc[1], loc[2]),
        (loc[0] + hw * 0.55, loc[1], loc[2]),
        rim_r, rim_r, 18, rim_mat,
    )


def add_loft_x(name, yz_poly, half_width, bevel_inset, mat):
    """Extrude closed (y_blender, z_blender) profile along X with beveled edges."""
    bm = bmesh.new()
    n = len(yz_poly)
    cy = sum(p[0] for p in yz_poly) / n
    cz = sum(p[1] for p in yz_poly) / n

    def make_ring(x_val, inset):
        ring = []
        for (py, pz) in yz_poly:
            y = cy + (py - cy) * (1.0 - inset)
            z = cz + (pz - cz) * (1.0 - inset)
            ring.append(bm.verts.new((x_val, y, z)))
        return ring

    r0 = make_ring(-half_width, bevel_inset)
    r1 = make_ring(-half_width * 0.84, 0.0)
    r2 = make_ring(half_width * 0.84, 0.0)
    r3 = make_ring(half_width, bevel_inset)
    rings = [r0, r1, r2, r3]

    for s in range(3):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rings[s][i], rings[s][j], rings[s + 1][j], rings[s + 1][i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r3)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish_mesh(name, bm, (0, 0, 0), mat, smooth=True)


def add_chhatri_dome(prefix, base_loc, radius, stone_mat, trim_mat, brass_mat):
    bx, by, bz = base_loc
    for i in range(4):
        ang = math.pi * 0.25 + i * math.pi * 0.5
        px = bx + math.cos(ang) * radius * 0.76
        py = by + math.sin(ang) * radius * 0.76
        add_cylinder(f"{prefix}_Pillar{i}", (px, py, bz), (px, py, bz + radius * 1.35), radius * 0.12, radius * 0.10, 10, stone_mat)
    add_lathe_z(f"{prefix}_Chhajja", (bx, by, bz + radius * 1.35), [
        (radius * 0.55, 0.0), (radius * 1.18, 0.05), (radius * 1.22, 0.18), (radius * 0.98, 0.28)
    ], 16, trim_mat)
    add_lathe_z(f"{prefix}_Dome", (bx, by, bz + radius * 1.62), [
        (radius * 0.94, 0.0), (radius * 1.04, radius * 0.35), (radius * 0.92, radius * 0.78),
        (radius * 0.58, radius * 1.18), (radius * 0.20, radius * 1.44), (0.0, radius * 1.56)
    ], 20, stone_mat)
    add_lathe_z(f"{prefix}_Kalash", (bx, by, bz + radius * 3.16), [
        (radius * 0.14, 0.0), (radius * 0.18, radius * 0.14), (radius * 0.06, radius * 0.32),
        (radius * 0.10, radius * 0.44), (0.01, radius * 0.70)
    ], 12, brass_mat)


def add_arch_span(name, center, half_span, spring_z, peak_z, top_z, depth_y, segs, mat):
    bm = bmesh.new()
    hy = depth_y * 0.5
    cx, cy, cz = center
    for i in range(segs):
        t0, t1 = i / segs, (i + 1) / segs
        a0, a1 = math.pi * (1.0 - t0), math.pi * (1.0 - t1)
        x0, x1 = math.cos(a0) * half_span, math.cos(a1) * half_span
        z0 = spring_z + (peak_z - spring_z) * (math.sin(a0) ** 0.82)
        z1 = spring_z + (peak_z - spring_z) * (math.sin(a1) ** 0.82)

        f0 = bm.verts.new((cx + x0, cy - hy, cz + z0))
        f1 = bm.verts.new((cx + x1, cy - hy, cz + z1))
        f2 = bm.verts.new((cx + x1, cy - hy, cz + top_z))
        f3 = bm.verts.new((cx + x0, cy - hy, cz + top_z))

        b0 = bm.verts.new((cx + x0, cy + hy, cz + z0))
        b1 = bm.verts.new((cx + x1, cy + hy, cz + z1))
        b2 = bm.verts.new((cx + x1, cy + hy, cz + top_z))
        b3 = bm.verts.new((cx + x0, cy + hy, cz + top_z))

        bm.faces.new((f0, f1, f2, f3))
        bm.faces.new((b1, b0, b3, b2))
        bm.faces.new((b0, b1, f1, f0))
        bm.faces.new((f3, f2, b2, b3))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _finish_mesh(name, bm, (0, 0, 0), mat, smooth=False)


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


def build_sedan_amber():
    clear_scene()
    paint = make_pbr_material("MetallicSaffronPaintPBR", (0.86, 0.42, 0.12), metallic=0.85, roughness=0.22, coat_weight=0.95, noise_scale=42.0, bump_strength=0.02)
    glass = make_pbr_material("TintedAutoGlassPBR", (0.06, 0.09, 0.14), metallic=0.15, roughness=0.08, coat_weight=1.0, bump_strength=0.0)
    tire = make_pbr_material("TireRubberPBR", (0.07, 0.07, 0.08), metallic=0.0, roughness=0.90, noise_scale=55.0, bump_strength=0.25)
    chrome = make_pbr_material("BrushedAlloyChromePBR", (0.82, 0.84, 0.87), metallic=0.95, roughness=0.18, bump_strength=0.02)
    head = make_pbr_material("LEDHeadlightPBR", (1.0, 0.96, 0.85), metallic=0.1, roughness=0.1, bump_strength=0.0, emission_color=(1.0, 0.94, 0.78), emission_strength=3.5)
    tail = make_pbr_material("RubyTaillightPBR", (0.85, 0.08, 0.08), metallic=0.1, roughness=0.15, bump_strength=0.0, emission_color=(0.9, 0.08, 0.08), emission_strength=2.5)

    # Note: Blender Y = forward/back, Z = up (glTF exporter converts Z-up -> Y-up)
    add_loft_x("SedanBody", [
        (2.18, 0.26), (2.16, 0.66), (1.92, 0.82), (1.02, 0.90),
        (-1.20, 0.92), (-2.10, 0.88), (-2.20, 0.72), (-2.18, 0.28),
        (-1.65, 0.24), (1.65, 0.24)
    ], 0.94, 0.10, paint)
    add_loft_x("SedanCabin", [(1.00, 0.88), (0.32, 1.36), (-0.78, 1.38), (-1.56, 0.88)], 0.78, 0.14, glass)
    add_beveled_box("MirrorL", (-1.02, 0.58, 0.98), (0.20, 0.16, 0.12), paint, 0.03)
    add_beveled_box("MirrorR", (1.02, 0.58, 0.98), (0.20, 0.16, 0.12), paint, 0.03)
    add_beveled_box("Grille", (0.0, 2.20, 0.54), (1.05, 0.06, 0.22), chrome, 0.01)
    add_beveled_box("HeadL", (-0.68, 2.18, 0.64), (0.34, 0.06, 0.12), head, 0.01)
    add_beveled_box("HeadR", (0.68, 2.18, 0.64), (0.34, 0.06, 0.12), head, 0.01)
    add_beveled_box("TailL", (-0.68, -2.19, 0.72), (0.38, 0.06, 0.12), tail, 0.01)
    add_beveled_box("TailR", (0.68, -2.19, 0.72), (0.38, 0.06, 0.12), tail, 0.01)

    for wx in (-0.88, 0.88):
        for wy in (-1.34, 1.34):
            add_wheel_x(f"Wheel_{wx}_{wy}", (wx, wy, 0.34), 0.34, 0.24, 24, tire, chrome)
    export_selected_glb("assets/vehicles/sedan_amber.glb")


def build_bike_alpha():
    clear_scene()
    frame = make_pbr_material("MatteCarbonFramePBR", (0.14, 0.16, 0.20), metallic=0.72, roughness=0.38, bump_strength=0.04)
    tank = make_pbr_material("AlphaTankPaintPBR", (0.86, 0.42, 0.12), metallic=0.82, roughness=0.20, coat_weight=0.95, bump_strength=0.02)
    tire = make_pbr_material("BikeTirePBR", (0.06, 0.06, 0.07), metallic=0.0, roughness=0.88, bump_strength=0.22)
    chrome = make_pbr_material("ChromeForkExhaustPBR", (0.84, 0.86, 0.90), metallic=0.96, roughness=0.16, bump_strength=0.02)
    head = make_pbr_material("BikeHeadlampPBR", (1.0, 0.95, 0.82), metallic=0.1, roughness=0.1, bump_strength=0.0, emission_color=(1.0, 0.92, 0.75), emission_strength=3.0)

    add_wheel_x("FrontWheel", (0, 0.74, 0.32), 0.32, 0.14, 22, tire, chrome)
    add_wheel_x("RearWheel", (0, -0.74, 0.32), 0.32, 0.14, 22, tire, chrome)
    add_cylinder("ForkL", (-0.11, 0.74, 0.32), (-0.11, 0.44, 0.98), 0.025, 0.025, 10, chrome)
    add_cylinder("ForkR", (0.11, 0.74, 0.32), (0.11, 0.44, 0.98), 0.025, 0.025, 10, chrome)
    add_cylinder("Handlebar", (-0.38, 0.42, 1.02), (0.38, 0.42, 1.02), 0.018, 0.018, 10, chrome)
    add_cylinder("Exhaust", (0.14, 0.05, 0.32), (0.18, -0.85, 0.38), 0.032, 0.052, 12, chrome)
    add_beveled_box("EngineBlock", (0, -0.02, 0.44), (0.32, 0.56, 0.34), frame, 0.04)
    add_loft_x("Seat", [(-0.06, 0.76), (-0.35, 0.82), (-0.68, 0.88), (-0.72, 0.72), (-0.08, 0.68)], 0.16, 0.14, frame)
    add_loft_x("FuelTank", [(0.44, 0.74), (0.34, 0.96), (0.14, 0.98), (-0.08, 0.82), (-0.04, 0.72)], 0.22, 0.20, tank)
    add_cylinder("Headlamp", (0, 0.52, 0.88), (0, 0.60, 0.88), 0.095, 0.085, 14, head)
    export_selected_glb("assets/vehicles/bike_alpha.glb")


def build_auto_rickshaw():
    clear_scene()
    green = make_pbr_material("AutoGreenBodyPBR", (0.07, 0.44, 0.20), metallic=0.45, roughness=0.32, coat_weight=0.45, bump_strength=0.04)
    yellow = make_pbr_material("AutoYellowCanopyPBR", (0.95, 0.74, 0.12), metallic=0.05, roughness=0.68, bump_strength=0.14)
    tire = make_pbr_material("AutoTirePBR", (0.07, 0.07, 0.08), metallic=0.0, roughness=0.90, bump_strength=0.22)
    glass = make_pbr_material("AutoWindshieldPBR", (0.10, 0.16, 0.22), metallic=0.1, roughness=0.08, bump_strength=0.0)
    head = make_pbr_material("AutoHeadlampPBR", (1.0, 0.94, 0.78), metallic=0.1, roughness=0.1, bump_strength=0.0, emission_color=(1.0, 0.9, 0.7), emission_strength=3.0)

    add_wheel_x("FrontWheel", (0, 0.96, 0.24), 0.24, 0.14, 20, tire, yellow)
    add_wheel_x("RearL", (-0.62, -0.80, 0.24), 0.24, 0.14, 20, tire, yellow)
    add_wheel_x("RearR", (0.62, -0.80, 0.24), 0.24, 0.14, 20, tire, yellow)
    add_loft_x("LowerBody", [(1.24, 0.26), (1.16, 0.86), (0.78, 0.98), (0.64, 0.88), (-1.15, 0.88), (-1.18, 0.26)], 0.68, 0.08, green)
    add_beveled_box("Windshield", (0, 0.82, 1.24), (1.12, 0.06, 0.56), glass, 0.02)
    add_loft_x("Canopy", [(0.78, 1.48), (0.45, 1.78), (-0.85, 1.82), (-1.16, 1.62), (-1.16, 0.92), (-0.98, 0.92), (-0.98, 1.64), (0.42, 1.64), (0.74, 1.42)], 0.66, 0.06, yellow)
    add_cylinder("Headlamp", (0, 1.22, 0.66), (0, 1.28, 0.66), 0.09, 0.08, 12, head)
    export_selected_glb("assets/vehicles/auto_rickshaw.glb")


def build_jaipur_haveli():
    clear_scene()
    stone = make_pbr_material("JaipurPinkSandstonePBR", (0.82, 0.47, 0.41), metallic=0.0, roughness=0.86, noise_scale=18.0, bump_strength=0.28)
    trim = make_pbr_material("SandstoneCreamTrimPBR", (0.93, 0.86, 0.74), metallic=0.04, roughness=0.74, noise_scale=14.0, bump_strength=0.14)
    wood = make_pbr_material("CarvedTeakWoodPBR", (0.26, 0.16, 0.10), metallic=0.0, roughness=0.70, noise_scale=22.0, bump_strength=0.16)
    brass = make_pbr_material("ChhatriBrassFinialPBR", (0.86, 0.68, 0.24), metallic=0.92, roughness=0.24, bump_strength=0.04)

    add_beveled_box("HaveliMain", (0, 0, 5.5), (18.0, 14.5, 11.0), stone, 0.12)
    for i in range(-2, 3):
        px = i * 3.6
        add_cylinder(f"Col{i}", (px, -8.3, 0), (px, -8.3, 3.8), 0.34, 0.28, 10, stone)
    for i in range(-2, 2):
        cx = (i + 0.5) * 3.6
        add_arch_span(f"VerandaArch{i}", (cx, -8.3, 0.0), 1.8, 2.8, 3.7, 4.2, 0.65, 8, stone)
    for idx, bx in enumerate((-5.2, 0.0, 5.2)):
        add_beveled_box(f"JharokhaBase{idx}", (bx, -7.85, 6.2), (3.2, 1.4, 0.35), trim, 0.05)
        add_beveled_box(f"JharokhaBody{idx}", (bx, -7.75, 7.8), (2.8, 1.1, 2.8), stone, 0.06)
        add_beveled_box(f"JharokhaCap{idx}", (bx, -7.95, 9.45), (3.3, 1.5, 0.40), trim, 0.05)
    add_beveled_box("RoofCornice", (0, 0, 11.25), (19.0, 15.6, 0.65), trim, 0.08)
    add_beveled_box("TeakDoor", (0, -7.28, 2.1), (3.0, 0.25, 4.2), wood, 0.04)
    add_chhatri_dome("ChhatriL", (-6.0, -4.2, 11.55), 1.75, stone, trim, brass)
    add_chhatri_dome("ChhatriR", (6.0, -4.2, 11.55), 1.75, stone, trim, brass)
    export_selected_glb("assets/buildings/jaipur_haveli.glb")


def build_surya_pol_gate():
    clear_scene()
    stone = make_pbr_material("SuryaPolSandstonePBR", (0.84, 0.48, 0.42), metallic=0.0, roughness=0.86, noise_scale=16.0, bump_strength=0.30)
    trim = make_pbr_material("SuryaPolTrimPBR", (0.94, 0.87, 0.75), metallic=0.04, roughness=0.72, noise_scale=14.0, bump_strength=0.14)
    brass = make_pbr_material("SuryaPolBrassFinialPBR", (0.88, 0.70, 0.24), metallic=0.92, roughness=0.22, bump_strength=0.04)

    add_beveled_box("TowerL", (-13.0, 0, 6.2), (6.2, 6.2, 12.4), stone, 0.14)
    add_beveled_box("TowerR", (13.0, 0, 6.2), (6.2, 6.2, 12.4), stone, 0.14)
    add_beveled_box("TowerCapL", (-13.0, 0, 12.6), (6.8, 6.8, 0.6), trim, 0.08)
    add_beveled_box("TowerCapR", (13.0, 0, 12.6), (6.8, 6.8, 0.6), trim, 0.08)
    add_arch_span("SuryaPolArch", (0.0, 0.0, 0.0), 9.9, 5.8, 9.8, 13.6, 5.6, 14, stone)
    add_beveled_box("ArchCrownTrim", (0, 0, 13.85), (20.4, 6.2, 0.65), trim, 0.08)
    add_chhatri_dome("GateChhatriL", (-13.0, 0, 12.9), 1.85, stone, trim, brass)
    add_chhatri_dome("GateChhatriR", (13.0, 0, 12.9), 1.85, stone, trim, brass)
    add_chhatri_dome("GateChhatriC", (0.0, 0, 14.15), 1.50, stone, trim, brass)
    export_selected_glb("assets/buildings/surya_pol_gate.glb")


def build_ragav_alpha():
    custom_path = os.path.join(ROOT_DIR, "assets/characters/ragav_alpha.glb")
    if os.path.exists(custom_path) and os.path.getsize(custom_path) > 100_000:
        print("Preserving custom sculpted Ragav GLB:", custom_path)
        return
    clear_scene()
    jacket = make_pbr_material("AlphaLeatherJacketPBR", (0.10, 0.11, 0.15), metallic=0.14, roughness=0.44, bump_strength=0.10)
    denim = make_pbr_material("DarkDenimPBR", (0.12, 0.15, 0.22), metallic=0.0, roughness=0.82, bump_strength=0.14)
    skin = make_pbr_material("SkinTonePBR", (0.72, 0.50, 0.37), metallic=0.0, roughness=0.58, bump_strength=0.04)
    boots = make_pbr_material("AlphaBootsHairPBR", (0.06, 0.06, 0.07), metallic=0.10, roughness=0.38, bump_strength=0.06)
    accent = make_pbr_material("AlphaSaffronTrimPBR", (0.92, 0.45, 0.12), metallic=0.35, roughness=0.35, bump_strength=0.04)

    add_cylinder("Torso", (0, 0, 0.86), (0, 0, 1.44), 0.17, 0.21, 14, jacket)
    add_cylinder("ArmL", (-0.25, 0, 1.38), (-0.31, -0.03, 0.88), 0.068, 0.052, 10, jacket)
    add_cylinder("ArmR", (0.25, 0, 1.38), (0.31, -0.03, 0.88), 0.068, 0.052, 10, jacket)
    add_cylinder("Collar", (0, 0, 1.42), (0, 0, 1.48), 0.12, 0.11, 12, accent)
    add_cylinder("LegL", (-0.11, 0, 0.86), (-0.12, 0, 0.18), 0.095, 0.072, 12, denim)
    add_cylinder("LegR", (0.11, 0, 0.86), (0.12, 0, 0.18), 0.095, 0.072, 12, denim)
    add_beveled_box("BootL", (-0.12, -0.04, 0.09), (0.13, 0.25, 0.18), boots, 0.03)
    add_beveled_box("BootR", (0.12, -0.04, 0.09), (0.13, 0.25, 0.18), boots, 0.03)
    add_cylinder("Neck", (0, 0, 1.46), (0, 0, 1.54), 0.062, 0.058, 10, skin)
    add_lathe_z("Head", (0, 0, 1.53), [(0.02, 0.0), (0.105, 0.05), (0.115, 0.13), (0.095, 0.20), (0.0, 0.23)], 14, skin)
    add_lathe_z("Hair", (0, 0.01, 1.63), [(0.105, 0.0), (0.122, 0.05), (0.10, 0.11), (0.0, 0.14)], 14, boots)
    add_beveled_box("Shades", (0, -0.11, 1.65), (0.16, 0.04, 0.045), boots, 0.01)
    export_selected_glb("assets/characters/ragav_alpha.glb")


def main():
    build_sedan_amber()
    build_bike_alpha()
    build_auto_rickshaw()
    build_jaipur_haveli()
    build_surya_pol_gate()
    build_ragav_alpha()


if __name__ == "__main__":
    main()
