#!/usr/bin/env python3
"""
Local PBR Texture & glTF 2.0 (.glb) Asset Generator for BHARAT: OPEN WORLD.
Generates 512x512 seamless PBR texture maps (Albedo, Normal, Roughness, Metallic, AO)
and multi-part UV-mapped .glb 3D assets using only numpy + Pillow + Python stdlib.
"""
import io
import json
import math
import pathlib
import struct
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEX_DIR = ROOT / "assets" / "textures"
BLDG_DIR = ROOT / "assets" / "buildings"
VEH_DIR = ROOT / "assets" / "vehicles"
CHAR_DIR = ROOT / "assets" / "characters"


def height_to_normal(height: np.ndarray, strength: float = 2.6) -> np.ndarray:
    """Convert [0..1] tileable heightmap into tangent-space RGB normal map."""
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = -gy
    nz = np.ones_like(height)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgb = np.stack([
        ((nx / norm) * 0.5 + 0.5),
        ((ny / norm) * 0.5 + 0.5),
        ((nz / norm) * 0.5 + 0.5),
    ], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_png(arr: np.ndarray, path: pathlib.Path, mode: str = "RGB") -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.fromarray(arr, mode=mode)
    img.save(path, format="PNG", optimize=True)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def tileable_noise(size: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    for freq, amp in [(4, 0.45), (12, 0.28), (32, 0.17), (96, 0.10)]:
        grid = rng.random((freq, freq), dtype=np.float32)
        up = np.array(Image.fromarray((grid * 255).astype(np.uint8)).resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
        acc += up * amp
    return np.clip(acc, 0.0, 1.0)


def generate_textures() -> dict[str, bytes]:
    size = 512
    blobs: dict[str, bytes] = {}

    # 1. Jaipur Pink Sandstone Masonry PBR Set
    n_stone = tileable_noise(size, 42)
    yy, xx = np.mgrid[0:size, 0:size]
    rows = 8
    cols = 4
    row_h = size // rows
    col_w = size // cols
    row_idx = yy // row_h
    x_shifted = (xx + (row_idx % 2) * (col_w // 2)) % size
    mortar_y = np.minimum(yy % row_h, row_h - (yy % row_h)) < 4
    mortar_x = np.minimum(x_shifted % col_w, col_w - (x_shifted % col_w)) < 4
    mortar = mortar_y | mortar_x

    block_id = (row_idx * 17 + (x_shifted // col_w) * 31) % 13
    block_var = (block_id.astype(np.float32) / 12.0 - 0.5) * 0.08
    stone_h = np.where(mortar, 0.18 + n_stone * 0.12, 0.65 + n_stone * 0.30 + block_var)
    stone_h = np.clip(stone_h, 0.0, 1.0)

    albedo_stone = np.zeros((size, size, 3), dtype=np.float32)
    albedo_stone[..., 0] = np.where(mortar, 0.85, 0.81 + block_var + (n_stone - 0.5) * 0.09)
    albedo_stone[..., 1] = np.where(mortar, 0.78, 0.46 + block_var * 0.6 + (n_stone - 0.5) * 0.06)
    albedo_stone[..., 2] = np.where(mortar, 0.70, 0.40 + block_var * 0.5 + (n_stone - 0.5) * 0.05)

    blobs["jaipur_sandstone_albedo"] = save_png(np.clip(albedo_stone * 255, 0, 255).astype(np.uint8), TEX_DIR / "jaipur_sandstone_albedo.png")
    blobs["jaipur_sandstone_normal"] = save_png(height_to_normal(stone_h, 4.0), TEX_DIR / "jaipur_sandstone_normal.png")
    rough_stone = np.clip((np.where(mortar, 0.96, 0.78 + (1.0 - n_stone) * 0.16)) * 255, 0, 255).astype(np.uint8)
    blobs["jaipur_sandstone_roughness"] = save_png(rough_stone, TEX_DIR / "jaipur_sandstone_roughness.png", mode="L")
    ao_stone = np.clip((np.where(mortar, 0.58, 0.90 + n_stone * 0.10)) * 255, 0, 255).astype(np.uint8)
    blobs["jaipur_sandstone_ao"] = save_png(ao_stone, TEX_DIR / "jaipur_sandstone_ao.png", mode="L")

    # 2. Asphalt Road PBR Set
    n_asph = tileable_noise(size, 108)
    fine = tileable_noise(size, 209)
    asph_h = np.clip(n_asph * 0.55 + fine * 0.45, 0.0, 1.0)
    albedo_asph = np.stack([
        0.13 + asph_h * 0.06,
        0.14 + asph_h * 0.06,
        0.16 + asph_h * 0.06,
    ], axis=-1)
    blobs["asphalt_road_albedo"] = save_png(np.clip(albedo_asph * 255, 0, 255).astype(np.uint8), TEX_DIR / "asphalt_road_albedo.png")
    blobs["asphalt_road_normal"] = save_png(height_to_normal(asph_h, 3.2), TEX_DIR / "asphalt_road_normal.png")
    blobs["asphalt_road_roughness"] = save_png(np.clip((0.72 + (1.0 - asph_h) * 0.22) * 255, 0, 255).astype(np.uint8), TEX_DIR / "asphalt_road_roughness.png", mode="L")

    # 3. Aravalli Arid Earth PBR Set
    n_earth = tileable_noise(size, 307)
    albedo_earth = np.stack([
        0.64 + n_earth * 0.18,
        0.53 + n_earth * 0.15,
        0.38 + n_earth * 0.12,
    ], axis=-1)
    blobs["aravalli_earth_albedo"] = save_png(np.clip(albedo_earth * 255, 0, 255).astype(np.uint8), TEX_DIR / "aravalli_earth_albedo.png")
    blobs["aravalli_earth_normal"] = save_png(height_to_normal(n_earth, 3.5), TEX_DIR / "aravalli_earth_normal.png")
    blobs["aravalli_earth_roughness"] = save_png(np.clip((0.86 + (1.0 - n_earth) * 0.12) * 255, 0, 255).astype(np.uint8), TEX_DIR / "aravalli_earth_roughness.png", mode="L")

    # 4. Metallic Vehicle Paint PBR Set (Saffron Amber)
    n_flake = tileable_noise(size, 777)
    albedo_car = np.stack([
        0.84 + n_flake * 0.06,
        0.40 + n_flake * 0.05,
        0.10 + n_flake * 0.03,
    ], axis=-1)
    blobs["vehicle_paint_albedo"] = save_png(np.clip(albedo_car * 255, 0, 255).astype(np.uint8), TEX_DIR / "vehicle_paint_albedo.png")
    blobs["vehicle_paint_normal"] = save_png(height_to_normal(n_flake, 0.35), TEX_DIR / "vehicle_paint_normal.png")
    # glTF 2.0 packs Occlusion(R), Roughness(G), Metallic(B)
    orm_car = np.stack([
        np.full((size, size), 245, dtype=np.uint8),
        np.clip((0.18 + n_flake * 0.08) * 255, 0, 255).astype(np.uint8),
        np.full((size, size), 215, dtype=np.uint8),
    ], axis=-1)
    blobs["vehicle_paint_orm"] = save_png(orm_car, TEX_DIR / "vehicle_paint_orm.png")
    return blobs


def make_box_geometry(cx: float, cy: float, cz: float, sx: float, sy: float, sz: float, uv_scale: float = 1.0):
    """Return (positions, normals, uvs, indices) for a UV-mapped box centered at (cx,cy,cz)."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    faces = [
        # +Z front
        ([(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)], (0, 0, 1), (sx, sy)),
        # -Z back
        ([(hx, -hy, -hz), (-hx, -hy, -hz), (-hx, hy, -hz), (hx, hy, -hz)], (0, 0, -1), (sx, sy)),
        # +X right
        ([(hx, -hy, hz), (hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz)], (1, 0, 0), (sz, sy)),
        # -X left
        ([(-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz), (-hx, hy, -hz)], (-1, 0, 0), (sz, sy)),
        # +Y top
        ([(-hx, hy, hz), (hx, hy, hz), (hx, hy, -hz), (-hx, hy, -hz)], (0, 1, 0), (sx, sz)),
        # -Y bottom
        ([(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)], (0, -1, 0), (sx, sz)),
    ]
    pos, nrm, uv, idx = [], [], [], []
    base = 0
    for verts, normal, (uw, vh) in faces:
        for vx, vy, vz in verts:
            pos.append((cx + vx, cy + vy, cz + vz))
            nrm.append(normal)
        u_max = max(0.25, uw * uv_scale)
        v_max = max(0.25, vh * uv_scale)
        uv.extend([(0.0, v_max), (u_max, v_max), (u_max, 0.0), (0.0, 0.0)])
        idx.extend([base, base + 1, base + 2, base, base + 2, base + 3])
        base += 4
    return pos, nrm, uv, idx


def merge_boxes(box_specs: list[tuple], uv_scale: float = 0.25):
    all_p, all_n, all_u, all_i = [], [], [], []
    offset = 0
    for spec in box_specs:
        p, n, u, i = make_box_geometry(*spec, uv_scale=uv_scale)
        all_p.extend(p)
        all_n.extend(n)
        all_u.extend(u)
        all_i.extend([k + offset for k in i])
        offset += len(p)
    return (
        np.array(all_p, dtype=np.float32),
        np.array(all_n, dtype=np.float32),
        np.array(all_u, dtype=np.float32),
        np.array(all_i, dtype=np.uint16),
    )


def build_glb(
    out_path: pathlib.Path,
    parts: list[dict],
    materials: list[dict],
    images_png: list[bytes],
) -> None:
    """Assemble a valid glTF 2.0 binary (.glb) with embedded PBR textures & meshes."""
    bin_chunks = bytearray()
    buffer_views = []
    accessors = []
    gltf_images = []
    textures = []

    def add_view(raw: bytes, target: int | None = None) -> int:
        while len(bin_chunks) % 4 != 0:
            bin_chunks.append(0)
        offset = len(bin_chunks)
        bin_chunks.extend(raw)
        bv = {"buffer": 0, "byteOffset": offset, "byteLength": len(raw)}
        if target is not None:
            bv["target"] = target
        buffer_views.append(bv)
        return len(buffer_views) - 1

    for png_bytes in images_png:
        bv_idx = add_view(png_bytes)
        gltf_images.append({"bufferView": bv_idx, "mimeType": "image/png"})
        textures.append({"source": len(gltf_images) - 1})

    primitives = []
    for part in parts:
        pos, nrm, uv, idx = part["geom"]
        pos_bv = add_view(pos.tobytes(), 34962)
        nrm_bv = add_view(nrm.tobytes(), 34962)
        uv_bv = add_view(uv.tobytes(), 34962)
        idx_bv = add_view(idx.tobytes(), 34963)

        pmin = pos.min(axis=0).tolist()
        pmax = pos.max(axis=0).tolist()

        pos_acc = len(accessors)
        accessors.append({"bufferView": pos_bv, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": pmin, "max": pmax})
        nrm_acc = len(accessors)
        accessors.append({"bufferView": nrm_bv, "componentType": 5126, "count": len(nrm), "type": "VEC3"})
        uv_acc = len(accessors)
        accessors.append({"bufferView": uv_bv, "componentType": 5126, "count": len(uv), "type": "VEC2"})
        idx_acc = len(accessors)
        accessors.append({"bufferView": idx_bv, "componentType": 5123, "count": len(idx), "type": "SCALAR"})

        primitives.append({
            "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc, "TEXCOORD_0": uv_acc},
            "indices": idx_acc,
            "material": part["material"],
        })

    while len(bin_chunks) % 4 != 0:
        bin_chunks.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "BHARAT_OPEN_WORLD PBR Exporter"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": out_path.stem}],
        "meshes": [{"name": out_path.stem, "primitives": primitives}],
        "materials": materials,
        "textures": textures,
        "images": gltf_images,
        "buffers": [{"byteLength": len(bin_chunks)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_chunks)
    header = struct.pack("<III", 0x46546C67, 2, total_len)
    json_hdr = struct.pack("<II", len(json_bytes), 0x4E4F534A)
    bin_hdr = struct.pack("<II", len(bin_chunks), 0x004E4942)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(header + json_hdr + json_bytes + bin_hdr + bytes(bin_chunks))


def generate_glb_models(blobs: dict[str, bytes]) -> None:
    # 1. Jaipur Haveli (PBR Pink Sandstone + Cream Trim + Dark Timber Balconies)
    haveli_body = merge_boxes([
        (0.0, 5.5, 0.0, 18.0, 11.0, 15.0),
        (-6.0, 12.2, 5.0, 3.2, 2.4, 3.2),
        (6.0, 12.2, 5.0, 3.2, 2.4, 3.2),
    ], uv_scale=0.14)
    haveli_trim = merge_boxes([
        (0.0, 11.2, 0.0, 18.8, 0.7, 15.8),
        (0.0, 5.2, 7.8, 12.0, 0.5, 1.4),
        (0.0, 8.6, 7.8, 12.0, 0.5, 1.4),
        (0.0, 2.0, 7.6, 3.6, 4.0, 0.6),
    ], uv_scale=0.25)
    build_glb(
        BLDG_DIR / "jaipur_haveli.glb",
        parts=[{"geom": haveli_body, "material": 0}, {"geom": haveli_trim, "material": 1}],
        materials=[
            {
                "name": "JaipurPinkSandstonePBR",
                "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0.0, "roughnessFactor": 0.88},
                "normalTexture": {"index": 1, "scale": 1.1},
            },
            {
                "name": "SandstoneCreamTrimPBR",
                "pbrMetallicRoughness": {"baseColorFactor": [0.93, 0.86, 0.74, 1.0], "metallicFactor": 0.05, "roughnessFactor": 0.72},
            },
        ],
        images_png=[blobs["jaipur_sandstone_albedo"], blobs["jaipur_sandstone_normal"]],
    )

    # 2. Surya Pol Gate (Jaipur Old City Archway)
    gate_stone = merge_boxes([
        (-13.0, 6.0, 0.0, 6.0, 12.0, 6.0),
        (13.0, 6.0, 0.0, 6.0, 12.0, 6.0),
        (0.0, 12.2, 0.0, 32.0, 4.2, 6.0),
        (-13.0, 15.2, 0.0, 3.4, 2.2, 3.4),
        (13.0, 15.2, 0.0, 3.4, 2.2, 3.4),
    ], uv_scale=0.14)
    build_glb(
        BLDG_DIR / "surya_pol_gate.glb",
        parts=[{"geom": gate_stone, "material": 0}],
        materials=[{
            "name": "SuryaPolSandstonePBR",
            "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0.0, "roughnessFactor": 0.86},
            "normalTexture": {"index": 1, "scale": 1.2},
        }],
        images_png=[blobs["jaipur_sandstone_albedo"], blobs["jaipur_sandstone_normal"]],
    )

    # 3. Rathore Street Sedan (Metallic Clearcoat Paint + Tinted Glass + Rubber Tires)
    sedan_body = merge_boxes([
        (0.0, 0.62, 0.0, 1.88, 0.66, 4.28),
        (0.0, 0.86, -1.35, 1.78, 0.25, 1.35),
    ], uv_scale=0.4)
    sedan_cabin = merge_boxes([(0.0, 1.18, 0.18, 1.56, 0.56, 2.05)], uv_scale=0.5)
    sedan_wheels = merge_boxes([
        (-0.88, 0.34, -1.32, 0.28, 0.68, 0.68),
        (0.88, 0.34, -1.32, 0.28, 0.68, 0.68),
        (-0.88, 0.34, 1.32, 0.28, 0.68, 0.68),
        (0.88, 0.34, 1.32, 0.28, 0.68, 0.68),
    ], uv_scale=1.0)
    build_glb(
        VEH_DIR / "sedan_amber.glb",
        parts=[{"geom": sedan_body, "material": 0}, {"geom": sedan_cabin, "material": 1}, {"geom": sedan_wheels, "material": 2}],
        materials=[
            {
                "name": "MetallicSaffronPaintPBR",
                "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicRoughnessTexture": {"index": 2}, "metallicFactor": 0.85, "roughnessFactor": 0.24},
                "normalTexture": {"index": 1, "scale": 0.35},
            },
            {"name": "TintedAutoGlassPBR", "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.09, 0.13, 1.0], "metallicFactor": 0.15, "roughnessFactor": 0.08}},
            {"name": "TireRubberPBR", "pbrMetallicRoughness": {"baseColorFactor": [0.07, 0.07, 0.08, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.90}},
        ],
        images_png=[blobs["vehicle_paint_albedo"], blobs["vehicle_paint_normal"], blobs["vehicle_paint_orm"]],
    )

    # 4. Alpha Commuter 200 Motorcycle
    bike_frame = merge_boxes([(0.0, 0.52, 0.0, 0.42, 0.52, 1.85), (0.0, 0.96, -0.58, 0.72, 0.12, 0.16)], uv_scale=0.6)
    bike_tank = merge_boxes([(0.0, 0.86, -0.22, 0.44, 0.28, 0.62)], uv_scale=0.8)
    bike_wheels = merge_boxes([(0.0, 0.32, -0.76, 0.18, 0.64, 0.64), (0.0, 0.32, 0.76, 0.18, 0.64, 0.64)], uv_scale=1.0)
    build_glb(
        VEH_DIR / "bike_alpha.glb",
        parts=[{"geom": bike_frame, "material": 0}, {"geom": bike_tank, "material": 1}, {"geom": bike_wheels, "material": 2}],
        materials=[
            {"name": "MatteCarbonSteelPBR", "pbrMetallicRoughness": {"baseColorFactor": [0.14, 0.16, 0.20, 1.0], "metallicFactor": 0.75, "roughnessFactor": 0.36}},
            {"name": "AlphaTankPaintPBR", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0.8, "roughnessFactor": 0.22}},
            {"name": "BikeTirePBR", "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.06, 0.07, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.88}},
        ],
        images_png=[blobs["vehicle_paint_albedo"]],
    )

    # 5. Indian Auto-Rickshaw (Green & Yellow PBR)
    auto_lower = merge_boxes([(0.0, 0.56, 0.0, 1.38, 0.68, 2.55)], uv_scale=0.5)
    auto_canopy = merge_boxes([(0.0, 1.32, 0.12, 1.34, 0.86, 2.15)], uv_scale=0.5)
    auto_wheels = merge_boxes([
        (0.0, 0.24, -0.98, 0.18, 0.48, 0.48),
        (-0.62, 0.24, 0.82, 0.18, 0.48, 0.48),
        (0.62, 0.24, 0.82, 0.18, 0.48, 0.48),
    ], uv_scale=1.0)
    build_glb(
        VEH_DIR / "auto_rickshaw.glb",
        parts=[{"geom": auto_lower, "material": 0}, {"geom": auto_canopy, "material": 1}, {"geom": auto_wheels, "material": 2}],
        materials=[
            {"name": "AutoGreenBodyPBR", "pbrMetallicRoughness": {"baseColorFactor": [0.08, 0.46, 0.22, 1.0], "metallicFactor": 0.45, "roughnessFactor": 0.35}},
            {"name": "AutoYellowCanopyPBR", "pbrMetallicRoughness": {"baseColorFactor": [0.95, 0.74, 0.12, 1.0], "metallicFactor": 0.05, "roughnessFactor": 0.68}},
            {"name": "AutoTirePBR", "pbrMetallicRoughness": {"baseColorFactor": [0.07, 0.07, 0.08, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.90}},
        ],
        images_png=[],
    )

    # 6. Ragav (THE ALPHA) Character Asset
    char_jacket = merge_boxes([
        (0.0, 1.10, 0.0, 0.50, 0.62, 0.28),
        (-0.34, 1.08, 0.0, 0.16, 0.58, 0.18),
        (0.34, 1.08, 0.0, 0.16, 0.58, 0.18),
    ], uv_scale=1.0)
    char_pants = merge_boxes([
        (-0.13, 0.42, 0.0, 0.20, 0.84, 0.22),
        (0.13, 0.42, 0.0, 0.20, 0.84, 0.22),
    ], uv_scale=1.0)
    char_head = merge_boxes([(0.0, 1.58, 0.0, 0.24, 0.28, 0.24)], uv_scale=1.0)
    build_glb(
        CHAR_DIR / "ragav_alpha.glb",
        parts=[{"geom": char_jacket, "material": 0}, {"geom": char_pants, "material": 1}, {"geom": char_head, "material": 2}],
        materials=[
            {"name": "AlphaLeatherJacketPBR", "pbrMetallicRoughness": {"baseColorFactor": [0.10, 0.11, 0.15, 1.0], "metallicFactor": 0.12, "roughnessFactor": 0.48}},
            {"name": "DarkDenimPBR", "pbrMetallicRoughness": {"baseColorFactor": [0.12, 0.15, 0.22, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.82}},
            {"name": "SkinTonePBR", "pbrMetallicRoughness": {"baseColorFactor": [0.72, 0.50, 0.37, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.62}},
        ],
        images_png=[],
    )


def main() -> None:
    blobs = generate_textures()
    generate_glb_models(blobs)
    print("Generated PBR textures in:", TEX_DIR)
    print("Generated PBR .glb assets in:", BLDG_DIR, VEH_DIR, CHAR_DIR)


if __name__ == "__main__":
    main()
