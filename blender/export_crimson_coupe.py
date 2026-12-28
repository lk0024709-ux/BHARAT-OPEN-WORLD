"""Headless Blender exporter for Crimson GR Sports Coupe."""
import os
import sys
import bpy

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BLENDER_DIR, ".."))
sys.path.insert(0, BLENDER_DIR)

import build_crimson_coupe


def main():
    build_crimson_coupe.build()
    out = os.path.join(ROOT_DIR, "assets/vehicles/crimson_gt_coupe.glb")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
    )
    print("Exported:", out)


if __name__ == "__main__":
    main()
