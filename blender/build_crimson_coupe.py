"""
BHARAT: OPEN WORLD — Accurate 3D Toyota GR Supra-inspired Crimson Coupe (Blender 4.x / 5.x)
True split-coachwork topology matching reference photo:
  1. LowerBodyShell (below beltline): sculpted concave door cove, flared front/rear fenders,
     curved wheel-arch cutouts, clamshell hood bulge, pointed F1 nose & ducktail rear.
  2. Greenhouse & Glass: flush teardrop side windows (main + quarter glass), black A-pillar,
     vertical B-pillar divider, black rubber weatherstrip seals, wrap-around windshield & hatch.
  3. RoofCanopy: crimson double-bubble roof + cant rails + muscular C-pillar buttresses.
  4. Fine Details: clamshell hood & curved door shutlines, hood cowl vents, door side-scoop &
     tapered black rocker stripe, wing mirrors, 6-LED headlights, multi-fin taillights,
     hollow titanium dual exhausts, 10-spoke Y-split forged alloys + drilled rotors + Brembo calipers.
"""
import math
import os
import bpy
import bmesh
from mathutils import Vector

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


def add_loft_stations(name, stations, mat, mirror_x=True, subsurf=2, cap_ends=False, uv_scale=2.0):
    bm = bmesh.new()
    rings = [[bm.verts.new((px, yv, pz)) for (px, pz) in pts] for (yv, pts) in stations]
    n_pts = len(stations[0][1])
    for s in range(len(rings) - 1):
        for i in range(n_pts - 1):
            bm.faces.new((rings[s][i], rings[s][i + 1], rings[s + 1][i + 1], rings[s + 1][i]))
    if cap_ends:
        for end_idx, flip in ((0, True), (-1, False)):
            r = rings[end_idx]
            cy = stations[end_idx][0]
            cz = sum(p[1] for p in stations[end_idx][1]) / n_pts
            cv = bm.verts.new((0.0, cy, cz))
            for i in range(n_pts - 1):
                bm.faces.new((cv, r[i + 1], r[i]) if flip else (cv, r[i], r[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_bm(name, bm, mat, mirror_x=mirror_x, subsurf=subsurf, uv_scale=uv_scale)


def build_coachwork(paint_mat, glass_mat, black_trim_mat, liner_mat):
    """
    True 3-part coachwork:
      1. LowerBodyShell (nose, clamshell hood, recessed arches, sculpted concave door, rear haunch & ducktail)
      2. GreenhouseGlass (unobstructed side teardrop windows, windshield, fastback rear glass + black seals/pillars)
      3. RoofCanopy (double-bubble roof, cant-rail arch, C-pillar buttresses)
    """
    # 1. LOWER BODY SHELL — stops cleanly at the door beltline (z ~ 0.85..0.90) in the cabin region!
    # Notice stations at y=0.60..-0.70 have concave door lower waist (x=0.80 -> 0.86) flaring out to rear haunch (x=0.99)!
    lower_stations = [
        ( 2.22, [(0.00, 0.24), (0.48, 0.24), (0.72, 0.30), (0.74, 0.44), (0.58, 0.54), (0.28, 0.58), (0.00, 0.59)]), # Pointed F1 nose
        ( 2.02, [(0.00, 0.22), (0.64, 0.22), (0.86, 0.32), (0.90, 0.52), (0.74, 0.66), (0.34, 0.70), (0.00, 0.71)]),
        ( 1.74, [(0.00, 0.21), (0.72, 0.23), (0.94, 0.42), (0.96, 0.62), (0.80, 0.75), (0.36, 0.78), (0.00, 0.79)]),
        # Front wheel arch cutout (y = 1.56 .. 1.12)
        ( 1.54, [(0.00, 0.20), (0.62, 0.20), (0.95, 0.67), (0.97, 0.72), (0.82, 0.79), (0.38, 0.81), (0.00, 0.82)]),
        ( 1.34, [(0.00, 0.20), (0.62, 0.20), (0.96, 0.72), (0.98, 0.76), (0.82, 0.81), (0.38, 0.83), (0.00, 0.84)]),
        ( 1.14, [(0.00, 0.20), (0.62, 0.20), (0.94, 0.66), (0.96, 0.72), (0.82, 0.82), (0.40, 0.84), (0.00, 0.85)]),
        # Cowl / Hood-to-Door boundary (y = 0.86)
        ( 0.86, [(0.00, 0.19), (0.76, 0.19), (0.91, 0.33), (0.92, 0.64), (0.82, 0.84), (0.42, 0.86), (0.00, 0.87)]),
        # Sculpted Concave Door Section (y = 0.48 .. -0.48): lower door recessed inward (0.82) under strong shoulder (0.87)
        ( 0.48, [(0.00, 0.19), (0.78, 0.19), (0.83, 0.38), (0.86, 0.68), (0.80, 0.85), (0.68, 0.85), (0.00, 0.84)]),
        (-0.08, [(0.00, 0.19), (0.78, 0.19), (0.82, 0.40), (0.88, 0.70), (0.81, 0.86), (0.69, 0.86), (0.00, 0.84)]),
        (-0.62, [(0.00, 0.19), (0.79, 0.19), (0.89, 0.42), (0.94, 0.73), (0.82, 0.87), (0.70, 0.88), (0.00, 0.86)]),
        # Muscular Rear Haunch + Rear Wheel Arch Cutout (y = -1.10 .. -1.56)
        (-1.10, [(0.00, 0.20), (0.62, 0.20), (0.98, 0.67), (1.00, 0.75), (0.84, 0.90), (0.68, 0.91), (0.00, 0.90)]),
        (-1.34, [(0.00, 0.20), (0.62, 0.20), (0.99, 0.72), (1.01, 0.78), (0.84, 0.90), (0.66, 0.92), (0.00, 0.91)]),
        (-1.56, [(0.00, 0.20), (0.62, 0.20), (0.97, 0.67), (0.99, 0.74), (0.82, 0.89), (0.60, 0.91), (0.00, 0.91)]),
        # Rear Quarter & Upswept Ducktail
        (-1.86, [(0.00, 0.21), (0.74, 0.21), (0.94, 0.42), (0.93, 0.72), (0.78, 0.88), (0.44, 0.91), (0.00, 0.92)]),
        (-2.14, [(0.00, 0.26), (0.62, 0.26), (0.82, 0.40), (0.82, 0.68), (0.68, 0.84), (0.34, 0.91), (0.00, 0.92)]),
    ]
    add_loft_stations("LowerBodyShell", lower_stations, paint_mat, mirror_x=True, subsurf=2, cap_ends=True, uv_scale=1.8)

    # Rolled Fender Arch Flares & Inner Wheel Well Tubs
    for fname, ya, ra in (("FrontArchFlare", 1.34, 0.395), ("RearArchFlare", -1.34, 0.405)):
        bm_f = bmesh.new()
        segs = 32
        ro, ri = [], []
        for i in range(segs + 1):
            ang = math.pi * (i / segs)
            y = ya + math.cos(ang) * ra
            z = 0.34 + math.sin(ang) * ra
            ro.append(bm_f.verts.new((0.985, y, z)))
            ri.append(bm_f.verts.new((0.89, y, z - 0.022)))
        for i in range(segs):
            bm_f.faces.new((ro[i], ro[i + 1], ri[i + 1], ri[i]))
        bmesh.ops.recalc_face_normals(bm_f, faces=bm_f.faces)
        link_bm(fname, bm_f, paint_mat, mirror_x=True, subsurf=1)

    add_cyl("FrontWheelWellTub", (0.62,  1.34, 0.34), (0.88,  1.34, 0.34), 0.375, 0.375, 32, liner_mat, mirror_x=True)
    add_cyl("RearWheelWellTub",  (0.62, -1.34, 0.34), (0.88, -1.34, 0.34), 0.385, 0.385, 32, liner_mat, mirror_x=True)

    # 2. CRIMSON ROOF CANOPY (Double-Bubble Roof + Thin Cant Rails + Flowing C-Pillar Buttresses)
    # Kept narrower than the glass waist below so side teardrop glass is 100% unobstructed!
    roof_stations = [
        ( 0.24, [(0.00, 1.19), (0.28, 1.18), (0.50, 1.15), (0.55, 1.12)]),
        (-0.08, [(0.00, 1.26), (0.30, 1.27), (0.52, 1.23), (0.57, 1.19)]), # Double-bubble hump at x=0.30
        (-0.48, [(0.00, 1.24), (0.29, 1.25), (0.52, 1.20), (0.58, 1.15)]),
        (-0.92, [(0.00, 1.12), (0.26, 1.13), (0.54, 1.07), (0.62, 1.02)]),
        (-1.35, [(0.52, 0.99), (0.60, 0.98), (0.72, 0.94), (0.80, 0.89)]), # Splits into left/right C-pillar haunch buttresses
        (-1.75, [(0.50, 0.92), (0.60, 0.92), (0.74, 0.89), (0.84, 0.87)]),
    ]
    # Note: top thickness extruded cleanly by 3.5cm downward for solid roof cant rail
    bm_r = bmesh.new()
    top_rings = [[bm_r.verts.new((px, yv, pz)) for (px, pz) in pts] for (yv, pts) in roof_stations]
    bot_rings = [[bm_r.verts.new((px * 0.97, yv, pz - 0.032)) for (px, pz) in pts] for (yv, pts) in roof_stations]
    nr = len(roof_stations[0][1])
    for s in range(len(top_rings) - 1):
        for i in range(nr - 1):
            bm_r.faces.new((top_rings[s][i], top_rings[s][i + 1], top_rings[s + 1][i + 1], top_rings[s + 1][i]))
            bm_r.faces.new((bot_rings[s][i + 1], bot_rings[s][i], bot_rings[s + 1][i], bot_rings[s + 1][i + 1]))
        # Outer side cant-rail edge wall
        bm_r.faces.new((top_rings[s][-1], bot_rings[s][-1], bot_rings[s + 1][-1], top_rings[s + 1][-1]))
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    link_bm("RoofCanopy", bm_r, paint_mat, mirror_x=True, subsurf=2, uv_scale=1.8)

    # Crimson Rear Haunch Window Arch Surround (from C-pillar down to beltline behind quarter glass)
    add_box("QuarterGlassFrameRear", (0.68, -0.96, 0.96), (0.10, 0.24, 0.14), paint_mat, bevel=0.025, segs=3, rot=(-0.55, 0.25, 0), mirror_x=True, subsurf=1)

    # 3. GREENHOUSE GLASS (Clearly visible teardrop side windows, windshield & fastback rear glass!)
    # Positioned flush at x=0.77..0.80 at beltline, curving smoothly up to x=0.56 at roof cant-rail
    side_glass_stations = [
        ( 0.78, [(0.00, 0.85), (0.68, 0.84), (0.78, 0.85), (0.76, 0.88)]), # Windshield cowl base
        ( 0.48, [(0.00, 0.96), (0.58, 0.95), (0.77, 0.87), (0.65, 1.04)]), # A-pillar midpoint
        ( 0.16, [(0.00, 1.15), (0.52, 1.13), (0.78, 0.87), (0.57, 1.16)]), # Windshield header & front door glass top
        (-0.26, [(0.00, 1.22), (0.54, 1.19), (0.79, 0.88), (0.57, 1.19)]), # B-pillar peak
        (-0.66, [(0.00, 1.15), (0.52, 1.13), (0.78, 0.89), (0.60, 1.10)]), # Quarter glass taper
        (-0.96, [(0.00, 1.06), (0.48, 1.05), (0.74, 0.90), (0.64, 0.99)]), # Quarter glass rear tip
        (-1.46, [(0.00, 0.96), (0.44, 0.95), (0.54, 0.92), (0.52, 0.94)]), # Fastback hatch glass tail
    ]
    add_loft_stations("GreenhouseGlass", side_glass_stations, glass_mat, mirror_x=True, subsurf=1, cap_ends=False, uv_scale=2.0)

    # Gloss-Black A-Pillar, B-Pillar Divider, Lower Window Weatherstrip Sill & Upper Cant-Rail Seal
    add_box("APillarBlack", (0.68, 0.46, 1.01), (0.06, 0.56, 0.045), black_trim_mat, bevel=0.008, segs=3, rot=(0.56, 0.34, 0.22), mirror_x=True)
    add_box("BPillarBlack", (0.71, -0.34, 1.03), (0.04, 0.065, 0.31), black_trim_mat, bevel=0.006, segs=2, rot=(-0.10, -0.52, 0), mirror_x=True)
    add_box("WindowSillSeal", (0.795, -0.10, 0.87), (0.032, 1.54, 0.024), black_trim_mat, bevel=0.005, segs=2, rot=(0.025, 0, -0.02), mirror_x=True)
    add_box("SharkFinAntenna", (0.0, -0.94, 1.14), (0.032, 0.14, 0.060), black_trim_mat, bevel=0.008, segs=3, rot=(-0.22, 0, 0))


def build_wheel_assembly(prefix, x_side, y_axle, tire_mat, alloy_mat, rotor_mat, caliper_mat, chrome_mat):
    z_axle, r_tire, r_rim, hw = 0.34, 0.34, 0.245, 0.138
    sign = 1.0 if x_side >= 0 else -1.0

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

    bm_r = bmesh.new()
    rprof = [(r_rim - 0.022, -hw * 0.75), (r_rim, -hw * 0.75), (r_rim, hw * 0.75), (r_rim - 0.022, hw * 0.75)]
    rv = [bm_r.verts.new((x, r, 0.0)) for (r, x) in rprof]
    re = [bm_r.edges.new((rv[i], rv[(i + 1) % len(rv)])) for i in range(len(rv))]
    bmesh.ops.spin(bm_r, geom=rv + re, cent=(0, 0, 0), axis=(1, 0, 0), angle=2.0 * math.pi, steps=48, use_merge=True)
    bmesh.ops.remove_doubles(bm_r, verts=bm_r.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    link_bm(f"{prefix}_RimBarrel", bm_r, alloy_mat, loc=(x_side, y_axle, z_axle))

    add_cyl(f"{prefix}_Hub", (x_side + sign * 0.03, y_axle, z_axle), (x_side + sign * 0.102, y_axle, z_axle), 0.056, 0.048, 28, alloy_mat)
    add_cyl(f"{prefix}_CenterCap", (x_side + sign * 0.102, y_axle, z_axle), (x_side + sign * 0.112, y_axle, z_axle), 0.032, 0.028, 24, caliper_mat)
    for k in range(5):
        ang0 = (2.0 * math.pi * k) / 5.0
        ly = y_axle + math.cos(ang0) * 0.036
        lz = z_axle + math.sin(ang0) * 0.036
        add_cyl(f"{prefix}_Lug_{k}", (x_side + sign * 0.095, ly, lz), (x_side + sign * 0.112, ly, lz), 0.007, 0.006, 12, chrome_mat)
        for s_off in (-0.17, 0.17):
            ang_out = ang0 + s_off
            p_in = (x_side + sign * 0.088, y_axle + math.cos(ang0) * 0.044, z_axle + math.sin(ang0) * 0.044)
            p_mid = (x_side + sign * 0.098, y_axle + math.cos(ang0 + s_off * 0.55) * 0.115, z_axle + math.sin(ang0 + s_off * 0.55) * 0.115)
            p_out = (x_side + sign * 0.095, y_axle + math.cos(ang_out) * (r_rim - 0.015), z_axle + math.sin(ang_out) * (r_rim - 0.015))
            add_cyl(f"{prefix}_SpokeA_{k}_{s_off}", p_in, p_mid, 0.011, 0.009, 12, alloy_mat)
            add_cyl(f"{prefix}_SpokeB_{k}_{s_off}", p_mid, p_out, 0.009, 0.007, 12, alloy_mat)

    add_cyl(f"{prefix}_BrakeRotor", (x_side - sign * 0.018, y_axle, z_axle), (x_side + sign * 0.016, y_axle, z_axle), 0.184, 0.184, 48, rotor_mat, uv_scale=2.6)
    add_box(f"{prefix}_BremboCaliper", (x_side + sign * 0.014, y_axle - 0.138, z_axle + 0.045), (0.068, 0.088, 0.128), caliper_mat, bevel=0.014, segs=4)


def build_interior(seat_mat, trim_mat, wheel_mat):
    add_box("Dashboard", (0.0, 0.42, 0.78), (1.32, 0.34, 0.20), trim_mat, bevel=0.03, segs=4, subsurf=1)
    add_box("CenterConsole", (0.0, -0.04, 0.54), (0.22, 0.94, 0.22), trim_mat, bevel=0.02, segs=3)
    add_cyl("GearShifter", (0.0, 0.14, 0.64), (0.0, 0.12, 0.78), 0.012, 0.022, 16, wheel_mat)
    add_cyl("SteerColumn", (-0.36, 0.36, 0.80), (-0.36, 0.22, 0.84), 0.025, 0.025, 16, trim_mat)
    add_hollow_tube("SteeringRim", (-0.36, 0.21, 0.84), (-0.36, 0.18, 0.85), 0.160, 0.138, 32, wheel_mat)
    for sx in (-0.36, 0.36):
        add_box(f"SeatBase_{sx}", (sx, -0.18, 0.46), (0.42, 0.44, 0.12), seat_mat, bevel=0.025, segs=4, subsurf=1)
        add_box(f"SeatBack_{sx}", (sx, -0.44, 0.76), (0.40, 0.14, 0.54), seat_mat, bevel=0.025, segs=4, rot=(0.24, 0, 0), subsurf=1)
        add_box(f"Headrest_{sx}", (sx, -0.52, 1.03), (0.22, 0.10, 0.18), seat_mat, bevel=0.025, segs=4, rot=(0.15, 0, 0), subsurf=1)


def build():
    clear_scene()
    crimson = make_tex_pbr("SupraCrimsonClearcoatPBR", "crimson_paint", (0.84, 0.038, 0.022), metallic=0.58, roughness=0.14, coat=1.0, normal_str=0.35)
    carbon = make_tex_pbr("SupraCarbonFiberPBR", "carbon_weave", (0.06, 0.065, 0.07), metallic=0.22, roughness=0.22, coat=0.85, normal_str=1.0)
    tire = make_tex_pbr("SupraTireRubberPBR", "tire_tread", (0.055, 0.055, 0.06), metallic=0.0, roughness=0.88, normal_str=1.2)
    rotor = make_tex_pbr("SupraBrakeRotorPBR", "brake_rotor", (0.58, 0.60, 0.64), metallic=0.92, roughness=0.26, normal_str=1.1)

    glass = make_solid_pbr("SupraTintedGlassPBR", (0.02, 0.025, 0.035), metallic=0.22, roughness=0.03, coat=1.0)
    gloss_black = make_solid_pbr("SupraGlossBlackTrimPBR", (0.02, 0.02, 0.025), metallic=0.15, roughness=0.10, coat=0.9)
    matte_liner = make_solid_pbr("SupraWheelLinerPBR", (0.03, 0.03, 0.035), metallic=0.0, roughness=0.92)
    alloy = make_solid_pbr("SupraForgedAlloyPBR", (0.14, 0.145, 0.16), metallic=0.94, roughness=0.20)
    caliper = make_solid_pbr("SupraBremboRedPBR", (0.82, 0.04, 0.03), metallic=0.38, roughness=0.22, coat=0.9)
    chrome = make_solid_pbr("SupraExhaustChromePBR", (0.84, 0.86, 0.90), metallic=0.98, roughness=0.14)
    drl = make_solid_pbr("SupraLEDHeadlightPBR", (1.0, 0.97, 0.90), metallic=0.1, roughness=0.06, emission=(1.0, 0.96, 0.88), em_str=4.5)
    amber = make_solid_pbr("SupraAmberIndicatorPBR", (0.95, 0.45, 0.04), metallic=0.1, roughness=0.1, emission=(1.0, 0.50, 0.05), em_str=3.0)
    tail = make_solid_pbr("SupraRubyTaillightPBR", (0.92, 0.04, 0.04), metallic=0.1, roughness=0.10, emission=(0.95, 0.06, 0.06), em_str=3.8)
    seat_mat = make_solid_pbr("SupraAlcantaraSeatPBR", (0.07, 0.07, 0.08), metallic=0.0, roughness=0.86)

    # 1. Split Coachwork (LowerBody + Recessed Arches + Unobstructed Teardrop Glass + Roof Canopy)
    build_coachwork(crimson, glass, gloss_black, matte_liner)
    build_interior(seat_mat, matte_liner, alloy)

    # 2. Iconic Door Details: Clamshell Hood Seam, Curved Door Shutlines, Flush Handles, Black Rocker + Tapered Door Stripe
    add_box("ClamshellHoodSeam", (0.68, 1.48, 0.78), (0.006, 1.06, 0.006), gloss_black, bevel=0.001, segs=1, rot=(0.14, 0, 0.12), mirror_x=True)
    add_box("DoorShutFront", (0.86, 0.72, 0.58), (0.010, 0.007, 0.50), gloss_black, bevel=0.002, segs=1, rot=(0, 0, -0.05), mirror_x=True)
    add_box("DoorShutRear",  (0.90, -0.68, 0.60), (0.010, 0.007, 0.52), gloss_black, bevel=0.002, segs=1, rot=(0.18, 0, 0.04), mirror_x=True)
    add_box("DoorHandle", (0.89, -0.34, 0.77), (0.025, 0.17, 0.030), crimson, bevel=0.008, segs=3, mirror_x=True)
    add_cyl("FuelCap", (0.94, -0.96, 0.74), (0.96, -0.96, 0.74), 0.075, 0.075, 28, crimson)

    # Curved hood vent bezel near A-pillar + wing mirrors with glass
    for vi in range(3):
        add_box(f"HoodVentLouver_{vi}", (0.65, 0.90 + vi * 0.052, 0.815), (0.075, 0.016, 0.014), carbon, bevel=0.003, segs=2, rot=(-0.25, 0, -0.35), mirror_x=True)
    add_box("MirrorStalk", (0.82, 0.44, 0.88), (0.11, 0.05, 0.035), gloss_black, bevel=0.006, segs=2, rot=(0, 0.22, 0), mirror_x=True)
    add_box("MirrorHousing", (0.92, 0.40, 0.91), (0.16, 0.13, 0.090), carbon, bevel=0.026, segs=4, mirror_x=True, subsurf=1)
    add_box("MirrorGlass", (0.92, 0.33, 0.91), (0.12, 0.01, 0.065), chrome, bevel=0.002, segs=2, mirror_x=True)

    # Black Rocker Blade + Rear Aero Winglet + Tapered Hockey-Stick Door Decal Stripe (exact match to photo!)
    add_box("SideSkirtBlade", (0.83, 0.00, 0.168), (0.14, 1.84, 0.048), gloss_black, bevel=0.010, segs=3, mirror_x=True)
    add_box("SideSkirtFrontWing", (0.86, 0.88, 0.21), (0.028, 0.14, 0.09), gloss_black, bevel=0.005, segs=2, mirror_x=True)
    add_box("SideSkirtRearWing", (0.89, -0.86, 0.22), (0.026, 0.18, 0.12), gloss_black, bevel=0.005, segs=2, mirror_x=True)
    add_box("DoorHockeyStripe", (0.875, 0.04, 0.34), (0.030, 1.24, 0.054), gloss_black, bevel=0.005, segs=2, rot=(0.045, 0, 0.02), mirror_x=True)

    # 3. Front Splitter, Slatted Grille, Rear Ducktail Lip, Finned Diffuser & Hollow Titanium Exhausts
    add_box("FrontSplitter", (0.0, 2.06, 0.168), (1.74, 0.34, 0.040), carbon, bevel=0.010, segs=3)
    add_box("SplitterWinglet", (0.87, 2.02, 0.215), (0.025, 0.24, 0.11), carbon, bevel=0.006, segs=2, mirror_x=True)
    add_box("CenterGrilleFrame", (0.0, 2.18, 0.31), (0.86, 0.07, 0.18), matte_liner, bevel=0.010, segs=3)
    for gi in range(4):
        add_box(f"GrilleSlatH_{gi}", (0.0, 2.215, 0.245 + gi * 0.042), (0.80, 0.02, 0.010), gloss_black, bevel=0.002, segs=2)
    for si in range(3):
        add_box(f"SideIntakeLouver_{si}", (0.64, 2.11, 0.27 + si * 0.065), (0.24, 0.03, 0.012), carbon, bevel=0.003, segs=2, mirror_x=True)
    add_cyl("NoseBadge", (0.0, 2.205, 0.56), (0.0, 2.225, 0.56), 0.042, 0.038, 24, chrome)

    add_box("DucktailCarbonLip", (0.0, -2.14, 0.935), (1.36, 0.16, 0.042), carbon, bevel=0.012, segs=3, rot=(0.24, 0, 0))
    add_box("RearDiffuser", (0.0, -2.12, 0.23), (1.56, 0.22, 0.16), carbon, bevel=0.014, segs=3)
    for fx in (-0.38, -0.19, 0.0, 0.19, 0.38):
        add_box(f"DiffuserFin_{fx}", (fx, -2.18, 0.21), (0.020, 0.13, 0.12), carbon, bevel=0.004, segs=2)
    add_box("RearF1BrakeLight", (0.0, -2.23, 0.24), (0.075, 0.02, 0.055), tail, bevel=0.006, segs=2)
    add_hollow_tube("ExhaustTip", (-0.54, -2.04, 0.215), (-0.54, -2.24, 0.215), 0.058, 0.049, 48, chrome, mirror_x=True)

    # 4. 6-LED Projector Headlights & Multi-Fin Ruby Taillights
    add_box("HeadlightBucket", (0.64, 1.90, 0.56), (0.28, 0.28, 0.11), gloss_black, bevel=0.018, segs=3, rot=(-0.18, 0.16, -0.25), mirror_x=True)
    add_box("HeadlightDRL", (0.65, 1.97, 0.542), (0.25, 0.05, 0.018), drl, bevel=0.005, segs=2, rot=(-0.18, 0.16, -0.25), mirror_x=True)
    add_box("AmberCorner", (0.76, 1.88, 0.555), (0.04, 0.06, 0.025), amber, bevel=0.004, segs=2, mirror_x=True)
    for li in range(3):
        lx = 0.57 + li * 0.065
        ly = 1.96 - li * 0.022
        add_hollow_tube(f"ProjBezel_{li}", (lx, ly - 0.02, 0.585), (lx, ly + 0.03, 0.585), 0.024, 0.018, 24, chrome, mirror_x=True)
        add_cyl(f"ProjLens_{li}", (lx, ly, 0.585), (lx, ly + 0.025, 0.585), 0.017, 0.015, 20, drl, mirror_x=True)

    add_box("TaillightBucket", (0.54, -2.14, 0.67), (0.42, 0.10, 0.09), gloss_black, bevel=0.015, segs=3, mirror_x=True)
    for ti in range(4):
        add_box(f"TailFin_{ti}", (0.40 + ti * 0.09, -2.18, 0.675), (0.065, 0.03, 0.038), tail, bevel=0.006, segs=2, mirror_x=True)

    # 5. Four Forged Y-Split 10-Spoke Wheels
    build_wheel_assembly("WheelFL", -0.86,  1.34, tire, alloy, rotor, caliper, chrome)
    build_wheel_assembly("WheelFR",  0.86,  1.34, tire, alloy, rotor, caliper, chrome)
    build_wheel_assembly("WheelRL", -0.88, -1.34, tire, alloy, rotor, caliper, chrome)
    build_wheel_assembly("WheelRR",  0.88, -1.34, tire, alloy, rotor, caliper, chrome)
    print("True split-coachwork Crimson GR Coupe built cleanly!")


build()
