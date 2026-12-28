#!/usr/bin/env python3
"""
Puts TVS Jupiter (scooter_jupiter.glb) into the live Blender 5.3 scene over MCP Bridge,
textures every surface cleanly inside Blender using Principled BSDF PBR shaders:
- Razor-sharp 1024x768 side-projected PBR maps (Albedo, Normal, ORM) on side body panels
- Midnight Metallic Blue automotive paint with clearcoat on front/top/rear panels
- Textured Charcoal Seat Leather, Brushed Silver Grab Rail, Matte Black Polymer inner
  leg-shield / handlebar dash / mirrors / floorboard, Black Alloy rims, Tire Rubber,
  and realistic Headlamp & Ruby Taillight lenses.
Sets 3-point studio lighting + Material Preview viewport and exports clean PBR GLB.
"""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import blender_bridge as bb


def push_image_to_blender(host: str, port: int, img_path: pathlib.Path, img_name: str, colorspace: str) -> bool:
    raw = img_path.read_bytes()
    remote = f"antigem_{img_name}"
    if not bb.upload_bytes_to_blender(host, port, remote, raw):
        return False
    code = f"""
import os, tempfile, bpy
p = os.path.join(tempfile.gettempdir(), {remote!r})
old = bpy.data.images.get({img_name!r})
if old:
    bpy.data.images.remove(old)
img = bpy.data.images.load(p, check_existing=False)
img.name = {img_name!r}
try:
    img.colorspace_settings.name = {colorspace!r}
except Exception:
    pass
img.pack()
if os.path.exists(p):
    os.remove(p)
print("PACKED_IMAGE:", img.name, list(img.size))
"""
    r = bb.send_command(host, port, {"action": "execute_blender_code", "params": {"code": code}}, timeout=30.0)
    if not r.get("ok"):
        print("Image push failed:", json.dumps(r, indent=2), file=sys.stderr)
        return False
    print(r.get("result", {}).get("stdout", "").strip())
    return True


def setup_blender_pbr(host: str, port: int) -> bool:
    code = r"""
import math
import bpy
from mathutils import Vector

obj = next((o for o in bpy.data.objects if o.type == 'MESH' and 'jupiter' in o.name.lower()), None)
if obj is None:
    obj = next((o for o in bpy.data.objects if o.type == 'MESH'), None)
if obj is None:
    raise RuntimeError("No scooter mesh found in Blender scene")

bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.context.view_layer.objects.active = obj

for poly in obj.data.polygons:
    poly.use_smooth = True

if "UVSide" in obj.data.uv_layers:
    uv_name = "UVSide"
elif "UVMap" in obj.data.uv_layers:
    uv_name = "UVMap"
else:
    raise RuntimeError("Missing UV layer on scooter_jupiter")

uv_layer = obj.data.uv_layers[uv_name]
uv_layer.name = "UVMap"
uv_layer.active = True
uv_layer.active_render = True
obj.data.uv_layers.active = uv_layer

alb_img = bpy.data.images.get("jupiter_albedo.png")
nrm_img = bpy.data.images.get("jupiter_normal.png")
orm_img = bpy.data.images.get("jupiter_orm.png")
if not (alb_img and nrm_img and orm_img):
    raise RuntimeError("Missing packed Jupiter PBR images")

def make_mat(name):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (220, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, out, bsdf

# 0: Side-Projected Photo PBR (TVS & Jupiter badges, exhaust, wheels, side flanks)
m_side, nt, _, b_side = make_mat("JupiterSideTexturedPBR")
if "Coat Weight" in b_side.inputs: b_side.inputs["Coat Weight"].default_value = 0.25
if "Coat Roughness" in b_side.inputs: b_side.inputs["Coat Roughness"].default_value = 0.08
tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-720, 0)
ta = nt.nodes.new("ShaderNodeTexImage"); ta.image = alb_img; ta.location = (-440, 260)
to = nt.nodes.new("ShaderNodeTexImage"); to.image = orm_img; to.location = (-440, -20)
tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = nrm_img; tn.location = (-440, -300)
for node in (ta, to, tn):
    nt.links.new(tc.outputs["UV"], node.inputs["Vector"])
nt.links.new(ta.outputs["Color"], b_side.inputs["Base Color"])
sep = nt.nodes.new("ShaderNodeSeparateColor"); sep.location = (-160, -20)
nt.links.new(to.outputs["Color"], sep.inputs["Color"])
nt.links.new(sep.outputs["Green"], b_side.inputs["Roughness"])
nt.links.new(sep.outputs["Blue"], b_side.inputs["Metallic"])

gltf_grp = bpy.data.node_groups.get("glTF Material Output")
if gltf_grp is None:
    gltf_grp = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
    gltf_grp.interface.new_socket("Occlusion", in_out='INPUT', socket_type='NodeSocketFloat')
occ = nt.nodes.new("ShaderNodeGroup"); occ.node_tree = gltf_grp; occ.location = (220, -300)
nt.links.new(sep.outputs["Red"], occ.inputs["Occlusion"])

nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.uv_map = "UVMap"; nmap.location = (-160, -300)
nmap.inputs["Strength"].default_value = 0.80
nt.links.new(tn.outputs["Color"], nmap.inputs["Color"])
nt.links.new(nmap.outputs["Normal"], b_side.inputs["Normal"])

# 1: Midnight Metallic Blue Automotive Body Paint (front apron nose, mudguard top, cowl, rear tail)
m_blue, _, _, b_blue = make_mat("JupiterMidnightBluePBR")
b_blue.inputs["Base Color"].default_value = (0.131, 0.207, 0.297, 1.0)
b_blue.inputs["Metallic"].default_value = 0.68
b_blue.inputs["Roughness"].default_value = 0.21
if "Coat Weight" in b_blue.inputs: b_blue.inputs["Coat Weight"].default_value = 0.35
if "Coat Roughness" in b_blue.inputs: b_blue.inputs["Coat Roughness"].default_value = 0.07

# 2: Matte Charcoal Polymer (inner leg-shield, handlebar rear dash, grips, mirrors, floorboard, rear mudflap)
m_blk, nt_blk, _, b_blk = make_mat("JupiterMatteTrimPBR")
b_blk.inputs["Base Color"].default_value = (0.026, 0.028, 0.032, 1.0)
b_blk.inputs["Metallic"].default_value = 0.03
b_blk.inputs["Roughness"].default_value = 0.68

# 3: Charcoal Pebble Seat Leather
m_seat, _, _, b_seat = make_mat("JupiterSeatLeatherPBR")
b_seat.inputs["Base Color"].default_value = (0.034, 0.036, 0.040, 1.0)
b_seat.inputs["Metallic"].default_value = 0.0
b_seat.inputs["Roughness"].default_value = 0.56

# 4: Brushed Silver Aluminum (rear grab rail)
m_alu, _, _, b_alu = make_mat("JupiterSilverGrabRailPBR")
b_alu.inputs["Base Color"].default_value = (0.60, 0.62, 0.66, 1.0)
b_alu.inputs["Metallic"].default_value = 0.88
b_alu.inputs["Roughness"].default_value = 0.25

# 5: Matte Black Tire Rubber
m_tire, _, _, b_tire = make_mat("JupiterTireRubberPBR")
b_tire.inputs["Base Color"].default_value = (0.024, 0.025, 0.028, 1.0)
b_tire.inputs["Metallic"].default_value = 0.0
b_tire.inputs["Roughness"].default_value = 0.86

# 6: Satin Black Alloy Rim
m_rim, _, _, b_rim = make_mat("JupiterBlackAlloyPBR")
b_rim.inputs["Base Color"].default_value = (0.045, 0.048, 0.055, 1.0)
b_rim.inputs["Metallic"].default_value = 0.78
b_rim.inputs["Roughness"].default_value = 0.28

# 7: Multi-Reflector Headlamp Crystal Glass
m_head, _, _, b_head = make_mat("JupiterHeadlampGlassPBR")
b_head.inputs["Base Color"].default_value = (0.76, 0.84, 0.92, 1.0)
b_head.inputs["Metallic"].default_value = 0.72
b_head.inputs["Roughness"].default_value = 0.06
if "Emission Color" in b_head.inputs: b_head.inputs["Emission Color"].default_value = (1.0, 0.96, 0.86, 1.0)
if "Emission Strength" in b_head.inputs: b_head.inputs["Emission Strength"].default_value = 0.18

# 8: Ruby Taillight Glass (strictly small rear lens center)
m_tail, _, _, b_tail = make_mat("JupiterTaillightGlassPBR")
b_tail.inputs["Base Color"].default_value = (0.45, 0.02, 0.02, 1.0)
b_tail.inputs["Metallic"].default_value = 0.20
b_tail.inputs["Roughness"].default_value = 0.08
if "Emission Color" in b_tail.inputs: b_tail.inputs["Emission Color"].default_value = (0.85, 0.04, 0.04, 1.0)
if "Emission Strength" in b_tail.inputs: b_tail.inputs["Emission Strength"].default_value = 0.30

mats = [m_side, m_blue, m_blk, m_seat, m_alu, m_tire, m_rim, m_head, m_tail]
obj.data.materials.clear()
for m in mats:
    obj.data.materials.append(m)

# Assign semantic zones (+Y = front, -Y = rear, Z = up, X = left/right)
for poly in obj.data.polygons:
    c = poly.center
    n = poly.normal
    df = math.hypot(c.y - 0.62, c.z - 0.21)
    dr = math.hypot(c.y + 0.58, c.z - 0.21)

    if c.y > 0.48 and 0.90 < c.z < 1.03 and abs(c.x) < 0.068 and n.y > 0.55:
        poly.material_index = 7; continue  # Headlamp crystal lens
    if c.y < -0.85 and 0.665 < c.z < 0.73 and abs(c.x) < 0.062 and n.y < -0.45:
        poly.material_index = 8; continue  # Taillight ruby lens
    if -0.84 < c.y < -0.58 and 0.77 < c.z < 0.91 and (abs(c.x) > 0.095 or c.y < -0.73) and abs(n.x) < 0.62:
        poly.material_index = 4; continue  # Silver grab rail (outer hoop & rear bar)
    if -0.72 < c.y < 0.06 and 0.66 < c.z < 0.89 and abs(c.x) < 0.21 and (n.z > 0.18 or abs(n.x) < 0.52):
        poly.material_index = 3; continue  # Seat leather
    if (df < 0.125 or dr < 0.125) and abs(c.x) < 0.09 and abs(n.x) < 0.58:
        poly.material_index = 6; continue  # Alloy rim depth
    if (df < 0.26 or dr < 0.26) and c.z < 0.43 and abs(c.x) < 0.085 and abs(n.x) < 0.72:
        poly.material_index = 5; continue  # Tire tread & shoulder
    if c.z > 0.98 and abs(c.x) > 0.11:
        poly.material_index = 2; continue  # Mirrors & stalks
    if 0.14 < c.y < 0.48 and c.z > 0.82 and (n.y < -0.15 or (abs(c.x) > 0.19 and n.y < 0.20)):
        poly.material_index = 2; continue  # Handlebar rear dash & grips (keep front visor blue)
    if 0.04 < c.y < 0.56 and 0.22 < c.z < 0.90 and abs(c.x) < 0.25 and n.y < -0.20:
        poly.material_index = 2; continue  # Inner leg shield
    if c.z < 0.35 and -0.35 < c.y < 0.36 and abs(n.x) < 0.68:
        poly.material_index = 2; continue  # Floorboard
    if c.y < -0.66 and c.z < 0.58 and abs(n.x) < 0.68:
        poly.material_index = 2; continue  # Rear mudflap
    if abs(n.x) < 0.44:
        poly.material_index = 1; continue  # Front/top/rear painted Midnight Blue
    poly.material_index = 0              # Crisp side-projected photo PBR

# Studio lighting & hero cameras + Material Preview shading
for name in ["Studio_Key", "Studio_Fill", "Studio_Rim", "Studio_Cam"]:
    o = bpy.data.objects.get(name)
    if o: bpy.data.objects.remove(o, do_unlink=True)

def add_light(name, loc, rot_deg, energy, color, size=2.4):
    ld = bpy.data.lights.new(name=name, type='AREA')
    ld.energy = energy; ld.color = color; ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc; lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    bpy.context.scene.collection.objects.link(lo)

add_light("Studio_Key",  (2.4,  2.2, 2.5), (52, 0, 132), 185.0, (1.0, 0.97, 0.93))
add_light("Studio_Fill", (-2.6, 1.6, 1.5), (68, 0, -122), 95.0, (0.88, 0.93, 1.0))
add_light("Studio_Rim",  (-0.8, -2.8, 1.9), (65, 0, -15), 145.0, (1.0, 1.0, 1.0))

cam_d = bpy.data.cameras.new("Studio_Cam"); cam_d.lens = 45.0
cam_o = bpy.data.objects.new("Studio_Cam", cam_d)
cam_o.location = (2.15, 1.95, 1.10)
cam_o.rotation_euler = (Vector((0.0, 0.0, 0.54)) - cam_o.location).to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.collection.objects.link(cam_o)
bpy.context.scene.camera = cam_o

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
if sc.world and sc.world.use_nodes:
    bg = next((n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs[0].default_value = (0.09, 0.10, 0.12, 1.0)
        bg.inputs[1].default_value = 0.7

for win in bpy.context.window_manager.windows:
    for area in win.screen.areas:
        if area.type == 'VIEW_3D':
            for sp in area.spaces:
                if sp.type == 'VIEW_3D':
                    sp.shading.type = 'MATERIAL'
                    sp.shading.use_scene_lights = True
                    sp.shading.use_scene_world = False
                    if sp.region_3d:
                        sp.region_3d.view_location = Vector((0.0, 0.0, 0.55))
                        sp.region_3d.view_distance = 2.65

print("JUPITER_BLENDER_PBR_READY:", obj.name, "mats=", len(obj.data.materials))
"""
    r = bb.send_command(host, port, {"action": "execute_blender_code", "params": {"code": code}}, timeout=45.0)
    if not r.get("ok"):
        print("Setup failed:", json.dumps(r, indent=2), file=sys.stderr)
        return False
    print(r.get("result", {}).get("stdout", "").strip())
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Put TVS Jupiter into live Blender & build crisp PBR materials")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9876)
    parser.add_argument("--export", action="store_true", help="Export textured scooter_jupiter.glb from Blender")
    args = parser.parse_args()

    glb_path = ROOT / "assets" / "vehicles" / "scooter_jupiter.glb"
    if bb.cmd_import_glb(args.host, args.port, glb_path, clear_scene=True) != 0:
        return 1

    imgs = [
        (ROOT / "assets" / "textures" / "jupiter_albedo.png", "jupiter_albedo.png", "sRGB"),
        (ROOT / "assets" / "textures" / "jupiter_normal.png", "jupiter_normal.png", "Non-Color"),
        (ROOT / "assets" / "textures" / "jupiter_orm.png", "jupiter_orm.png", "Non-Color"),
    ]
    for p, name, cs in imgs:
        if not push_image_to_blender(args.host, args.port, p, name, cs):
            return 1

    if not setup_blender_pbr(args.host, args.port):
        return 1

    if args.export:
        return bb.cmd_export_glb(args.host, args.port, glb_path, selected_only=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
