"""High-Poly Desert-Tan Tactical Rifle (SCAR-H style) for Blender 4.x / 5.x."""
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
    fde_metal = make_pbr("SCAR_FDEUpperPBR", (0.64, 0.50, 0.34), metallic=0.65, roughness=0.36)
    fde_poly = make_pbr("SCAR_FDETanPolymerPBR", (0.72, 0.58, 0.40), metallic=0.04, roughness=0.56)
    fde_grip = make_pbr("SCAR_SandGripPBR", (0.60, 0.47, 0.32), metallic=0.02, roughness=0.72)
    black_steel = make_pbr("SCAR_BlackBarrelPBR", (0.09, 0.095, 0.105), metallic=0.92, roughness=0.26)
    brass_bolt = make_pbr("SCAR_BoltCarrierPBR", (0.28, 0.26, 0.22), metallic=0.90, roughness=0.24)
    rubber = make_pbr("SCAR_ButtpadRubberPBR", (0.08, 0.08, 0.09), metallic=0.0, roughness=0.86)

    # Monolithic FDE Upper Receiver & Handguard + side cooling/M-LOK slots + screws
    add_box("UpperReceiver", (0.08, 0.0, 0.042), (0.56, 0.044, 0.056), fde_metal, 0.004, 4)
    add_box("EjectionPort", (0.04, -0.021, 0.044), (0.075, 0.006, 0.022), brass_bolt, 0.002, 2)
    for si in range(5):
        sx = 0.16 + si * 0.042
        add_box(f"MLOK_L_{si}", (sx, -0.022, 0.036), (0.026, 0.005, 0.012), black_steel, 0.001, 2)
        add_box(f"MLOK_R_{si}", (sx, 0.022, 0.036), (0.026, 0.005, 0.012), black_steel, 0.001, 2)
    for bi in range(6):
        bx = -0.14 + bi * 0.085
        add_cyl(f"SideBoltL_{bi}", (bx, -0.024, 0.056), (bx, -0.020, 0.056), 0.003, 0.003, 12, black_steel)
        add_cyl(f"SideBoltR_{bi}", (bx, 0.020, 0.056), (bx, 0.024, 0.056), 0.003, 0.003, 12, black_steel)

    # Full-length Top Picatinny Rail + Side/Bottom Handguard Rails
    x_pos = -0.18
    idx = 0
    while x_pos <= 0.34:
        add_box(f"TopRail_{idx}", (x_pos, 0.0, 0.073), (0.007, 0.022, 0.007), black_steel, 0.001, 2)
        x_pos += 0.013
        idx += 1
    x_pos = 0.15
    while x_pos <= 0.33:
        add_box(f"BotRail_{idx}", (x_pos, 0.0, 0.011), (0.007, 0.020, 0.006), black_steel, 0.001, 2)
        x_pos += 0.015
        idx += 1

    # Lower Polymer Receiver + Magwell + Ambi Selector + Mag Release
    add_box("LowerReceiver", (-0.04, 0.0, -0.004), (0.24, 0.038, 0.044), fde_poly, 0.004, 4)
    add_box("Magwell", (0.035, 0.0, -0.030), (0.075, 0.036, 0.038), fde_poly, 0.003, 3)
    add_cyl("SafetySelectorL", (-0.11, -0.022, 0.002), (-0.11, -0.016, 0.002), 0.007, 0.007, 16, black_steel)
    add_box("SelectorTab", (-0.102, -0.023, 0.006), (0.018, 0.005, 0.006), black_steel, 0.001, 2, rot_y=-0.4)

    # Folding Telescoping SCAR Stock + Adjustable Cheek Riser + Ribbed Rubber Buttpad
    add_box("StockHinge", (-0.195, 0.0, 0.032), (0.022, 0.042, 0.056), fde_poly, 0.004, 4)
    add_loft_y("TacticalStock", [
        (-0.42, -0.092), (-0.42, 0.048), (-0.28, 0.064), (-0.19, 0.062),
        (-0.19, 0.008), (-0.34, 0.006), (-0.37, -0.085)
    ], 0.020, 0.14, fde_poly)
    add_box("CheekRiser", (-0.27, 0.0, 0.066), (0.125, 0.036, 0.016), fde_poly, 0.004, 4)
    add_box("RubberButtpad", (-0.426, 0.0, -0.022), (0.014, 0.038, 0.145), rubber, 0.004, 4)
    for ri in range(7):
        add_box(f"ButtRib_{ri}", (-0.433, 0.0, -0.078 + ri * 0.018), (0.004, 0.032, 0.007), rubber, 0.001, 2)

    # Ergonomic Pistol Grip, Trigger Guard, Ribbed Box Magazine, Vertical Foregrip
    add_box("PistolGrip", (-0.125, 0.0, -0.068), (0.040, 0.030, 0.105), fde_grip, 0.006, 4, rot_y=-0.32)
    add_box("TriggerGuard", (-0.062, 0.0, -0.046), (0.064, 0.014, 0.005), fde_poly, 0.0015, 3)
    add_box("Trigger", (-0.066, 0.0, -0.028), (0.006, 0.006, 0.024), black_steel, 0.0015, 3, rot_y=0.22)
    add_box("StraightBoxMag", (0.034, 0.0, -0.108), (0.070, 0.028, 0.132), fde_poly, 0.003, 4)
    for mr in range(3):
        add_box(f"MagRib_{mr}", (0.014 + mr * 0.020, 0.0, -0.108), (0.008, 0.030, 0.118), fde_metal, 0.0015, 2)
    add_box("MagFloorplate", (0.034, 0.0, -0.176), (0.076, 0.032, 0.009), fde_grip, 0.002, 3)

    add_box("VerticalForegrip", (0.255, 0.0, -0.042), (0.036, 0.030, 0.092), fde_grip, 0.005, 4)
    add_box("ForegripMount", (0.255, 0.0, 0.003), (0.042, 0.034, 0.012), fde_poly, 0.002, 3)

    # Charging Handle, Flip-Up Iron Sights & 32-seg Barrel + Ported Brake
    add_cyl("ChargingStem", (0.04, -0.020, 0.042), (0.04, -0.046, 0.042), 0.005, 0.0065, 18, black_steel)
    add_box("RearFlipSight", (-0.165, 0.0, 0.090), (0.022, 0.020, 0.032), black_steel, 0.002, 3)
    add_box("FrontFlipSight", (0.335, 0.0, 0.090), (0.020, 0.020, 0.032), black_steel, 0.002, 3)
    add_cyl("GasBlock", (0.345, 0.0, 0.044), (0.382, 0.0, 0.044), 0.014, 0.013, 32, black_steel)
    add_cyl("HeavyBarrel", (0.34, 0.0, 0.034), (0.495, 0.0, 0.034), 0.0115, 0.0105, 32, black_steel)
    add_cyl("MuzzleBrakeRear", (0.495, 0.0, 0.034), (0.525, 0.0, 0.034), 0.014, 0.014, 32, black_steel)
    add_cyl("MuzzleBrakeFront", (0.525, 0.0, 0.034), (0.554, 0.0, 0.034), 0.0145, 0.013, 32, black_steel)
    print("High-Poly SCAR Tactical Rifle built cleanly!")


build()
