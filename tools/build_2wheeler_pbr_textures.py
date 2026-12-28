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
SPLENDOR_COLOR = pathlib.Path("/data/user/0/ai.antigem/files/home/.gemini/antigravity-cli/brain/1341fa86-274d-4b88-9d04-5bc17955fec4/.user_uploaded/media_1798460174249_548c3f71.jpg")
JUPITER_ZIP = pathlib.Path("/data/user/0/ai.antigem/files/home/.antigem/uploads/211ecf7ea6714fb3/textures (3).zip")
JUPITER_COLOR = pathlib.Path("/data/user/0/ai.antigem/files/home/.gemini/antigravity-cli/brain/1341fa86-274d-4b88-9d04-5bc17955fec4/.user_uploaded/media_1798460174324_60d68d5f.jpg")
OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets" / "textures"

SPLENDOR_CROP = (145, 144, 1743, 1204)
JUPITER_CROP = (180, 100, 1698, 1191)
TARGET_SIZE = (1024, 768)


def load_zip_img(zf: zipfile.ZipFile, name: str, crop: tuple, mode: str) -> np.ndarray:
    with zf.open(name) as f:
        im = Image.open(f).convert(mode).crop(crop)
        im = im.resize(TARGET_SIZE, Image.Resampling.LANCZOS)
        return np.array(im)


def load_color_img(path: pathlib.Path, crop: tuple) -> np.ndarray:
    im = Image.open(path).convert("RGB").crop(crop)
    im = im.resize(TARGET_SIZE, Image.Resampling.LANCZOS)
    return np.array(im)


def dilate_bleed(arr: np.ndarray, fg: np.ndarray, passes: int = 120) -> np.ndarray:
    """Fast pure-numpy edge dilation so no white background halo ever leaks onto UV borders."""
    out = arr.astype(np.float32)
    mask = fg.copy()
    for _ in range(passes):
        if mask.all():
            break
        acc = np.zeros_like(out)
        cnt = np.zeros(mask.shape, dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sm = np.roll(mask, (dy, dx), axis=(0, 1))
            sa = np.roll(out, (dy, dx), axis=(0, 1))
            if dy == 1:
                sm[0, :] = False
            elif dy == -1:
                sm[-1, :] = False
            if dx == 1:
                sm[:, 0] = False
            elif dx == -1:
                sm[:, -1] = False
            acc += sa * sm[..., None]
            cnt += sm
        grow = (~mask) & (cnt > 0)
        if not grow.any():
            break
        out[grow] = acc[grow] / cnt[grow][..., None]
        mask |= grow
    return np.clip(out, 0, 255).astype(np.uint8)


def process_vehicle(
    zip_path: pathlib.Path,
    color_path: pathlib.Path,
    crop: tuple,
    prefix: str,
    paint_metalness: float,
) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        sss = load_zip_img(zf, "SSS_Map.png", crop, "RGB").astype(np.float32) / 255.0
        ao = load_zip_img(zf, "AO_Map.png", crop, "L").astype(np.float32) / 255.0
        rough = load_zip_img(zf, "Roughness_Map.png", crop, "L").astype(np.float32) / 255.0
        metal = load_zip_img(zf, "Metalness_Map.png", crop, "L").astype(np.float32) / 255.0
        nrm = load_zip_img(zf, "Normal_Map.png", crop, "RGB")

    color = load_color_img(color_path, crop).astype(np.float32) / 255.0
    lum_sss = sss.mean(axis=2)
    lum_col = color.mean(axis=2)
    sat = color.max(axis=2) - color.min(axis=2)
    fg_raw = (lum_sss < 0.91) | (lum_col < 0.84)
    # Erode 3px inside silhouette so anti-aliased white halo pixels never bleed outward
    fg = np.array(Image.fromarray((fg_raw * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(7))) > 128

    # Subtle AO crevice grounding without dulling the crimson/metallic blue paint
    shaded = color * (0.82 + 0.22 * ao[..., None])
    alb_u8 = dilate_bleed(np.clip(shaded * 255.0, 0, 255).astype(np.uint8), fg, passes=120)
    Image.fromarray(alb_u8, "RGB").save(OUT_DIR / f"{prefix}_albedo.png", optimize=True)

    nrm_u8 = dilate_bleed(nrm, fg, passes=120)
    Image.fromarray(nrm_u8, "RGB").save(OUT_DIR / f"{prefix}_normal.png", optimize=True)

    is_paint = sat > 0.10
    is_chrome = (~is_paint) & (lum_col > 0.45)
    is_dark = (~is_paint) & (lum_col <= 0.45)

    rough_final = np.where(
        is_paint,
        np.clip(rough * 0.35 + 0.16, 0.16, 0.34),
        np.where(is_chrome, np.clip(rough * 0.35 + 0.18, 0.18, 0.36), np.clip(np.maximum(rough, 0.68), 0.62, 0.92)),
    )
    metal_final = np.where(
        is_paint,
        paint_metalness,
        np.where(is_chrome, np.maximum(metal, 0.85), np.where(is_dark, metal * 0.12, 0.25)),
    )
    orm_u8 = np.stack([
        np.clip(ao * 255.0, 0, 255).astype(np.uint8),
        np.clip(rough_final * 255.0, 0, 255).astype(np.uint8),
        np.clip(metal_final * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    orm_u8 = dilate_bleed(orm_u8, fg, passes=120)
    Image.fromarray(orm_u8, "RGB").save(OUT_DIR / f"{prefix}_orm.png", optimize=True)
    print(f"Saved full-color {prefix} PBR maps in {OUT_DIR}")


def main() -> None:
    process_vehicle(SPLENDOR_ZIP, SPLENDOR_COLOR, SPLENDOR_CROP, "splendor", paint_metalness=0.35)
    process_vehicle(JUPITER_ZIP, JUPITER_COLOR, JUPITER_CROP, "jupiter", paint_metalness=0.65)


if __name__ == "__main__":
    main()
