#!/usr/bin/env python3
"""
Builds Android-optimized PBR texture maps (coupe_albedo.png, coupe_normal.png, coupe_orm.png)
from the user-provided sports coupe textures in textures (1).zip.
"""
import pathlib
import zipfile
import numpy as np
from PIL import Image

ZIP_PATH = pathlib.Path("/data/user/0/ai.antigem/files/home/.antigem/uploads/fc393337364642fc/textures (1).zip")
OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets" / "textures"

# Exact car silhouette bounding box in 783x391 image: rear x=77, front x=715, roof y=115, tire bottom y=314
CROP_BOX = (77, 115, 715, 314)
TARGET_SIZE = (1024, 512)


def load_zip_img(zf: zipfile.ZipFile, name: str, mode: str) -> np.ndarray:
    with zf.open(name) as f:
        im = Image.open(f).convert(mode).crop(CROP_BOX)
        im = im.resize(TARGET_SIZE, Image.Resampling.LANCZOS)
        return np.array(im)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        sss = load_zip_img(zf, "SSS_Map.png", "RGB").astype(np.float32) / 255.0
        ao = load_zip_img(zf, "AO_Map.png", "L").astype(np.float32) / 255.0
        rough = load_zip_img(zf, "Roughness_Map.png", "L").astype(np.float32) / 255.0
        metal = load_zip_img(zf, "Metalness_Map.png", "L").astype(np.float32) / 255.0
        nrm = load_zip_img(zf, "Normal_Map.png", "RGB")

    # Enhance contrast slightly on metallic silver-pearl body & preserve dark rims/trim
    albedo = np.clip(sss * (0.68 + 0.38 * ao[..., None]), 0.0, 1.0)
    Image.fromarray((albedo * 255.0).astype(np.uint8), "RGB").save(OUT_DIR / "coupe_albedo.png", optimize=True)
    Image.fromarray(nrm, "RGB").save(OUT_DIR / "coupe_normal.png", optimize=True)

    # Metallic car paint has lower roughness & higher metallic factor where bright
    lum = sss.mean(axis=2)
    is_paint = lum > 0.48
    rough_final = np.where(is_paint, np.clip(rough * 0.42, 0.14, 0.36), np.clip(rough * 0.85, 0.45, 0.92))
    metal_final = np.where(is_paint, np.clip(0.55 + metal * 0.40, 0.55, 0.92), np.clip(metal * 0.35, 0.0, 0.4))

    orm = np.stack([
        np.clip(ao * 255.0, 0, 255).astype(np.uint8),
        np.clip(rough_final * 255.0, 0, 255).astype(np.uint8),
        np.clip(metal_final * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    Image.fromarray(orm, "RGB").save(OUT_DIR / "coupe_orm.png", optimize=True)
    print("Saved Sports Coupe PBR maps to", OUT_DIR)


if __name__ == "__main__":
    main()
