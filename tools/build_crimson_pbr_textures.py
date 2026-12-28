#!/usr/bin/env python3
"""
Generates seamless PBR texture maps (Albedo, Normal, ORM) for the UE5-detail Crimson GR Coupe:
- crimson_paint_* (metallic clearcoat crimson flake)
- carbon_weave_* (2x2 diagonal twill carbon fiber weave)
- tire_tread_* (performance sports tire tread + sidewall grain)
- brake_rotor_* (brushed steel + cross-drilled ventilation pattern)
"""
import pathlib
import numpy as np
from PIL import Image

OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets" / "textures" / "vehicles"
SIZE = 512


def fbm(size: int, seed: int, octaves: list[tuple[int, float]]) -> np.ndarray:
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


def height_to_normal(h: np.ndarray, strength: float = 2.2) -> np.ndarray:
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


def build_crimson_paint() -> None:
    flake = fbm(SIZE, 101, [(64, 0.4), (192, 0.35), (384, 0.25)])
    alb = np.stack([
        0.78 + flake * 0.14,
        0.025 + flake * 0.035,
        0.015 + flake * 0.020,
    ], axis=-1) * 255.0
    save_rgb(alb, "crimson_paint_albedo.png")
    save_rgb(height_to_normal(flake, 0.35), "crimson_paint_normal.png")
    save_orm(
        np.full((SIZE, SIZE), 0.98, dtype=np.float32),
        0.10 + flake * 0.07,
        0.54 + flake * 0.18,
        "crimson_paint_orm.png",
    )


def build_carbon_weave() -> None:
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    # 2x2 diagonal twill weave pattern
    cell = 16
    u = (xx % cell) / float(cell)
    v = (yy % cell) / float(cell)
    diag = ((xx // (cell // 2)) + (yy // (cell // 2))) % 2
    fiber_x = 0.5 + 0.5 * np.sin(u * np.pi * 2.0)
    fiber_y = 0.5 + 0.5 * np.sin(v * np.pi * 2.0)
    h = np.where(diag == 0, fiber_x, fiber_y * 0.88)
    alb = np.stack([0.04 + h * 0.07, 0.042 + h * 0.072, 0.048 + h * 0.08], axis=-1) * 255.0
    save_rgb(alb, "carbon_weave_albedo.png")
    save_rgb(height_to_normal(h, 2.4), "carbon_weave_normal.png")
    save_orm(0.78 + h * 0.22, 0.16 + (1.0 - h) * 0.14, np.full((SIZE, SIZE), 0.22, dtype=np.float32), "carbon_weave_orm.png")


def build_tire_tread() -> None:
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    u = xx.astype(np.float32) / SIZE
    v = yy.astype(np.float32) / SIZE
    # Circumferential water channels + angled shoulder sipes
    chan = (np.abs(u - 0.30) < 0.03) | (np.abs(u - 0.50) < 0.03) | (np.abs(u - 0.70) < 0.03)
    sipe = np.sin((v * 28.0 + np.abs(u - 0.5) * 8.0) * np.pi * 2.0) > 0.72
    grain = fbm(SIZE, 202, [(128, 0.6), (384, 0.4)])
    groove = chan | (sipe & (np.abs(u - 0.5) > 0.12))
    h = np.where(groove, 0.15 + grain * 0.12, 0.78 + grain * 0.20)
    alb = np.stack([0.05 + h * 0.03, 0.05 + h * 0.03, 0.055 + h * 0.032], axis=-1) * 255.0
    save_rgb(alb, "tire_tread_albedo.png")
    save_rgb(height_to_normal(h, 3.2), "tire_tread_normal.png")
    save_orm(0.55 + h * 0.45, 0.80 + (1.0 - h) * 0.15, np.zeros((SIZE, SIZE), dtype=np.float32), "tire_tread_orm.png")


def build_brake_rotor() -> None:
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    cx, cy = SIZE * 0.5, SIZE * 0.5
    dx, dy = (xx - cx) / (SIZE * 0.5), (yy - cy) / (SIZE * 0.5)
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    # Brushed radial rings + cross-drilled holes
    rings = 0.5 + 0.5 * np.sin(r * 140.0)
    holes = np.zeros((SIZE, SIZE), dtype=bool)
    for k in range(18):
        a0 = (2.0 * np.pi * k) / 18.0
        for dr, da in [(0.52, 0.0), (0.64, 0.06), (0.76, 0.12), (0.86, 0.18)]:
            hx = dr * np.cos(a0 + da)
            hy = dr * np.sin(a0 + da)
            holes |= ((dx - hx) ** 2 + (dy - hy) ** 2) < (0.020 ** 2)
    h = np.where(holes, 0.05, 0.65 + rings * 0.25)
    alb_l = np.where(holes, 0.08, 0.56 + rings * 0.14) * 255.0
    alb = np.stack([alb_l, alb_l, alb_l], axis=-1)
    save_rgb(alb, "brake_rotor_albedo.png")
    save_rgb(height_to_normal(h, 2.8), "brake_rotor_normal.png")
    save_orm(np.where(holes, 0.20, 0.90), np.where(holes, 0.70, 0.24 + (1.0 - rings) * 0.14), np.where(holes, 0.1, 0.94), "brake_rotor_orm.png")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    build_crimson_paint()
    build_carbon_weave()
    build_tire_tread()
    build_brake_rotor()
    print("Generated vehicle PBR textures in", OUT_DIR)


if __name__ == "__main__":
    main()
