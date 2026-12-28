"""Shared high-poly bmesh geometry, box-UV projection & UE5 PBR texture helpers for Blender 4/5."""
import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TEX_DIR = os.path.join(ROOT_DIR, "assets", "textures", "weapons")
_TEX_CACHE = {}


def clear_scene():
    _TEX_CACHE.clear()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh, do_unlink=True)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat, do_unlink=True)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img, do_unlink=True)


def _load_image(filename, colorspace="sRGB"):
    key = (filename, colorspace)
    if key in _TEX_CACHE:
        return _TEX_CACHE[key]
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        return None
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = colorspace
    _TEX_CACHE[key] = img
    return img


def make_textured_pbr(name, tex_prefix, tint=(1.0, 1.0, 1.0), metallic=0.0, roughness=0.5, coat=0.0, normal_strength=0.9):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*tint, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat

    alb_img = _load_image(f"{tex_prefix}_albedo.png", "sRGB") if tex_prefix else None
    nrm_img = _load_image(f"{tex_prefix}_normal.png", "Non-Color") if tex_prefix else None
    orm_img = _load_image(f"{tex_prefix}_orm.png", "Non-Color") if tex_prefix else None

    if alb_img is not None:
        tex_alb = nodes.new("ShaderNodeTexImage")
        tex_alb.image = alb_img
        if tint != (1.0, 1.0, 1.0):
            mix = nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs[7].default_value = (*tint, 1.0)
            links.new(tex_alb.outputs["Color"], mix.inputs[6])
            links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        else:
            links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])

    if nrm_img is not None:
        tex_nrm = nodes.new("ShaderNodeTexImage")
        tex_nrm.image = nrm_img
        nmap = nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        links.new(tex_nrm.outputs["Color"], nmap.inputs["Color"])
        links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if orm_img is not None:
        tex_orm = nodes.new("ShaderNodeTexImage")
        tex_orm.image = orm_img
        sep = nodes.new("ShaderNodeSeparateColor")
        links.new(tex_orm.outputs["Color"], sep.inputs["Color"])
        links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_solid_pbr(name, color, metallic=0.0, roughness=0.5, coat=0.0, emission=None):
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
        bsdf.inputs["Emission Strength"].default_value = 2.2
    return mat


def assign_box_uvs(bm, uv_scale=4.5):
    uv_layer = bm.loops.layers.uv.verify()
    bm.normal_update()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if ax >= ay and ax >= az:
                u, v = co.y * uv_scale, co.z * uv_scale
            elif ay >= ax and ay >= az:
                u, v = co.x * uv_scale, co.z * uv_scale
            else:
                u, v = co.x * uv_scale, co.y * uv_scale
            loop[uv_layer].uv = (u, v)


def finish_bm(name, bm, loc, mat, smooth=True, subsurf_levels=0, uv_scale=4.5):
    assign_box_uvs(bm, uv_scale=uv_scale)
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
    if subsurf_levels > 0:
        mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        mod.levels = subsurf_levels
        mod.render_levels = subsurf_levels
    return obj


def add_box(name, loc, dims, mat, bevel=0.0025, segs=4, rot_y=0.0, rot_x=0.0, subsurf=0, uv_scale=4.5):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dims[0]
        v.co.y *= dims[1]
        v.co.z *= dims[2]
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segs, affect="EDGES")
    if abs(rot_x) > 1e-4:
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(rot_x, 4, "X"), verts=bm.verts)
    if abs(rot_y) > 1e-4:
        bmesh.ops.transform(bm, matrix=Matrix.Rotation(rot_y, 4, "Y"), verts=bm.verts)
    return finish_bm(name, bm, loc, mat, True, subsurf_levels=subsurf, uv_scale=uv_scale)


def add_cyl(name, p0, p1, r1, r2, segs, mat, uv_scale=5.0):
    a, b = Vector(p0), Vector(p1)
    vec = b - a
    if vec.length < 1e-5:
        return None
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=vec.length)
    rot = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    return finish_bm(name, bm, (a + b) * 0.5, mat, True, uv_scale=uv_scale)


def add_hollow_tube(name, p0, p1, r_out, r_in, segs, mat, uv_scale=5.0):
    """True hollow tube/barrel/muzzle along p0->p1 with inner bore wall & front/back chamfer caps."""
    a, b = Vector(p0), Vector(p1)
    vec = b - a
    length = vec.length
    if length < 1e-5 or r_in >= r_out:
        return None
    bm = bmesh.new()
    rot = vec.normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
    hz = length * 0.5

    outer_a, outer_b, inner_a, inner_b = [], [], [], []
    for i in range(segs):
        ang = (2.0 * math.pi * i) / segs
        ca, sa = math.cos(ang), math.sin(ang)
        outer_a.append(bm.verts.new((r_out * ca, r_out * sa, -hz)))
        outer_b.append(bm.verts.new((r_out * ca, r_out * sa,  hz)))
        inner_a.append(bm.verts.new((r_in * ca, r_in * sa, -hz)))
        inner_b.append(bm.verts.new((r_in * ca, r_in * sa,  hz)))

    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((outer_a[i], outer_a[j], outer_b[j], outer_b[i]))
        bm.faces.new((inner_b[i], inner_b[j], inner_a[j], inner_a[i]))
        bm.faces.new((outer_b[i], outer_b[j], inner_b[j], inner_b[i]))
        bm.faces.new((inner_a[i], inner_a[j], outer_a[j], outer_a[i]))

    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish_bm(name, bm, (a + b) * 0.5, mat, True, uv_scale=uv_scale)


def add_loft_y(name, xz_poly, half_y, bevel_inset, mat, subsurf=1, uv_scale=4.5):
    bm = bmesh.new()
    n = len(xz_poly)
    cx = sum(p[0] for p in xz_poly) / n
    cz = sum(p[1] for p in xz_poly) / n

    def ring(yv, inset):
        return [bm.verts.new((cx + (px - cx) * (1.0 - inset * 0.16), yv, cz + (pz - cz) * (1.0 - inset))) for px, pz in xz_poly]

    r0 = ring(-half_y, bevel_inset)
    r1 = ring(-half_y * 0.88, bevel_inset * 0.45)
    r2 = ring(-half_y * 0.60, 0.0)
    r3 = ring(half_y * 0.60, 0.0)
    r4 = ring(half_y * 0.88, bevel_inset * 0.45)
    r5 = ring(half_y, bevel_inset)
    rings = [r0, r1, r2, r3, r4, r5]
    for s in range(5):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rings[s][i], rings[s][j], rings[s + 1][j], rings[s + 1][i]))
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish_bm(name, bm, (0, 0, 0), mat, True, subsurf_levels=subsurf, uv_scale=uv_scale)


def add_picatinny_rail(prefix, x_start, x_end, y_c, z_base, step, tooth_w, width_y, tooth_h, mat):
    """Add chamfered MIL-STD-1913 Picatinny rail base + beveled cross-slots."""
    length = max(0.01, x_end - x_start)
    add_box(f"{prefix}_Spine", ((x_start + x_end) * 0.5, y_c, z_base - 0.002), (length, width_y * 0.82, 0.004), mat, bevel=0.001, segs=2)
    x = x_start
    i = 0
    while x <= x_end:
        add_box(f"{prefix}_T{i}", (x, y_c, z_base + tooth_h * 0.5), (tooth_w, width_y, tooth_h), mat, bevel=0.0012, segs=3)
        x += step
        i += 1
