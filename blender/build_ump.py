"""High-Poly Black Tactical SMG (UMP-45 style) with Red-Dot Optic for Blender 4.x / 5.x."""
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


def make_pbr(name, color, metallic=0.0, roughness=0.5, coat=0.0, emission=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 2.0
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
    poly = make_pbr("UMP_MattePolymerPBR", (0.09, 0.095, 0.11), metallic=0.08, roughness=0.52)
    grip_poly = make_pbr("UMP_TexturedGripPBR", (0.065, 0.07, 0.08), metallic=0.04, roughness=0.72)
    steel = make_pbr("UMP_BoltBarrelSteelPBR", (0.20, 0.21, 0.23), metallic=0.90, roughness=0.26)
    optic_mat = make_pbr("UMP_AnodizedOpticPBR", (0.07, 0.075, 0.085), metallic=0.84, roughness=0.22)
    lens_mat = make_pbr("UMP_OpticRubyLensPBR", (0.14, 0.04, 0.06), metallic=0.2, roughness=0.05, coat=1.0, emission=(0.75, 0.12, 0.12))
    red_mark = make_pbr("UMP_SelectorRedPBR", (0.85, 0.12, 0.10), metallic=0.0, roughness=0.4)

    # Upper & Lower Polymer Receiver + Ejection Port Bolt + Receiver Pins
    add_box("UpperReceiver", (0.06, 0.0, 0.036), (0.38, 0.042, 0.054), poly, 0.005, 4)
    add_box("LowerReceiver", (-0.01, 0.0, -0.010), (0.20, 0.038, 0.044), poly, 0.004, 4)
    add_box("EjectionPortBolt", (0.08, -0.018, 0.036), (0.065, 0.010, 0.024), steel, 0.002, 3)
    for pin_x in (-0.095, -0.025, 0.055):
        add_cyl(f"Pin_{pin_x}", (pin_x, -0.022, -0.005), (pin_x, 0.022, -0.005), 0.003, 0.003, 14, steel)
    add_cyl("SafetySelector", (-0.06, -0.022, 0.002), (-0.06, 0.022, 0.002), 0.006, 0.006, 16, poly)
    add_box("FireMarking", (-0.045, -0.020, -0.004), (0.014, 0.002, 0.004), red_mark, 0.0005, 1)

    # Side & Top/Bottom Picatinny Rails
    x_pos = -0.07
    idx = 0
    while x_pos <= 0.18:
        add_box(f"TopRail_{idx}", (x_pos, 0.0, 0.065), (0.007, 0.022, 0.006), poly, 0.001, 2)
        idx += 1
        x_pos += 0.013
    x_pos = 0.11
    while x_pos <= 0.24:
        add_box(f"BotRail_{idx}", (x_pos, 0.0, 0.005), (0.007, 0.020, 0.006), poly, 0.001, 2)
        add_box(f"SideRailL_{idx}", (x_pos, -0.023, 0.028), (0.007, 0.006, 0.016), poly, 0.001, 2)
        add_box(f"SideRailR_{idx}", (x_pos, 0.023, 0.028), (0.007, 0.006, 0.016), poly, 0.001, 2)
        idx += 1
        x_pos += 0.015

    # Detailed Trijicon MRO-style Red-Dot Optic + Windage/Elevation Turrets + Ruby Lenses
    add_box("OpticMount", (0.01, 0.0, 0.080), (0.044, 0.026, 0.022), optic_mat, 0.003, 3)
    add_cyl("MountScrew", (0.01, -0.016, 0.074), (0.01, 0.016, 0.074), 0.004, 0.004, 14, steel)
    add_cyl("OpticTube", (-0.028, 0.0, 0.108), (0.048, 0.0, 0.108), 0.021, 0.024, 32, optic_mat)
    add_cyl("OpticHood", (0.036, 0.0, 0.108), (0.052, 0.0, 0.108), 0.025, 0.025, 32, optic_mat)
    add_cyl("OpticTopTurret", (0.01, 0.0, 0.125), (0.01, 0.0, 0.141), 0.012, 0.011, 24, optic_mat)
    add_cyl("OpticSideTurret", (0.01, -0.020, 0.108), (0.01, -0.030, 0.108), 0.007, 0.007, 18, optic_mat)
    add_cyl("OpticLensFront", (0.046, 0.0, 0.108), (0.050, 0.0, 0.108), 0.019, 0.019, 24, lens_mat)
    add_cyl("OpticLensRear", (-0.029, 0.0, 0.108), (-0.026, 0.0, 0.108), 0.017, 0.017, 24, lens_mat)

    # Iron Sights
    add_box("RearSight", (-0.115, 0.0, 0.072), (0.022, 0.022, 0.022), poly, 0.002, 3)
    add_box("FrontSight", (0.232, 0.0, 0.074), (0.022, 0.022, 0.028), poly, 0.002, 3)

    # Skeleton Folding Stock (4-bar hollow frame with smooth bevels)
    add_box("StockHinge", (-0.138, 0.0, 0.024), (0.026, 0.036, 0.044), poly, 0.004, 4)
    add_box("StockButtplate", (-0.375, 0.0, -0.024), (0.022, 0.034, 0.105), grip_poly, 0.004, 4)
    add_cyl("StockTopStrut", (-0.145, 0.0, 0.036), (-0.370, 0.0, 0.018), 0.011, 0.010, 20, poly)
    add_cyl("StockBotStrut", (-0.145, 0.0, 0.012), (-0.370, 0.0, -0.068), 0.010, 0.010, 20, poly)
    add_cyl("StockMidBrace", (-0.255, 0.0, 0.026), (-0.265, 0.0, -0.032), 0.009, 0.009, 18, poly)

    # Ergonomic Pistol Grip & Trigger Guard
    add_box("PistolGrip", (-0.072, 0.0, -0.062), (0.038, 0.028, 0.098), grip_poly, 0.005, 4, rot_y=-0.34)
    add_box("TriggerGuard", (-0.018, 0.0, -0.044), (0.058, 0.014, 0.005), poly, 0.0015, 3)
    add_box("Trigger", (-0.022, 0.0, -0.028), (0.006, 0.006, 0.022), steel, 0.0015, 3, rot_y=0.22)

    # High-poly 14-segment Forward-Angled Curved SMG Magazine + Ribs + Floorplate
    n_arc = 13
    front_arc = [(0.088 + 0.085 * (t ** 1.3), -0.020 - 0.175 * t) for t in [i / float(n_arc) for i in range(n_arc + 1)]]
    back_arc = [(0.044 + 0.078 * (t ** 1.3), -0.020 - 0.195 * t) for t in [i / float(n_arc) for i in range(n_arc, -1, -1)]]
    add_loft_y("SMGMagazine", front_arc + back_arc, 0.013, 0.10, poly)
    add_box("MagWindowL", (0.106, -0.014, -0.105), (0.012, 0.002, 0.095), steel, 0.0005, 2, rot_y=0.38)
    add_box("MagFloorplate", (0.148, 0.0, -0.205), (0.052, 0.029, 0.008), grip_poly, 0.002, 3, rot_y=0.38)

    # Short 32-segment Threaded Barrel & Flash Lug
    add_cyl("StubBarrel", (0.245, 0.0, 0.034), (0.298, 0.0, 0.034), 0.0105, 0.0095, 32, steel)
    add_cyl("BarrelFlange", (0.278, 0.0, 0.034), (0.292, 0.0, 0.034), 0.0125, 0.0125, 24, steel)
    print("High-Poly UMP Tactical SMG built cleanly!")


build()
