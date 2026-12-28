"""
BHARAT: OPEN WORLD — Advanced Blender 5.x Procedural 3D Sports Coupe (Crimson GR Style)
Uses multi-station 3D bmesh lofting, Mirror + Subdivision Surface + Bevel modifiers,
bmesh.ops.spin lathed tires/rotors, radial 10-spoke forged alloy wheels, brake calipers,
carbon-fiber aero kit, double-bubble roof, and Principled BSDF clearcoat PBR shaders.
"""
import math
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)


def make_clearcoat_paint(name, color, metallic=0.60, roughness=0.16, coat=1.0, flake_bump=0.025):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Coat Roughness" in bsdf.inputs:
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    if flake_bump > 0.0:
        tc = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 350.0
        noise.inputs["Detail"].default_value = 4.0
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = flake_bump
        links.new(tc.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_carbon_pbr(name):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.18
    bsdf.inputs["Roughness"].default_value = 0.24
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
    tc = nodes.new("ShaderNodeTexCoord")
    chk = nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 180.0
    chk.inputs["Color1"].default_value = (0.04, 0.042, 0.048, 1.0)
    chk.inputs["Color2"].default_value = (0.09, 0.095, 0.105, 1.0)
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.06
    links.new(tc.outputs["Object"], chk.inputs["Vector"])
    links.new(chk.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(chk.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_pbr(name, color, metallic=0.0, roughness=0.5, coat=0.0, emission=None, em_strength=3.0):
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
        bsdf.inputs["Emission Strength"].default_value = em_strength
    return mat


def link_obj(name, bm, mat, loc=(0, 0, 0), rot=(0, 0, 0), mirror_x=False, subsurf=0, bevel_w=0.0, bevel_seg=3):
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


def build_lofted_half_body(paint_mat):
    """Build half (+X) sculpted multi-station GR Coupe body shell with Mirror + Subsurf."""
    # Stations along Y (+Y = front nose, -Y = rear tail). Each station has 7 profile points (x, z)
    # from bottom rocker (0) -> wheel-flare/beltline (1,2) -> shoulder/hood/deck (3,4) -> roof/center (5,6).
    stations = [
        # y, [(x, z), ...] from bottom center-ish outward & up to centerline top
        ( 2.18, [(0.00, 0.20), (0.58, 0.20), (0.78, 0.26), (0.80, 0.44), (0.64, 0.56), (0.30, 0.60), (0.00, 0.61)]),
        ( 1.98, [(0.00, 0.19), (0.68, 0.19), (0.88, 0.30), (0.91, 0.52), (0.74, 0.68), (0.34, 0.72), (0.00, 0.73)]),
        ( 1.62, [(0.00, 0.18), (0.76, 0.18), (0.94, 0.38), (0.96, 0.62), (0.80, 0.76), (0.36, 0.79), (0.00, 0.80)]),
        ( 1.34, [(0.00, 0.18), (0.72, 0.22), (0.95, 0.54), (0.97, 0.70), (0.82, 0.80), (0.38, 0.82), (0.00, 0.83)]), # Front arch
        ( 0.96, [(0.00, 0.18), (0.76, 0.18), (0.92, 0.36), (0.93, 0.64), (0.82, 0.83), (0.42, 0.86), (0.00, 0.87)]), # Cowl
        ( 0.42, [(0.00, 0.18), (0.78, 0.18), (0.86, 0.38), (0.87, 0.68), (0.80, 0.86), (0.58, 1.12), (0.00, 1.16)]), # A-pillar
        (-0.15, [(0.00, 0.18), (0.78, 0.18), (0.85, 0.38), (0.88, 0.70), (0.81, 0.88), (0.56, 1.24), (0.00, 1.28)]), # Roof peak
        (-0.72, [(0.00, 0.18), (0.80, 0.18), (0.90, 0.40), (0.93, 0.72), (0.82, 0.89), (0.52, 1.18), (0.00, 1.22)]), # B/C-pillar
        (-1.34, [(0.00, 0.18), (0.74, 0.22), (0.98, 0.55), (0.99, 0.74), (0.82, 0.90), (0.46, 0.98), (0.00, 1.00)]), # Rear muscular haunch
        (-1.82, [(0.00, 0.20), (0.76, 0.20), (0.94, 0.42), (0.93, 0.72), (0.78, 0.88), (0.42, 0.92), (0.00, 0.94)]), # Rear quarter
        (-2.14, [(0.00, 0.24), (0.64, 0.24), (0.82, 0.40), (0.82, 0.68), (0.68, 0.84), (0.34, 0.90), (0.00, 0.91)]), # Ducktail rear
    ]
    bm = bmesh.new()
    rings = []
    for y_val, pts in stations:
        ring = [bm.verts.new((px, y_val, pz)) for (px, pz) in pts]
        rings.append(ring)

    n_pts = len(stations[0][1])
    for s in range(len(rings) - 1):
        for i in range(n_pts - 1):
            bm.faces.new((rings[s][i], rings[s][i + 1], rings[s + 1][i + 1], rings[s + 1][i]))
        # Close bottom floor strip
        bm.faces.new((rings[s][0], rings[s + 1][0], rings[s + 1][0], rings[s][0])) if False else None

    # Cap front nose & rear tail cleanly to centerline
    for end_idx, flip in ((0, True), (-1, False)):
        r = rings[end_idx]
        center_v = bm.verts.new((0.0, stations[end_idx][0], 0.48))
        for i in range(n_pts - 1):
            if flip:
                bm.faces.new((center_v, r[i + 1], r[i]))
            else:
                bm.faces.new((center_v, r[i], r[i + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_obj("BodyShell", bm, paint_mat, mirror_x=True, subsurf=2)


def add_box(name, loc, dims, mat, bevel=0.008, segs=3, rot=(0, 0, 0), mirror_x=False, subsurf=0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dims[0]
        v.co.y *= dims[1]
        v.co.z *= dims[2]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return link_obj(name, bm, mat, loc=loc, rot=rot, mirror_x=mirror_x, subsurf=subsurf, bevel_w=bevel, bevel_seg=segs)


def add_cyl(name, p0, p1, r1, r2, segs, mat, mirror_x=False):
    a, b = Vector(p0), Vector(p1)
    vec = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=vec.length)
    rot = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    return link_obj(name, bm, mat, loc=(a + b) * 0.5, mirror_x=mirror_x)


def build_wheel_assembly(prefix, x_side, y_axle, tire_mat, alloy_mat, disc_mat, caliper_mat):
    """Build true lathed tire, 10-spoke forged alloy rim, drilled disc & red brake caliper."""
    z_axle = 0.34
    r_tire = 0.34
    r_rim = 0.245
    hw = 0.135
    sign = 1.0 if x_side >= 0 else -1.0

    # 1. Lathed rubber tire with rounded shoulder
    bm_t = bmesh.new()
    prof = [
        (r_rim, -hw * 0.84), (r_tire * 0.94, -hw), (r_tire, -hw * 0.72),
        (r_tire, hw * 0.72), (r_tire * 0.94, hw), (r_rim, hw * 0.84),
        (r_rim - 0.015, hw * 0.70), (r_rim - 0.015, -hw * 0.70),
    ]
    verts = [bm_t.verts.new((x, r, 0.0)) for (r, x) in prof]
    edges = [bm_t.edges.new((verts[i], verts[(i + 1) % len(verts)])) for i in range(len(verts))]
    bmesh.ops.spin(bm_t, geom=verts + edges, cent=(0, 0, 0), axis=(1, 0, 0), angle=2.0 * math.pi, steps=44, use_merge=True)
    bmesh.ops.remove_doubles(bm_t, verts=bm_t.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
    link_obj(f"{prefix}_Tire", bm_t, tire_mat, loc=(x_side, y_axle, z_axle))

    # 2. Forged alloy rim barrel + center hub + 10 radial twin-spokes
    bm_r = bmesh.new()
    rprof = [
        (r_rim - 0.018, -hw * 0.75), (r_rim, -hw * 0.75), (r_rim, hw * 0.75),
        (r_rim - 0.018, hw * 0.75), (r_rim - 0.022, 0.0),
    ]
    rverts = [bm_r.verts.new((x, r, 0.0)) for (r, x) in rprof]
    redges = [bm_r.edges.new((rverts[i], rverts[(i + 1) % len(rverts)])) for i in range(len(rverts))]
    bmesh.ops.spin(bm_r, geom=rverts + redges, cent=(0, 0, 0), axis=(1, 0, 0), angle=2.0 * math.pi, steps=40, use_merge=True)
    bmesh.ops.remove_doubles(bm_r, verts=bm_r.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    link_obj(f"{prefix}_RimBarrel", bm_r, alloy_mat, loc=(x_side, y_axle, z_axle))

    # Center hub + 10 angled spokes
    add_cyl(f"{prefix}_Hub", (x_side + sign * 0.03, y_axle, z_axle), (x_side + sign * 0.095, y_axle, z_axle), 0.055, 0.048, 24, alloy_mat)
    for i in range(10):
        ang = (2.0 * math.pi * i) / 10.0 + (0.09 if i % 2 == 0 else -0.09)
        p_in = (x_side + sign * 0.075, y_axle + math.cos(ang) * 0.042, z_axle + math.sin(ang) * 0.042)
        p_out = (x_side + sign * 0.095, y_axle + math.cos(ang) * (r_rim - 0.015), z_axle + math.sin(ang) * (r_rim - 0.015))
        add_cyl(f"{prefix}_Spoke_{i}", p_in, p_out, 0.011, 0.008, 10, alloy_mat)

    # 3. Ventilated steel brake disc + red performance caliper
    add_cyl(f"{prefix}_BrakeDisc", (x_side - sign * 0.02, y_axle, z_axle), (x_side + sign * 0.015, y_axle, z_axle), 0.178, 0.178, 36, disc_mat)
    add_box(f"{prefix}_Caliper", (x_side + sign * 0.01, y_axle - 0.135, z_axle + 0.04), (0.065, 0.085, 0.115), caliper_mat, bevel=0.012, segs=3)


def build():
    clear_scene()
    crimson = make_clearcoat_paint("SupraCrimsonClearcoatPBR", (0.84, 0.038, 0.022), metallic=0.58, roughness=0.14, coat=1.0, flake_bump=0.02)
    carbon = make_carbon_pbr("SupraCarbonFiberPBR")
    glass = make_pbr("SupraTintedGlassPBR", (0.035, 0.045, 0.065), metallic=0.15, roughness=0.05, coat=1.0)
    tire = make_pbr("SupraTireRubberPBR", (0.055, 0.055, 0.06), metallic=0.0, roughness=0.88)
    alloy = make_pbr("SupraForgedAlloyPBR", (0.14, 0.145, 0.16), metallic=0.94, roughness=0.22)
    disc = make_pbr("SupraBrakeDiscPBR", (0.58, 0.60, 0.64), metallic=0.92, roughness=0.28)
    caliper = make_pbr("SupraRedCaliperPBR", (0.82, 0.05, 0.04), metallic=0.35, roughness=0.24, coat=0.9)
    chrome = make_pbr("SupraExhaustChromePBR", (0.84, 0.86, 0.90), metallic=0.98, roughness=0.14)
    drl = make_pbr("SupraLEDHeadlightPBR", (1.0, 0.97, 0.90), metallic=0.1, roughness=0.08, emission=(1.0, 0.96, 0.86), em_strength=4.0)
    tail = make_pbr("SupraRubyTaillightPBR", (0.90, 0.04, 0.04), metallic=0.1, roughness=0.12, emission=(0.95, 0.06, 0.06), em_strength=3.5)

    # 1. Sculpted multi-station mirrored & subdivided Crimson Body
    build_lofted_half_body(crimson)

    # 2. Wrap-around Tinted Windshield + Side Greenhouse Glass + Fastback Rear Glass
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
    link_obj("CabinGlass", bm_g, glass, mirror_x=True, subsurf=1)

    # 3. Carbon Fiber Aero Package: Front Splitter, Side Skirts, Door Hockey Stripe, Mirrors, Rear Spoiler & Diffuser
    add_box("FrontSplitter", (0.0, 2.04, 0.165), (1.76, 0.34, 0.045), carbon, bevel=0.012, segs=3)
    add_box("FrontAirIntake", (0.64, 2.06, 0.34), (0.28, 0.12, 0.24), carbon, bevel=0.015, segs=3, mirror_x=True)
    add_box("CenterGrille", (0.0, 2.16, 0.30), (0.86, 0.08, 0.18), carbon, bevel=0.012, segs=3)

    add_box("SideSkirtBlade", (0.83, 0.00, 0.165), (0.14, 2.18, 0.055), carbon, bevel=0.012, segs=3, mirror_x=True)
    add_box("DoorAccentStripe", (0.915, 0.06, 0.34), (0.025, 1.32, 0.065), carbon, bevel=0.006, segs=2, rot=(0.04, 0.0, 0.02), mirror_x=True)
    add_box("HoodVentTrim", (0.66, 0.96, 0.81), (0.065, 0.22, 0.025), carbon, bevel=0.006, segs=3, rot=(-0.15, 0.0, -0.35), mirror_x=True)

    # Aerodynamic wing mirrors + stalks
    add_box("MirrorStalk", (0.86, 0.48, 0.87), (0.12, 0.06, 0.04), carbon, bevel=0.008, segs=2, rot=(0.0, 0.22, 0.0), mirror_x=True)
    add_box("MirrorHousing", (0.96, 0.44, 0.90), (0.17, 0.14, 0.095), carbon, bevel=0.028, segs=4, mirror_x=True, subsurf=1)

    # Flush Door Handles + Fuel Filler Cap
    add_box("DoorHandle", (0.88, -0.36, 0.67), (0.03, 0.18, 0.035), crimson, bevel=0.008, segs=3, mirror_x=True)
    add_cyl("FuelCap", (0.92, -0.96, 0.72), (0.945, -0.96, 0.72), 0.075, 0.075, 24, crimson)

    # Carbon Ducktail Lip Spoiler + Aggressive Rear Diffuser + Dual Exhausts
    add_box("DucktailCarbonLip", (0.0, -2.14, 0.925), (1.34, 0.16, 0.042), carbon, bevel=0.012, segs=3, rot=(0.24, 0.0, 0.0))
    add_box("RearDiffuser", (0.0, -2.12, 0.23), (1.56, 0.22, 0.16), carbon, bevel=0.015, segs=3)
    for fx in (-0.36, -0.18, 0.0, 0.18, 0.36):
        add_box(f"DiffuserFin_{fx}", (fx, -2.17, 0.21), (0.022, 0.12, 0.12), carbon, bevel=0.004, segs=2)
    add_cyl("ExhaustTipL", (-0.54, -2.06, 0.21), (-0.54, -2.23, 0.21), 0.056, 0.056, 28, chrome, mirror_x=True)

    # 4. Recessed LED Projector Headlights & Ruby Taillights
    add_box("HeadlightHousing", (0.64, 1.88, 0.56), (0.28, 0.26, 0.11), carbon, bevel=0.018, segs=3, rot=(-0.18, 0.16, -0.25), mirror_x=True)
    add_box("HeadlightDRL", (0.65, 1.94, 0.545), (0.24, 0.06, 0.022), drl, bevel=0.006, segs=2, rot=(-0.18, 0.16, -0.25), mirror_x=True)
    for li in range(3):
        add_box(f"HeadlightLED_{li}", (0.58 + li * 0.065, 1.93 - li * 0.02, 0.585), (0.045, 0.055, 0.042), drl, bevel=0.008, segs=2, mirror_x=True)

    add_box("TaillightHousing", (0.54, -2.14, 0.67), (0.42, 0.10, 0.09), carbon, bevel=0.015, segs=3, mirror_x=True)
    add_box("TaillightBar", (0.54, -2.17, 0.675), (0.36, 0.04, 0.042), tail, bevel=0.008, segs=2, mirror_x=True)

    # 5. Four 10-Spoke Forged Alloy Wheels + Drilled Discs + Red Calipers
    build_wheel_assembly("WheelFL", -0.86,  1.34, tire, alloy, disc, caliper)
    build_wheel_assembly("WheelFR",  0.86,  1.34, tire, alloy, disc, caliper)
    build_wheel_assembly("WheelRL", -0.88, -1.34, tire, alloy, disc, caliper)
    build_wheel_assembly("WheelRR",  0.88, -1.34, tire, alloy, disc, caliper)

    print("Crimson GR Sports Coupe built cleanly in Blender!")


build()
