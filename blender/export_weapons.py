"""Headless Blender exporter for all 3 High-Poly BHARAT weapons."""
import os
import sys
import bpy

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.abspath(os.path.join(BLENDER_DIR, ".."))
sys.path.insert(0, BLENDER_DIR)

import build_ak74
import build_scar
import build_ump


def export_glb(rel_path):
    out = os.path.join(ROOT_DIR, rel_path)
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


def main():
    build_ak74.build()
    export_glb("assets/weapons/ak74_alpha.glb")

    build_scar.build()
    export_glb("assets/weapons/scar_tan_rifle.glb")

    build_ump.build()
    export_glb("assets/weapons/ump_tactical_smg.glb")


if __name__ == "__main__":
    main()
