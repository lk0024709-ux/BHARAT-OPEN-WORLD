#!/usr/bin/env python3
"""
Generates 1024x1024 Unreal Engine 5-style PBR texture maps (Albedo, Normal, ORM)
for high-poly weapons: gunmetal steel, laminated AK wood, swirled bakelite,
FDE desert-tan cerakote, and micro-stippled tactical polymer.
"""
import pathlib
import numpy as np
from PIL import Image

OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets" / "textures" / "weapons"
SIZE = 1024


def fbm_noise(size: int, seed: int, octaves: list[tuple[int, float]]) -> np.ndarray:
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    for freq, amp in octaves:
        grid = rng.random((freq, freq), dtype=np.float32)
        up = np.array(
            Image.fromarray((grid * 255).astype(np.uint8)).resize((size, size), Image.Resampling.BICUBIC),
            dtype=np.float32,
        ) / 255.0
        acc += up * amp
    return np.clip(acc, 0.0, 1.0)


def height_to_normal(h: np.ndarray, strength: float = 2.5) -> np.ndarray:
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5 * strength
    nx, ny, nz = -gx, -gy, np.ones_like(h)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-8
    rgb = np.stack([(nx / norm) * 0.5 + 0.5, (ny / norm) * 0.5 + 0.5, (nz / norm) * 0.5 + 0.5], axis=-1)
    return np.clip(rgb * 255.0, 0, 255).astype(np.uint8)


def save_rgb(arr: np.ndarray, name: str) -> None:
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").save(OUT_DIR / name, optimize=True)


def save_orm(ao: np.ndarray, rough: np.ndarray, metal: np.ndarray, name: str) -> None:
    orm = np.stack([
        np.clip(ao * 255.0, 0, 255).astype(np.uint8),
        np.clip(rough * 255.0, 0, 255).astype(np.uint8),
        np.clip(metal * 255.0, 0, 255).astype(np.uint8),
    ], axis=-1)
    Image.fromarray(orm, "RGB").save(OUT_DIR / name, optimize=True)


def build_gunmetal() -> None:
    base = fbm_noise(SIZE, 11, [(8, 0.35), (32, 0.30), (128, 0.25), (256, 0.10)])
    # Horizontal brushed steel streaks
    rng = np.random.default_rng(12)
    streak = rng.random((SIZE, 16), dtype=np.float32)
    streak = np.array(Image.fromarray((streak * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    h = np.clip(base * 0.65 + streak * 0.35, 0.0, 1.0)

    alb = np.stack([0.11 + h * 0.07, 0.115 + h * 0.07, 0.125 + h * 0.075], axis=-1) * 255.0
    save_rgb(alb, "gunmetal_albedo.png")
    save_rgb(height_to_normal(h, 1.8), "gunmetal_normal.png")
    save_orm(0.85 + h * 0.15, 0.24 + (1.0 - h) * 0.18, np.full((SIZE, SIZE), 0.90, dtype=np.float32), "gunmetal_orm.png")


def build_ak_wood() -> None:
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    warp = fbm_noise(SIZE, 21, [(6, 0.6), (18, 0.4)])
    rings = 0.5 + 0.5 * np.sin((yy.astype(np.float32) / SIZE) * 42.0 + warp * 14.0)
    fine = fbm_noise(SIZE, 22, [(64, 0.5), (256, 0.5)])
    h = np.clip(rings * 0.7 + fine * 0.3, 0.0, 1.0)

    alb = np.stack([
        0.34 + h * 0.28,
        0.10 + h * 0.14,
        0.02 + h * 0.045,
    ], axis=-1) * 255.0
    save_rgb(alb, "ak_wood_albedo.png")
    save_rgb(height_to_normal(h, 2.2), "ak_wood_normal.png")
    save_orm(0.80 + h * 0.20, 0.22 + (1.0 - h) * 0.16, np.full((SIZE, SIZE), 0.02, dtype=np.float32), "ak_wood_orm.png")


def build_bakelite() -> None:
    swirl = fbm_noise(SIZE, 31, [(6, 0.45), (18, 0.35), (64, 0.20)])
    fibers = fbm_noise(SIZE, 32, [(128, 0.6), (384, 0.4)])
    h = np.clip(swirl * 0.75 + fibers * 0.25, 0.0, 1.0)
    alb = np.stack([
        0.58 + h * 0.26,
        0.16 + h * 0.15,
        0.02 + h * 0.04,
    ], axis=-1) * 255.0
    save_rgb(alb, "bakelite_albedo.png")
    save_rgb(height_to_normal(h, 1.4), "bakelite_normal.png")
    save_orm(0.86 + h * 0.14, 0.26 + (1.0 - h) * 0.18, np.full((SIZE, SIZE), 0.03, dtype=np.float32), "bakelite_orm.png")


def build_fde_cerakote() -> None:
    grain = fbm_noise(SIZE, 41, [(16, 0.3), (64, 0.35), (256, 0.35)])
    alb = np.stack([
        0.60 + grain * 0.10,
        0.47 + grain * 0.08,
        0.31 + grain * 0.06,
    ], axis=-1) * 255.0
    save_rgb(alb, "fde_albedo.png")
    save_rgb(height_to_normal(grain, 1.6), "fde_normal.png")
    save_orm(0.88 + grain * 0.12, 0.34 + (1.0 - grain) * 0.16, np.full((SIZE, SIZE), 0.55, dtype=np.float32), "fde_orm.png")


def build_tactical_polymer() -> None:
    # Micro-stippled + diamond grip pattern
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    diamond = np.abs(np.sin((xx + yy) * 0.18) * np.sin((xx - yy) * 0.18))
    micro = fbm_noise(SIZE, 51, [(128, 0.5), (384, 0.5)])
    h = np.clip(diamond * 0.60 + micro * 0.40, 0.0, 1.0)
    alb = np.stack([
        0.075 + h * 0.035,
        0.080 + h * 0.035,
        0.090 + h * 0.040,
    ], axis=-1) * 255.0
    save_rgb(alb, "polymer_albedo.png")
    save_rgb(height_to_normal(h, 2.8), "polymer_normal.png")
    save_orm(0.76 + h * 0.24, 0.46 + (1.0 - h) * 0.22, np.full((SIZE, SIZE), 0.06, dtype=np.float32), "polymer_orm.png")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_gunmetal()
    build_ak_wood()
    build_bakelite()
    build_fde_cerakote()
    build_tactical_polymer()
    print("Generated 1024x1024 UE5-style weapon PBR textures in", OUT_DIR)


if __name__ == "__main__":
    main()
