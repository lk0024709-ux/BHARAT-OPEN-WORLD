"""High-Poly AK-74M / AKM Assault Rifle generator for Blender 4.x / 5.x (bpy + bmesh)."""
import math
import bpy
import bmesh
from mathutils import Matrix, Vector


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def make_pbr(name, color, metallic=0.0, roughness=0.5, coat=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    return mat


def finish_bm(name, bm, loc, mat, smooth=True):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = smooth
    return obj


def add_box(name, loc, dims, mat, bevel=0.003, segs=4, rot_y=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dims[0]
        v.co.y *= dims[1]
        v.co.z *= dims[2]
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, affect="EDGES")
    if abs(rot_y) > 1e-4:
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(rot_y, 4, "Y"), verts=bm.verts)
    return finish_bm(name, bm, loc, mat, True)


def add_cyl(name, p0, p1, r1, r2, segs, mat):
    a, b = Vector(p0), Vector(p1)
    vec = b - a
    if vec.length < 1e-5:
        return None
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=vec.length)
    rot = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    return finish_bm(name, bm, (a + b) * 0.5, mat, True)


def add_loft_y(name, xz_poly, half_y, bevel_inset, mat):
    bm = bmesh.new()
    n = len(xz_poly)
    cx = sum(p[0] for p in xz_poly) / n
    cz = sum(p[1] for p in xz_poly) / n

    def ring(yv, inset):
        return [bm.verts.new((cx + (px - cx) * (1.0 - inset * 0.16), yv, cz + (pz - cz) * (1.0 - inset))) for px, pz in xz_poly]

    r0 = ring(-half_y, bevel_inset)
    r1 = ring(-half_y * 0.85, bevel_inset * 0.35)
    r2 = ring(-half_y * 0.55, 0.0)
    r3 = ring(half_y * 0.55, 0.0)
    r4 = ring(half_y * 0.85, bevel_inset * 0.35)
    r5 = ring(half_y, bevel_inset)
    rings = [r0, r1, r2, r3, r4, r5]
    for s in range(5):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rings[s][i], rings[s][j], rings[s + 1][j], rings[s + 1][i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish_bm(name, bm, (0, 0, 0), mat, True)


def build():
    clear_scene()
    gunmetal = make_pbr("AK_GunmetalSteelPBR", (0.14, 0.145, 0.155), metallic=0.88, roughness=0.34)
    dark_steel = make_pbr("AK_DarkBoltSteelPBR", (0.08, 0.085, 0.095), metallic=0.92, roughness=0.26)
    wood = make_pbr("AK_LacqueredWoodPBR", (0.44, 0.16, 0.045), metallic=0.02, roughness=0.30, coat=0.70)
    bakelite = make_pbr("AK_BakeliteMagPBR", (0.76, 0.26, 0.04), metallic=0.02, roughness=0.34, coat=0.50)
    grip_mat = make_pbr("AK_GripBakelitePBR", (0.34, 0.11, 0.04), metallic=0.02, roughness=0.46)

    # Stamped steel receiver + ribbed top dust cover + rivets
    add_box("Receiver", (-0.01, 0.0, 0.015), (0.26, 0.036, 0.068), gunmetal, 0.004, 4)
    add_loft_y("DustCover", [(-0.14, 0.047), (-0.125, 0.078), (0.08, 0.078), (0.12, 0.056), (0.12, 0.047)], 0.017, 0.20, gunmetal)
    for rx in (-0.11, -0.07, 0.06, 0.10):
        add_cyl(f"RivetL_{rx}", (rx, -0.019, 0.022), (rx, -0.016, 0.022), 0.003, 0.003, 12, dark_steel)
        add_cyl(f"RivetR_{rx}", (rx, 0.016, 0.022), (rx, 0.019, 0.022), 0.003, 0.003, 12, dark_steel)
    for rib in range(4):
        add_box(f"DustRib_{rib}", (-0.09 + rib * 0.042, 0.0, 0.079), (0.012, 0.024, 0.004), gunmetal, 0.001, 2)

    # Selector lever & curved charging handle
    add_box("SelectorLever", (0.01, -0.021, 0.022), (0.11, 0.005, 0.014), dark_steel, 0.002, 3, rot_y=0.08)
    add_cyl("ChargingStem", (0.05, -0.017, 0.044), (0.05, -0.040, 0.044), 0.0055, 0.0075, 20, dark_steel)
    add_cyl("ChargingKnob", (0.05, -0.040, 0.044), (0.05, -0.048, 0.048), 0.0075, 0.006, 20, dark_steel)

    # Lacquered wood buttstock + lightening slot ribs + steel buttplate + sling swivel
    add_loft_y("Buttstock", [
        (-0.42, -0.092), (-0.42, 0.018), (-0.14, 0.042), (-0.14, -0.015), (-0.28, -0.042)
    ], 0.019, 0.14, wood)
    add_box("ButtstockGrooveL", (-0.31, -0.018, -0.018), (0.14, 0.005, 0.024), grip_mat, 0.002, 3, rot_y=-0.12)
    add_box("ButtstockGrooveR", (-0.31, 0.018, -0.018), (0.14, 0.005, 0.024), grip_mat, 0.002, 3, rot_y=-0.12)
    add_box("Buttplate", (-0.424, 0.0, -0.037), (0.010, 0.036, 0.112), dark_steel, 0.003, 4)
    add_cyl("SlingSwivel", (-0.38, 0.0, -0.080), (-0.38, 0.0, -0.096), 0.004, 0.004, 16, dark_steel)

    # Textured Bakelite pistol grip + trigger guard + curved trigger + mag release
    add_box("PistolGrip", (-0.105, 0.0, -0.072), (0.036, 0.028, 0.115), grip_mat, 0.006, 4, rot_y=-0.30)
    for gi in range(6):
        add_box(f"GripCheck_{gi}", (-0.098 - gi * 0.004, 0.0, -0.042 - gi * 0.013), (0.022, 0.030, 0.004), grip_mat, 0.001, 2, rot_y=-0.30)
    add_box("TriggerGuardBottom", (-0.042, 0.0, -0.052), (0.062, 0.014, 0.004), gunmetal, 0.0015, 3)
    add_box("TriggerGuardFront", (-0.012, 0.0, -0.034), (0.005, 0.014, 0.038), gunmetal, 0.0015, 3)
    add_box("Trigger", (-0.048, 0.0, -0.032), (0.006, 0.006, 0.026), dark_steel, 0.0015, 3, rot_y=0.25)
    add_box("MagCatch", (-0.004, 0.0, -0.026), (0.010, 0.016, 0.022), dark_steel, 0.002, 2)

    # High-poly curved Bakelite 30-round magazine (16-segment smooth arc + floorplate)
    n_arc = 15
    front_arc = [(0.072 + 0.098 * (t ** 1.6), -0.018 - 0.215 * t) for t in [i / float(n_arc) for i in range(n_arc + 1)]]
    back_arc = [(0.006 + 0.088 * (t ** 1.6), -0.018 - 0.200 * t) for t in [i / float(n_arc) for i in range(n_arc, -1, -1)]]
    add_loft_y("BakeliteMagazine", front_arc + back_arc, 0.014, 0.10, bakelite)
    add_box("MagFloorplate", (0.138, 0.0, -0.228), (0.074, 0.031, 0.008), dark_steel, 0.002, 3, rot_y=0.22)

    # Wooden lower + upper handguard with palm swell ridges
    add_loft_y("LowerHandguard", [(0.12, -0.018), (0.12, 0.038), (0.28, 0.036), (0.295, 0.018), (0.26, -0.018)], 0.020, 0.16, wood)
    add_loft_y("UpperHandguard", [(0.125, 0.042), (0.125, 0.070), (0.275, 0.068), (0.275, 0.042)], 0.016, 0.20, wood)
    add_box("HandguardGrooveL", (0.20, -0.020, 0.012), (0.11, 0.004, 0.016), grip_mat, 0.001, 2)
    add_box("HandguardGrooveR", (0.20, 0.020, 0.012), (0.11, 0.004, 0.016), grip_mat, 0.001, 2)

    # Rear sight, gas tube, 32-segment barrel, cleaning rod, front sight tower & ported AK-74 muzzle brake
    add_box("RearSightBlock", (0.125, 0.0, 0.068), (0.044, 0.024, 0.026), gunmetal, 0.003, 3)
    add_box("RearSightLeaf", (0.132, 0.0, 0.083), (0.034, 0.014, 0.006), dark_steel, 0.0015, 2)
    add_cyl("GasTube", (0.27, 0.0, 0.056), (0.37, 0.0, 0.056), 0.010, 0.010, 32, gunmetal)
    add_cyl("GasBlock", (0.352, 0.0, 0.044), (0.382, 0.0, 0.044), 0.014, 0.013, 32, gunmetal)
    add_cyl("MainBarrel", (0.11, 0.0, 0.032), (0.505, 0.0, 0.032), 0.0105, 0.0095, 32, dark_steel)
    add_cyl("CleaningRod", (0.28, 0.0, 0.014), (0.468, 0.0, 0.014), 0.0034, 0.0034, 16, gunmetal)
    add_box("FrontSightBase", (0.472, 0.0, 0.048), (0.024, 0.016, 0.034), gunmetal, 0.002, 3)
    add_box("FrontSightHoodL", (0.472, -0.007, 0.072), (0.014, 0.003, 0.020), gunmetal, 0.001, 2)
    add_box("FrontSightHoodR", (0.472, 0.007, 0.072), (0.014, 0.003, 0.020), gunmetal, 0.001, 2)
    add_cyl("FrontSightPin", (0.472, 0.0, 0.062), (0.472, 0.0, 0.078), 0.0015, 0.001, 12, dark_steel)
    add_cyl("MuzzleBrakeRear", (0.505, 0.0, 0.032), (0.542, 0.0, 0.032), 0.0135, 0.0135, 32, dark_steel)
    add_cyl("MuzzleBrakeFront", (0.542, 0.0, 0.032), (0.572, 0.0, 0.032), 0.0145, 0.0125, 32, dark_steel)
    add_cyl("MuzzleCrownRing", (0.538, 0.0, 0.032), (0.544, 0.0, 0.032), 0.015, 0.015, 32, gunmetal)
    print("High-Poly AK-74 built cleanly!")


build()
