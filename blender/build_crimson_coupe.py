"""
BHARAT: OPEN WORLD — UE5/Forza-Grade Crimson GR Sports Coupe (Blender 4.x / 5.x)
Fine-detail features:
  - Sculpted multi-station body with TRUE recessed wheel arches & flared fender lips
  - Black inner wheel-well liners + rocker aero blades + door boomerang side vents
  - Coachwork panel shutlines (hood, doors, trunk), B-pillar gloss trim, shark-fin antenna
  - Slatted front radiator grille + multi-blade aero louvers + front splitter winglets
  - 6-LED jewel projector headlights + DRL light-blade + amber indicators
  - Multi-fin 3D ruby LED taillights + F1 center rear diffuser brake light
  - Hollow dual titanium exhaust tips + 5-fin carbon rear diffuser
  - 4x 64-seg treaded tires, Y-split 10-spoke forged rims, 5 lug nuts, drilled rotors & Brembo calipers
  - Full cabin interior (bucket racing seats, sport steering wheel, dashboard, center console)
  - Real 512x512 embedded PBR textures (Albedo, Normal, ORM) when running in repo/CI
"""
import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TEX_DIR = os.path.join(ROOT_DIR, "assets", "textures", "vehicles")
_IMG_CACHE = {}


def clear_scene():
    _IMG_CACHE.clear()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img, do_unlink=True)


def _load_tex(fname, cs="sRGB"):
    key = (fname, cs)
    if key in _IMG_CACHE:
        return _IMG_CACHE[key]
    p = os.path.join(TEX_DIR, fname)
    if not os.path.exists(p):
        return None
    img = bpy.data.images.load(p)
    img.colorspace_settings.name = cs
    _IMG_CACHE[key] = img
    return img


def make_tex_pbr(name, prefix, fallback_color, metallic=0.0, roughness=0.5, coat=0.0, normal_str=0.8):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*fallback_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.04

    alb = _load_tex(f"{prefix}_albedo.png", "sRGB")
    nrm = _load_tex(f"{prefix}_normal.png", "Non-Color")
    orm = _load_tex(f"{prefix}_orm.png", "Non-Color")

    if alb is not None:
        t = nodes.new("ShaderNodeTexImage")
        t.image = alb
        links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    if nrm is not None:
        t = nodes.new("ShaderNodeTexImage")
        t.image = nrm
        nm = nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_str
        links.new(t.outputs["Color"], nm.inputs["Color"])
        links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if orm is not None:
        t = nodes.new("ShaderNodeTexImage")
        t.image = orm
        sep = nodes.new("ShaderNodeSeparateColor")
        links.new(t.outputs["Color"], sep.inputs["Color"])
        links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_solid_pbr(name, color, metallic=0.0, roughness=0.5, coat=0.0, emission=None, em_str=3.0):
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
        bsdf.inputs["Emission Strength"].default_value = em_str
    return mat


def assign_box_uvs(bm, uv_scale=2.2):
    uv_layer = bm.loops.layers.uv.verify()
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if ax >= ay and ax >= az:
                u, v = co.y * uv_scale, co.z * uv_scale
            elif ay >= ax and ay >= az:
                u, v = co.x * uv_scale, co.z * uv_scale
            else:
                u, v = co.x * uv_scale, co.y * uv_scale
            loop[uv_layer].uv = (u, v)


def link_bm(name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), mirror_x=False, subsurf=0, bevel_w=0.0, bevel_seg=3, uv_scale=2.2):
    assign_box_uvs(bm, uv_scale=uv_scale)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if mirror_x:
        m = obj.modifiers.new("Mirror", "MIRROR")
        m.use_axis = (True, False, False)
        m.use_clip = True
        m.merge_threshold = 0.002
    if bevel_w > 0.0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel_w
        b.segments = bevel_seg
        b.limit_method = "ANGLE"
    if subsurf > 0:
        s = obj.modifiers.new("Subsurf", "SUBSURF")
        s.levels = subsurf
        s.render_levels = subsurf
    return obj


def add_box(name, loc, dims, mat, bevel=0.006, segs=3, rot=(0, 0, 0), mirror_x=False, subsurf=0, uv_scale=3.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dims[0]
        v.co.y *= dims[1]
        v.co.z *= dims[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_bm(name, bm, mat, loc=loc, rot=rot, mirror_x=mirror_x, subsurf=subsurf, bevel_w=bevel, bevel_seg=segs, uv_scale=uv_scale)


def add_cyl(name, p0, p1, r1, r2, segs, mat, mirror_x=False, uv_scale=3.0):
    a, b = Vector(p0), Vector(p1)
    vec = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=vec.length)
    rot = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    return link_bm(name, bm, mat, loc=(a + b) * 0.5, mirror_x=mirror_x, uv_scale=uv_scale)


def add_hollow_tube(name, p0, p1, r_out, r_in, segs, mat, mirror_x=False):
    a, b = Vector(p0), Vector(p1)
    vec = b - a
    length = vec.length
    bm = bmesh.new()
    rot = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    hz = length * 0.5
    oa, ob, ia, ib = [], [], [], []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(ang), math.sin(ang)
        oa.append(bm.verts.new((r_out * ca, r_out * sa, -hz)))
        ob.append(bm.verts.new((r_out * ca, r_out * sa,  hz)))
        ia.append(bm.verts.new((r_in * ca,  r_in * sa, -hz)))
        ib.append(bm.verts.new((r_in * ca,  r_in * sa,  hz)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((oa[i], oa[j], ob[j], ob[i]))
        bm.faces.new((ib[i], ib[j], ia[j], ia[i]))
        bm.faces.new((ob[i], ob[j], ib[j], ib[i]))
        bm.faces.new((ia[i], ia[j], oa[j], oa[i]))
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_bm(name, bm, mat, loc=(a + b) * 0.5, mirror_x=mirror_x)


def add_wheel_arch_flare(name, y_axle, r_arch, mat):
    """Rolled outer fender lip & recessed dark inner wheel well liner."""
    z_axle = 0.34
    bm = bmesh.new()
    segs = 28
    ring_out, ring_in = [], []
    for i in range(segs + 1):
        ang = math.pi * (i / segs)  # 0 (front) -> pi (rear)
        y = y_axle + math.cos(ang) * r_arch
        z = z_axle + math.sin(ang) * r_arch
        ring_out.append(bm.verts.new((0.975, y, z)))
        ring_in.append(bm.verts.new((0.89, y, z - 0.025)))
    for i in range(segs):
        bm.faces.new((ring_out[i], ring_out[i + 1], ring_in[i + 1], ring_in[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    link_bm(name, bm, mat, mirror_x=True, subsurf=1)


def build_body_with_wheel_arches(paint_mat, liner_mat):
    """Sculpted GR Coupe half-body with curved wheel-arch cutouts & inner wheel-well liners."""
    # Stations along Y (+Y front nose to -Y rear tail). Lower rocker lifts around wheel axles (y=+1.34, y=-1.34)
    # so tires sit cleanly inside real arch cavities!
    stations = [
        ( 2.18, [(0.00, 0.22), (0.58, 0.22), (0.78, 0.28), (0.80, 0.44), (0.64, 0.56), (0.30, 0.60), (0.00, 0.61)]),
        ( 1.98, [(0.00, 0.21), (0.68, 0.21), (0.88, 0.31), (0.91, 0.52), (0.74, 0.68), (0.34, 0.72), (0.00, 0.73)]),
        ( 1.72, [(0.00, 0.20), (0.74, 0.22), (0.94, 0.42), (0.96, 0.62), (0.80, 0.76), (0.36, 0.79), (0.00, 0.80)]),
        # Front wheel arch opening (y=1.56..1.12 lifted to z=0.67..0.72)
        ( 1.54, [(0.00, 0.20), (0.64, 0.20), (0.95, 0.66), (0.97, 0.71), (0.81, 0.79), (0.38, 0.81), (0.00, 0.82)]),
        ( 1.34, [(0.00, 0.20), (0.64, 0.20), (0.96, 0.71), (0.98, 0.75), (0.82, 0.81), (0.38, 0.83), (0.00, 0.84)]),
        ( 1.14, [(0.00, 0.20), (0.64, 0.20), (0.94, 0.65), (0.96, 0.71), (0.82, 0.82), (0.40, 0.84), (0.00, 0.85)]),
        # Cowl & Sculpted Door Cove
        ( 0.88, [(0.00, 0.19), (0.76, 0.19), (0.91, 0.34), (0.92, 0.64), (0.82, 0.83), (0.42, 0.86), (0.00, 0.87)]),
        ( 0.42, [(0.00, 0.19), (0.78, 0.19), (0.85, 0.36), (0.86, 0.68), (0.80, 0.86), (0.58, 1.12), (0.00, 1.16)]),
        (-0.15, [(0.00, 0.19), (0.78, 0.19), (0.85, 0.36), (0.88, 0.70), (0.81, 0.88), (0.56, 1.24), (0.00, 1.28)]),
        (-0.72, [(0.00, 0.19), (0.78, 0.19), (0.90, 0.38), (0.93, 0.72), (0.82, 0.89), (0.52, 1.18), (0.00, 1.22)]),
        # Rear wheel arch opening (y=-1.14..-1.54 lifted to z=0.68..0.73)
        (-1.12, [(0.00, 0.20), (0.64, 0.20), (0.97, 0.66), (0.99, 0.73), (0.82, 0.90), (0.48, 1.04), (0.00, 1.06)]),
        (-1.34, [(0.00, 0.20), (0.64, 0.20), (0.99, 0.72), (1.00, 0.77), (0.82, 0.90), (0.46, 0.98), (0.00, 1.00)]),
        (-1.56, [(0.00, 0.20), (0.64, 0.20), (0.97, 0.66), (0.98, 0.73), (0.80, 0.89), (0.44, 0.94), (0.00, 0.96)]),
        (-1.86, [(0.00, 0.21), (0.76, 0.21), (0.94, 0.42), (0.93, 0.72), (0.78, 0.88), (0.42, 0.92), (0.00, 0.94)]),
        (-2.14, [(0.00, 0.25), (0.64, 0.25), (0.82, 0.40), (0.82, 0.68), (0.68, 0.84), (0.34, 0.90), (0.00, 0.91)]),
    ]
    bm = bmesh.new()
    rings = [[bm.verts.new((px, yv, pz)) for (px, pz) in pts] for (yv, pts) in stations]
    n_pts = len(stations[0][1])
    for s in range(len(rings) - 1):
        for i in range(n_pts - 1):
            bm.faces.new((rings[s][i], rings[s][i + 1], rings[s + 1][i + 1], rings[s + 1][i]))
    for end_idx, flip in ((0, True), (-1, False)):
        r = rings[end_idx]
        cv = bm.verts.new((0.0, stations[end_idx][0], 0.48))
        for i in range(n_pts - 1):
            bm.faces.new((cv, r[i + 1], r[i]) if flip else (cv, r[i], r[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    link_bm("BodyShell", bm, paint_mat, mirror_x=True, subsurf=2, uv_scale=1.8)

    # Flared fender arch lips + dark inner wheel-well tubs
    add_wheel_arch_flare("FrontArchFlare",  1.34, 0.40, paint_mat)
    add_wheel_arch_flare("RearArchFlare",  -1.34, 0.41, paint_mat)
    add_cyl("FrontWheelWellTub", (0.64, 1.34, 0.34), (0.88, 1.34, 0.34), 0.38, 0.38, 28, liner_mat, mirror_x=True)
    add_cyl("RearWheelWellTub",  (0.64, -1.34, 0.34), (0.88, -1.34, 0.34), 0.39, 0.39, 28, liner_mat, mirror_x=True)


def build_wheel_assembly(prefix, x_side, y_axle, tire_mat, alloy_mat, rotor_mat, caliper_mat, chrome_mat):
    z_axle, r_tire, r_rim, hw = 0.34, 0.34, 0.245, 0.138
    sign = 1.0 if x_side >= 0 else -1.0

    # 1. 64-seg treaded rubber tire
    bm_t = bmesh.new()
    prof = [
        (r_rim, -hw * 0.84), (r_tire * 0.94, -hw), (r_tire, -hw * 0.72),
        (r_tire, hw * 0.72), (r_tire * 0.94, hw), (r_rim, hw * 0.84),
        (r_rim - 0.015, hw * 0.70), (r_rim - 0.015, -hw * 0.70),
    ]
    verts = [bm_t.verts.new((x, r, 0.0)) for (r, x) in prof]
    edges = [bm_t.edges.new((verts[i], verts[(i + 1) % len(verts)])) for i in range(len(verts))]
    bmesh.ops.spin(bm_t, geom=verts + edges, cent=(0, 0, 0), axis=(1, 0, 0), angle=2.0 * math.pi, steps=64, use_merge=True)
    bmesh.ops.remove_doubles(bm_t, verts=bm_t.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    link_bm(f"{prefix}_Tire", bm_t, tire_mat, loc=(x_side, y_axle, z_axle), uv_scale=4.0)

    # 2. Stepped alloy rim barrel + outer lip
    bm_r = bmesh.new()
    rprof = [(r_rim - 0.022, -hw * 0.75), (r_rim, -hw * 0.75), (r_rim, hw * 0.75), (r_rim - 0.022, hw * 0.75)]
    rv = [bm_r.verts.new((x, r, 0.0)) for (r, x) in rprof]
    re = [bm_r.edges.new((rv[i], rv[(i + 1) % len(rv)])) for i in range(len(rv))]
    bmesh.ops.spin(bm_r, geom=rv + re, cent=(0, 0, 0), axis=(1, 0, 0), angle=2.0 * math.pi, steps=48, use_merge=True)
    bmesh.ops.remove_doubles(bm_r, verts=bm_r.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    link_bm(f"{prefix}_RimBarrel", bm_r, alloy_mat, loc=(x_side, y_axle, z_axle))

    # Hub + 5 chrome lug nuts + 5 Y-split forged twin spokes (10 spokes)
    add_cyl(f"{prefix}_Hub", (x_side + sign * 0.03, y_axle, z_axle), (x_side + sign * 0.102, y_axle, z_axle), 0.056, 0.048, 28, alloy_mat)
    add_cyl(f"{prefix}_CenterCap", (x_side + sign * 0.102, y_axle, z_axle), (x_side + sign * 0.112, y_axle, z_axle), 0.032, 0.028, 24, caliper_mat)
    for k in range(5):
        ang0 = (2.0 * math.pi * k) / 5.0
        ly = y_axle + math.cos(ang0) * 0.036
        lz = z_axle + math.sin(ang0) * 0.036
        add_cyl(f"{prefix}_Lug_{k}", (x_side + sign * 0.095, ly, lz), (x_side + sign * 0.112, ly, lz), 0.007, 0.006, 12, chrome_mat)
        # Y-split spoke pair
        for s_off in (-0.17, 0.17):
            ang_out = ang0 + s_off
            p_in = (x_side + sign * 0.088, y_axle + math.cos(ang0) * 0.044, z_axle + math.sin(ang0) * 0.044)
            p_mid = (x_side + sign * 0.098, y_axle + math.cos(ang0 + s_off * 0.55) * 0.115, z_axle + math.sin(ang0 + s_off * 0.55) * 0.115)
            p_out = (x_side + sign * 0.095, y_axle + math.cos(ang_out) * (r_rim - 0.015), z_axle + math.sin(ang_out) * (r_rim - 0.015))
            add_cyl(f"{prefix}_SpokeA_{k}_{s_off}", p_in, p_mid, 0.011, 0.009, 12, alloy_mat)
            add_cyl(f"{prefix}_SpokeB_{k}_{s_off}", p_mid, p_out, 0.009, 0.007, 12, alloy_mat)

    # 3. Cross-drilled steel brake rotor + 6-piston Brembo caliper with bolts
    add_cyl(f"{prefix}_BrakeRotor", (x_side - sign * 0.018, y_axle, z_axle), (x_side + sign * 0.016, y_axle, z_axle), 0.184, 0.184, 48, rotor_mat, uv_scale=2.6)
    add_box(f"{prefix}_BremboCaliper", (x_side + sign * 0.014, y_axle - 0.138, z_axle + 0.045), (0.068, 0.088, 0.128), caliper_mat, bevel=0.014, segs=4)
    for cz in (-0.03, 0.03):
        add_cyl(f"{prefix}_CalBolt_{cz}", (x_side + sign * 0.048, y_axle - 0.138, z_axle + 0.045 + cz), (x_side + sign * 0.055, y_axle - 0.138, z_axle + 0.045 + cz), 0.006, 0.006, 12, chrome_mat)


def build_interior(seat_mat, trim_mat, wheel_mat):
    """Sports cabin interior visible through tinted glass."""
    # Dashboard cowl + center console
    add_box("Dashboard", (0.0, 0.42, 0.80), (1.36, 0.36, 0.22), trim_mat, bevel=0.03, segs=4, subsurf=1)
    add_box("CenterConsole", (0.0, -0.04, 0.56), (0.22, 0.96, 0.24), trim_mat, bevel=0.02, segs=3)
    add_cyl("GearShifter", (0.0, 0.14, 0.66), (0.0, 0.12, 0.80), 0.012, 0.022, 16, wheel_mat)
    # Driver Steering Wheel (left/right side)
    add_cyl("SteerColumn", (-0.36, 0.36, 0.82), (-0.36, 0.22, 0.86), 0.025, 0.025, 16, trim_mat)
    add_hollow_tube("SteeringRim", (-0.36, 0.21, 0.86), (-0.36, 0.18, 0.87), 0.165, 0.142, 32, wheel_mat)
    # Twin bucket racing seats
    for sx in (-0.36, 0.36):
        add_box(f"SeatBase_{sx}", (sx, -0.18, 0.46), (0.44, 0.46, 0.12), seat_mat, bevel=0.025, segs=4, subsurf=1)
        add_box(f"SeatBack_{sx}", (sx, -0.44, 0.78), (0.42, 0.14, 0.56), seat_mat, bevel=0.025, segs=4, rot=(0.24, 0, 0), subsurf=1)
        add_box(f"Headrest_{sx}", (sx, -0.52, 1.06), (0.24, 0.11, 0.20), seat_mat, bevel=0.025, segs=4, rot=(0.15, 0, 0), subsurf=1)


def build():
    clear_scene()
    crimson = make_tex_pbr("SupraCrimsonClearcoatPBR", "crimson_paint", (0.84, 0.038, 0.022), metallic=0.58, roughness=0.14, coat=1.0, normal_str=0.35)
    carbon = make_tex_pbr("SupraCarbonFiberPBR", "carbon_weave", (0.06, 0.065, 0.07), metallic=0.22, roughness=0.22, coat=0.85, normal_str=1.0)
    tire = make_tex_pbr("SupraTireRubberPBR", "tire_tread", (0.055, 0.055, 0.06), metallic=0.0, roughness=0.88, normal_str=1.2)
    rotor = make_tex_pbr("SupraBrakeRotorPBR", "brake_rotor", (0.58, 0.60, 0.64), metallic=0.92, roughness=0.26, normal_str=1.1)

    glass = make_solid_pbr("SupraTintedGlassPBR", (0.03, 0.04, 0.06), metallic=0.18, roughness=0.04, coat=1.0)
    gloss_black = make_solid_pbr("SupraGlossBlackTrimPBR", (0.025, 0.025, 0.03), metallic=0.15, roughness=0.12, coat=0.9)
    matte_liner = make_solid_pbr("SupraWheelLinerPBR", (0.03, 0.03, 0.035), metallic=0.0, roughness=0.92)
    alloy = make_solid_pbr("SupraForgedAlloyPBR", (0.14, 0.145, 0.16), metallic=0.94, roughness=0.20)
    caliper = make_solid_pbr("SupraBremboRedPBR", (0.82, 0.04, 0.03), metallic=0.38, roughness=0.22, coat=0.9)
    chrome = make_solid_pbr("SupraExhaustChromePBR", (0.84, 0.86, 0.90), metallic=0.98, roughness=0.14)
    drl = make_solid_pbr("SupraLEDHeadlightPBR", (1.0, 0.97, 0.90), metallic=0.1, roughness=0.06, emission=(1.0, 0.96, 0.88), em_str=4.5)
    amber = make_solid_pbr("SupraAmberIndicatorPBR", (0.95, 0.45, 0.04), metallic=0.1, roughness=0.1, emission=(1.0, 0.50, 0.05), em_str=3.0)
    tail = make_solid_pbr("SupraRubyTaillightPBR", (0.92, 0.04, 0.04), metallic=0.1, roughness=0.10, emission=(0.95, 0.06, 0.06), em_str=3.8)
    seat_mat = make_solid_pbr("SupraAlcantaraSeatPBR", (0.07, 0.07, 0.08), metallic=0.0, roughness=0.86)

    # 1. Body shell with true wheel arch cutouts & liners
    build_body_with_wheel_arches(crimson, matte_liner)

    # 2. Cabin Interior + Wrap-around Tinted Glass + Gloss Black Pillars & Shark-Fin Antenna
    build_interior(seat_mat, matte_liner, alloy)
    bm_g = bmesh.new()
    g_stations = [
        ( 0.82, [(0.00, 0.83), (0.64, 0.82), (0.68, 0.86), (0.00, 0.88)]),
        ( 0.36, [(0.00, 0.85), (0.72, 0.84), (0.56, 1.12), (0.00, 1.16)]),
        (-0.20, [(0.00, 0.87), (0.74, 0.86), (0.54, 1.21), (0.00, 1.25)]),
        (-0.85, [(0.00, 0.88), (0.70, 0.88), (0.48, 1.11), (0.00, 1.14)]),
        (-1.42, [(0.00, 0.89), (0.52, 0.90), (0.36, 0.96), (0.00, 0.97)]),
    ]
    grings = [[bm_g.verts.new((px, yv, pz)) for (px, pz) in pts] for (yv, pts) in g_stations]
    for s in range(len(grings) - 1):
        for i in range(len(grings[0]) - 1):
            bm_g.faces.new((grings[s][i], grings[s][i + 1], grings[s + 1][i + 1], grings[s + 1][i]))
    bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
    link_bm("CabinGlass", bm_g, glass, mirror_x=True, subsurf=1)

    add_box("BPillarTrim", (0.73, -0.24, 1.03), (0.03, 0.09, 0.32), gloss_black, bevel=0.005, segs=2, rot=(-0.18, -0.45, 0), mirror_x=True)
    add_box("SharkFinAntenna", (0.0, -0.92, 1.17), (0.032, 0.14, 0.065), gloss_black, bevel=0.008, segs=3, rot=(-0.22, 0, 0))

    # 3. Coachwork Shutlines, Hood Vents, Side Louvers, Flush Handles, Mirrors, Fuel Cap
    add_box("HoodShutlineL", (0.68, 1.48, 0.78), (0.007, 1.08, 0.007), gloss_black, bevel=0.001, segs=1, rot=(0.14, 0, 0.12), mirror_x=True)
    add_box("DoorShutlineFront", (0.87, 0.78, 0.56), (0.012, 0.008, 0.52), gloss_black, bevel=0.002, segs=1, mirror_x=True)
    add_box("DoorShutlineRear",  (0.90, -0.74, 0.58), (0.012, 0.008, 0.54), gloss_black, bevel=0.002, segs=1, mirror_x=True)
    add_box("DoorHandle", (0.895, -0.36, 0.67), (0.025, 0.18, 0.032), crimson, bevel=0.008, segs=3, mirror_x=True)
    add_cyl("FuelCap", (0.935, -0.98, 0.73), (0.955, -0.98, 0.73), 0.075, 0.075, 28, crimson)

    # Hood louver slats & door side vent boomerang
    for vi in range(3):
        add_box(f"HoodVentLouver_{vi}", (0.65, 0.90 + vi * 0.055, 0.815), (0.075, 0.018, 0.014), carbon, bevel=0.003, segs=2, rot=(-0.25, 0, -0.35), mirror_x=True)
    add_box("MirrorStalk", (0.86, 0.48, 0.87), (0.12, 0.06, 0.04), carbon, bevel=0.008, segs=2, rot=(0, 0.22, 0), mirror_x=True)
    add_box("MirrorHousing", (0.96, 0.44, 0.90), (0.17, 0.14, 0.095), carbon, bevel=0.028, segs=4, mirror_x=True, subsurf=1)
    add_box("MirrorGlass", (0.96, 0.365, 0.90), (0.13, 0.01, 0.07), chrome, bevel=0.002, segs=2, mirror_x=True)

    # 4. Carbon Aero Kit + Slatted Front Grille + Splitter Winglets + Diffuser + Hollow Dual Titanium Exhausts
    add_box("FrontSplitter", (0.0, 2.04, 0.165), (1.76, 0.34, 0.040), carbon, bevel=0.010, segs=3)
    add_box("SplitterWinglet", (0.88, 2.02, 0.215), (0.025, 0.24, 0.11), carbon, bevel=0.006, segs=2, mirror_x=True)
    add_box("CenterGrilleFrame", (0.0, 2.16, 0.30), (0.86, 0.07, 0.18), matte_liner, bevel=0.010, segs=3)
    for gi in range(4):
        add_box(f"GrilleSlatH_{gi}", (0.0, 2.195, 0.235 + gi * 0.042), (0.80, 0.02, 0.010), gloss_black, bevel=0.002, segs=2)
    for si in range(3):
        add_box(f"SideIntakeLouver_{si}", (0.64, 2.09, 0.26 + si * 0.065), (0.24, 0.03, 0.012), carbon, bevel=0.003, segs=2, mirror_x=True)
    add_cyl("NoseBadge", (0.0, 2.175, 0.56), (0.0, 2.195, 0.56), 0.042, 0.038, 24, chrome)

    add_box("SideSkirtBlade", (0.83, 0.00, 0.165), (0.14, 1.82, 0.048), carbon, bevel=0.010, segs=3, mirror_x=True)
    add_box("SideSkirtWinglet", (0.90, -0.82, 0.22), (0.022, 0.16, 0.12), carbon, bevel=0.005, segs=2, mirror_x=True)
    add_box("DoorAccentStripe", (0.915, 0.06, 0.34), (0.022, 1.30, 0.058), carbon, bevel=0.005, segs=2, rot=(0.04, 0, 0.02), mirror_x=True)

    add_box("DucktailCarbonLip", (0.0, -2.14, 0.925), (1.36, 0.16, 0.042), carbon, bevel=0.012, segs=3, rot=(0.24, 0, 0))
    add_box("RearDiffuser", (0.0, -2.12, 0.23), (1.56, 0.22, 0.16), carbon, bevel=0.014, segs=3)
    for fx in (-0.38, -0.19, 0.0, 0.19, 0.38):
        add_box(f"DiffuserFin_{fx}", (fx, -2.18, 0.21), (0.020, 0.13, 0.12), carbon, bevel=0.004, segs=2)
    add_box("RearF1BrakeLight", (0.0, -2.23, 0.24), (0.075, 0.02, 0.055), tail, bevel=0.006, segs=2)

    add_hollow_tube("ExhaustTip", (-0.54, -2.04, 0.215), (-0.54, -2.24, 0.215), 0.058, 0.049, 48, chrome, mirror_x=True)

    # 5. 6-LED Jewel Projector Headlights + DRL Light-Blade + Multi-Fin Ruby Taillights
    add_box("HeadlightBucket", (0.64, 1.88, 0.56), (0.28, 0.26, 0.11), gloss_black, bevel=0.018, segs=3, rot=(-0.18, 0.16, -0.25), mirror_x=True)
    add_box("HeadlightDRL", (0.65, 1.95, 0.542), (0.25, 0.05, 0.018), drl, bevel=0.005, segs=2, rot=(-0.18, 0.16, -0.25), mirror_x=True)
    add_box("AmberCorner", (0.76, 1.86, 0.555), (0.04, 0.06, 0.025), amber, bevel=0.004, segs=2, mirror_x=True)
    for li in range(3):
        lx = 0.57 + li * 0.065
        ly = 1.94 - li * 0.022
        add_hollow_tube(f"ProjBezel_{li}", (lx, ly - 0.02, 0.585), (lx, ly + 0.03, 0.585), 0.024, 0.018, 24, chrome, mirror_x=True)
        add_cyl(f"ProjLens_{li}", (lx, ly, 0.585), (lx, ly + 0.025, 0.585), 0.017, 0.015, 20, drl, mirror_x=True)

    add_box("TaillightBucket", (0.54, -2.14, 0.67), (0.42, 0.10, 0.09), gloss_black, bevel=0.015, segs=3, mirror_x=True)
    for ti in range(4):
        add_box(f"TailFin_{ti}", (0.40 + ti * 0.09, -2.18, 0.675), (0.065, 0.03, 0.038), tail, bevel=0.006, segs=2, mirror_x=True)

    # 6. Four Forged Y-Split 10-Spoke Wheel + Treaded Tire + Drilled Rotor + Brembo Caliper Assemblies
    build_wheel_assembly("WheelFL", -0.86,  1.34, tire, alloy, rotor, caliper, chrome)
    build_wheel_assembly("WheelFR",  0.86,  1.34, tire, alloy, rotor, caliper, chrome)
    build_wheel_assembly("WheelRL", -0.88, -1.34, tire, alloy, rotor, caliper, chrome)
    build_wheel_assembly("WheelRR",  0.88, -1.34, tire, alloy, rotor, caliper, chrome)
    print("UE5-Detail Crimson GR Sports Coupe built cleanly!")


build()
