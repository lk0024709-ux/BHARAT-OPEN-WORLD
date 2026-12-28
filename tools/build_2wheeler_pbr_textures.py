#!/usr/bin/env python3
"""
Builds 1024x768 Android-optimized PBR texture sets (Albedo, Normal, ORM)
for TVS Jupiter (textures (3).zip) and Hero Splendor (textures (2).zip).
"""
import pathlib
import zipfile
import numpy as np
from PIL import Image, ImageFilter

SPLENDOR_ZIP = pathlib.Path("/data/user/0/ai.antigem/files/home/.antigem/uploads/516aae4fc7244c03/textures (2).zip")
JUPITER_ZIP = pathlib.Path("/data/user/0/ai.antigem/files/home/.antigem/uploads/211ecf7ea6714fb3/textures (3).zip")
OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets" / "textures"

SPLENDOR_CROP = (145, 144, 1743, 1204)
JUPITER_CROP = (180, 100, 1698, 1191)
TARGET_SIZE = (1024, 768)


def load_img(zf: zipfile.ZipFile, name: str, crop: tuple, mode: str) -> np.ndarray:
    with zf.open(name) as f:
        im = Image.open(f).convert(mode).crop(crop)
        im = im.resize(TARGET_SIZE, Image.Resampling.LANCZOS)
        return np.array(im)


def dilate_bleed(arr: np.ndarray, fg: np.ndarray, passes: int = 8) -> np.ndarray:
    out = arr.copy()
    mask = fg.copy()
    for _ in range(passes):
        blurred = np.array(Image.fromarray(out).filter(ImageFilter.BoxBlur(1)))
        dil = np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 128
        fill = dil & (~mask)
        out[fill] = blurred[fill]
        mask = dil
    return out


def process_vehicle(zip_path: pathlib.Path, crop: tuple, prefix: str, body_tint: tuple[float, float, float]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        sss = load_img(zf, "SSS_Map.png", crop, "RGB").astype(np.float32) / 255.0
        ao = load_img(zf, "AO_Map.png", crop, "L").astype(np.float32) / 255.0
        rough = load_img(zf, "Roughness_Map.png", crop, "L").astype(np.float32) / 255.0
        metal = load_img(zf, "Metalness_Map.png", crop, "L").astype(np.float32) / 255.0
        nrm = load_img(zf, "Normal_Map.png", crop, "RGB")

    lum = sss.mean(axis=2)
    fg = lum < 0.94

    # Combine SSS & AO for rich shading; preserve dark rubber/seat and bright chrome/badges
    shaded = sss * (0.68 + 0.36 * ao[..., None])
    tint = np.array(body_tint, dtype=np.float32)[None, None, :]
    albedo = np.clip(shaded * tint, 0.0, 1.0)
    alb_u8 = dilate_bleed((albedo * 255.0).astype(np.uint8), fg, passes=8)
    Image.fromarray(alb_u8, "RGB").save(OUT_DIR / f"{prefix}_albedo.png", optimize=True)

    nrm_u8 = dilate_bleed(nrm, fg, passes=8)
    Image.fromarray(nrm_u8, "RGB").save(OUT_DIR / f"{prefix}_normal.png", optimize=True)

    # Metallic paint/chrome where brighter mid-to-high tones; matte rubber where dark
    rough_final = np.clip(np.where(lum < 0.28, np.maximum(rough, 0.72), rough * 0.55 + 0.14), 0.14, 0.92)
    metal_final = np.clip(np.where(lum > 0.35, np.maximum(metal, 0.45), metal * 0.15), 0.0, 0.92)
    orm_u8 = np.stack([
        np.clip(ao * 255.0, 0, 255).astype(np.uint8),
        np.clip(rough_final * 255.0, 0, 255).astype(np.uint8),
        np.clip(metal_final * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    orm_u8 = dilate_bleed(orm_u8, fg, passes=8)
    Image.fromarray(orm_u8, "RGB").save(OUT_DIR / f"{prefix}_orm.png", optimize=True)
    print(f"Saved {prefix} PBR maps in {OUT_DIR}")


def main() -> None:
    process_vehicle(SPLENDOR_ZIP, SPLENDOR_CROP, "splendor", (0.96, 0.97, 1.00))
    process_vehicle(JUPITER_ZIP, JUPITER_CROP, "jupiter", (0.95, 0.97, 1.03))


if __name__ == "__main__":
    main()
