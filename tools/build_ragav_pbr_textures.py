#!/usr/bin/env python3
"""
Builds Android-optimized PBR texture maps (ragav_albedo.png, ragav_normal.png, ragav_orm.png)
from the user-provided portrait-projected PBR maps in textures.zip.
"""
import pathlib
import zipfile
import numpy as np
from PIL import Image, ImageFilter

ZIP_PATH = pathlib.Path("/data/user/0/ai.antigem/files/home/.antigem/uploads/9619fc6312bd4d04/textures.zip")
OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets" / "textures"

# Exact silhouette bounding box measured from SSS_Map.png (1136 x 2032)
CROP_BOX = (31, 471, 1107, 1672)
TARGET_SIZE = (768, 768)


def load_zip_img(zf: zipfile.ZipFile, name: str, mode: str) -> np.ndarray:
    with zf.open(name) as f:
        im = Image.open(f).convert(mode).crop(CROP_BOX)
        im = im.resize(TARGET_SIZE, Image.Resampling.LANCZOS)
        return np.array(im)


def dilate_mask_bleed(img_arr: np.ndarray, fg_mask: np.ndarray, passes: int = 4) -> np.ndarray:
    """Extend foreground border pixels outward to prevent white silhouette seams."""
    out = img_arr.copy()
    mask = fg_mask.copy()
    for _ in range(passes):
        pil_img = Image.fromarray(out)
        blurred = np.array(pil_img.filter(ImageFilter.BoxBlur(1)))
        dilated = np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 128
        fill = dilated & (~mask)
        out[fill] = blurred[fill]
        mask = dilated
    return out


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        sss = load_zip_img(zf, "SSS_Map.png", "L").astype(np.float32) / 255.0
        ao = load_zip_img(zf, "AO_Map.png", "L").astype(np.float32) / 255.0
        rough = load_zip_img(zf, "Roughness_Map.png", "L").astype(np.float32) / 255.0
        metal = load_zip_img(zf, "Metalness_Map.png", "L").astype(np.float32) / 255.0
        nrm = load_zip_img(zf, "Normal_Map.png", "RGB")

    H, W = sss.shape
    fg_mask = sss < 0.94

    # Normalized UV grid (u across width, v from top=0 to bottom=1)
    vv, uu = np.mgrid[0:H, 0:W]
    u = uu.astype(np.float32) / float(W)
    v = vv.astype(np.float32) / float(H)

    # Shade multiplier from SSS + AO preserving cloth folds & facial detail
    detail = np.clip(0.35 + 0.65 * (sss * 0.72 + ao * 0.28), 0.18, 1.15)
    skin_detail = np.clip(0.55 + 0.50 * (sss * 0.75 + ao * 0.25), 0.35, 1.12)

    albedo = np.zeros((H, W, 3), dtype=np.float32)

    # Base tint per anatomical region matching the T-pose sheet:
    # 1. Default T-shirt: charcoal obsidian (#222630)
    shirt_col = np.array([0.22, 0.25, 0.31], dtype=np.float32)
    albedo[:, :] = shirt_col * detail[..., None]

    # 2. Head, face & curved U-neck collar skin
    skin_col = np.array([0.84, 0.61, 0.47], dtype=np.float32)
    collar_curve = 0.150 + 0.020 * np.exp(-((u - 0.495) / 0.036) ** 2)
    face_mask = (v < collar_curve) & (np.abs(u - 0.495) < 0.072)
    albedo[face_mask] = skin_col * skin_detail[face_mask, None]

    # 3. Hair (top cap of head + subtle temple taper)
    hair_col = np.array([0.11, 0.10, 0.11], dtype=np.float32)
    hair_mask = (v < 0.052) & (np.abs(u - 0.495) < 0.068)
    albedo[hair_mask] = hair_col * detail[hair_mask, None]

    # 4. Exposed forearms & hands (outside T-shirt short sleeves)
    arms_mask = (v >= 0.16) & (v < 0.32) & ((u < 0.282) | (u > 0.708))
    albedo[arms_mask] = skin_col * skin_detail[arms_mask, None]

    # 5. Jeans / denim trousers (v in [0.478..0.905])
    denim_col = np.array([0.20, 0.29, 0.46], dtype=np.float32)
    jeans_mask = (v >= 0.478) & (v < 0.905)
    albedo[jeans_mask] = denim_col * np.clip(0.45 + 0.75 * sss[jeans_mask, None], 0.2, 1.15)

    # 6. Sneakers upper & white soles (v >= 0.905)
    shoe_col = np.array([0.26, 0.28, 0.33], dtype=np.float32)
    sole_col = np.array([0.86, 0.87, 0.90], dtype=np.float32)
    shoe_mask = (v >= 0.905) & (v < 0.972)
    sole_mask = v >= 0.972
    albedo[shoe_mask] = shoe_col * np.clip(0.55 + 0.65 * sss[shoe_mask, None], 0.3, 1.1)
    albedo[sole_mask] = sole_col * ao[sole_mask, None]

    albedo_u8 = np.clip(albedo * 255.0, 0, 255).astype(np.uint8)
    albedo_u8 = dilate_mask_bleed(albedo_u8, fg_mask, passes=6)
    Image.fromarray(albedo_u8, "RGB").save(OUT_DIR / "ragav_albedo.png", optimize=True)

    nrm_u8 = dilate_mask_bleed(nrm, fg_mask, passes=6)
    Image.fromarray(nrm_u8, "RGB").save(OUT_DIR / "ragav_normal.png", optimize=True)

    # glTF 2.0 ORM: R=AO, G=Roughness (clamped >=0.45 for realistic cloth/skin), B=Metalness
    rough_clamped = np.clip(np.where(fg_mask, np.maximum(rough, 0.42), 0.75), 0.0, 1.0)
    metal_clean = np.clip(np.where(fg_mask, metal * 0.25, 0.0), 0.0, 1.0)
    orm_u8 = np.stack([
        np.clip(ao * 255.0, 0, 255).astype(np.uint8),
        np.clip(rough_clamped * 255.0, 0, 255).astype(np.uint8),
        np.clip(metal_clean * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    orm_u8 = dilate_mask_bleed(orm_u8, fg_mask, passes=6)
    Image.fromarray(orm_u8, "RGB").save(OUT_DIR / "ragav_orm.png", optimize=True)

    print("Saved Ragav PBR maps to", OUT_DIR)


if __name__ == "__main__":
    main()
