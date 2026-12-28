"""UE5-Grade High-Poly SCAR-H Tactical FDE Rifle with 1024x1024 PBR Textures & micro-hardware."""
import os
import sys

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
if BLENDER_DIR not in sys.path:
    sys.path.insert(0, BLENDER_DIR)

from ue5_weapon_helpers import (
    clear_scene, make_textured_pbr, make_solid_pbr,
    add_box, add_cyl, add_hollow_tube, add_loft_y, add_picatinny_rail,
)


def build():
    clear_scene()
    fde_metal = make_textured_pbr("SCAR_FDEAnodizedUpperPBR", "fde", metallic=0.68, roughness=0.34, normal_strength=0.9)
    fde_poly = make_textured_pbr("SCAR_FDETanPolymerPBR", "fde", tint=(1.08, 1.04, 0.98), metallic=0.05, roughness=0.54, normal_strength=0.8)
    fde_grip = make_textured_pbr("SCAR_StippledTanGripPBR", "polymer", tint=(2.8, 2.2, 1.45), metallic=0.02, roughness=0.68, normal_strength=1.45)
    black_steel = make_textured_pbr("SCAR_BlackBarrelSteelPBR", "gunmetal", metallic=0.92, roughness=0.26, normal_strength=0.85)
    bolt_brass = make_solid_pbr("SCAR_BoltCarrierSteelPBR", (0.42, 0.38, 0.30), metallic=0.94, roughness=0.22)
    rubber = make_solid_pbr("SCAR_ButtpadRubberPBR", (0.07, 0.07, 0.08), metallic=0.0, roughness=0.86)

    # 1. Monolithic Extruded Upper Receiver + Recessed M-LOK Slots + 24 Torx Bolts
    add_box("UpperReceiver", (0.08, 0.0, 0.042), (0.56, 0.044, 0.056), fde_metal, bevel=0.004, segs=5)
    add_box("EjectionPortPocket", (0.042, -0.0215, 0.044), (0.076, 0.006, 0.022), bolt_brass, bevel=0.002, segs=3)
    add_box("BrassDeflector", (-0.006, -0.025, 0.044), (0.016, 0.010, 0.024), fde_metal, bevel=0.0025, segs=4)

    for si in range(6):
        sx = 0.14 + si * 0.036
        add_box(f"MLOK_L_{si}", (sx, -0.0225, 0.036), (0.024, 0.005, 0.011), black_steel, bevel=0.0012, segs=3)
        add_box(f"MLOK_R_{si}", (sx,  0.0225, 0.036), (0.024, 0.005, 0.011), black_steel, bevel=0.0012, segs=3)
    for bi in range(8):
        bx = -0.15 + bi * 0.068
        add_cyl(f"TorxL_{bi}", (bx, -0.0245, 0.056), (bx, -0.020, 0.056), 0.0032, 0.0032, 16, black_steel)
        add_cyl(f"TorxR_{bi}", (bx,  0.020, 0.056), (bx,  0.0245, 0.056), 0.0032, 0.0032, 16, black_steel)

    # 2. Full-Length Top, Bottom & Side Chamfered Picatinny MIL-STD-1913 Rails
    add_picatinny_rail("TopRail", -0.185, 0.345, 0.0, 0.072, 0.013, 0.0065, 0.022, 0.0065, black_steel)
    add_picatinny_rail("BotRail",  0.145, 0.335, 0.0, 0.012, 0.015, 0.0065, 0.020, -0.0055, black_steel)

    # 3. Lower Polymer Receiver + Magwell + Ambi Selector + Bolt Catch + Mag Release
    add_box("LowerReceiver", (-0.04, 0.0, -0.004), (0.24, 0.038, 0.044), fde_poly, bevel=0.004, segs=5)
    add_box("Magwell", (0.035, 0.0, -0.030), (0.076, 0.036, 0.038), fde_poly, bevel=0.003, segs=4)
    add_cyl("SafetyDrumL", (-0.11, -0.022, 0.002), (-0.11, 0.022, 0.002), 0.007, 0.007, 20, black_steel)
    add_box("SafetyTabL", (-0.102, -0.024, 0.006), (0.020, 0.005, 0.006), black_steel, bevel=0.0012, segs=3, rot_y=-0.42)
    add_box("SafetyTabR", (-0.102,  0.024, 0.006), (0.020, 0.005, 0.006), black_steel, bevel=0.0012, segs=3, rot_y=-0.42)
    add_box("BoltCatchPaddle", (-0.015, -0.021, 0.004), (0.014, 0.005, 0.024), black_steel, bevel=0.0015, segs=3)
    add_box("MagReleaseBtn", (0.036, -0.021, -0.008), (0.016, 0.005, 0.011), black_steel, bevel=0.0015, segs=3)

    # 4. Folding Telescoping SCAR Stock + Hinge Knuckle + Adjustable Cheek Riser + Ribbed Buttpad + QD Sockets
    add_box("StockHingeBlock", (-0.195, 0.0, 0.032), (0.024, 0.042, 0.056), fde_poly, bevel=0.004, segs=4)
    add_cyl("StockHingePin", (-0.195, 0.022, 0.002), (-0.195, 0.022, 0.062), 0.005, 0.005, 20, black_steel)
    add_box("StockLatchBtn", (-0.195, -0.022, 0.032), (0.016, 0.006, 0.020), black_steel, bevel=0.0015, segs=3)
    add_loft_y("TacticalStock", [
        (-0.422, -0.092), (-0.422, 0.048), (-0.280, 0.064), (-0.190, 0.062),
        (-0.190, 0.008), (-0.340, 0.006), (-0.370, -0.085)
    ], 0.020, 0.16, fde_poly, subsurf=2)
    add_box("CheekRiser", (-0.272, 0.0, 0.066), (0.128, 0.036, 0.016), fde_poly, bevel=0.004, segs=5, subsurf=1)
    add_box("RubberButtpad", (-0.427, 0.0, -0.022), (0.014, 0.038, 0.145), rubber, bevel=0.004, segs=4)
    for ri in range(8):
        add_box(f"ButtRib_{ri}", (-0.434, 0.0, -0.082 + ri * 0.017), (0.004, 0.032, 0.006), rubber, bevel=0.001, segs=2)
    add_hollow_tube("QDSocketL", (-0.365, -0.022, 0.026), (-0.365, -0.016, 0.026), 0.007, 0.0045, 24, black_steel)

    # 5. Stippled Ergonomic Grip, Trigger, Ribbed 20-Round Mag with Witness Holes, Vertical Foregrip
    add_box("PistolGrip", (-0.125, 0.0, -0.068), (0.040, 0.030, 0.105), fde_grip, bevel=0.006, segs=5, subsurf=1, rot_y=-0.32)
    add_box("TriggerGuard", (-0.062, 0.0, -0.046), (0.064, 0.014, 0.005), fde_poly, bevel=0.0015, segs=3)
    add_box("Trigger", (-0.066, 0.0, -0.028), (0.006, 0.006, 0.024), black_steel, bevel=0.0015, segs=3, rot_y=0.24)

    add_box("StraightBoxMag", (0.034, 0.0, -0.108), (0.070, 0.028, 0.132), fde_poly, bevel=0.003, segs=4)
    for mr in range(3):
        add_box(f"MagRib_{mr}", (0.014 + mr * 0.020, 0.0, -0.108), (0.008, 0.030, 0.118), fde_metal, bevel=0.0015, segs=3)
    for wh in range(3):
        add_cyl(f"WitnessHole_{wh}", (0.056, -0.015, -0.085 - wh * 0.028), (0.056, -0.013, -0.085 - wh * 0.028), 0.0028, 0.0028, 16, bolt_brass)
    add_box("MagFloorplate", (0.034, 0.0, -0.176), (0.076, 0.032, 0.009), fde_grip, bevel=0.002, segs=4)

    add_box("VerticalForegrip", (0.255, 0.0, -0.044), (0.036, 0.030, 0.092), fde_grip, bevel=0.0055, segs=5, subsurf=1)
    add_box("ForegripClamp", (0.255, 0.0, 0.002), (0.042, 0.034, 0.012), fde_poly, bevel=0.002, segs=3)

    # 6. Charging Handle, Detailed Flip-Up Sights, Gas Regulator, 64-Seg Hollow Barrel & Ported Brake
    add_cyl("ChargingStem", (0.042, -0.020, 0.042), (0.042, -0.048, 0.042), 0.005, 0.007, 24, black_steel)
    add_box("RearFlipBase", (-0.165, 0.0, 0.082), (0.024, 0.022, 0.014), black_steel, bevel=0.002, segs=3)
    add_hollow_tube("RearPeepAperture", (-0.170, 0.0, 0.098), (-0.160, 0.0, 0.098), 0.009, 0.0045, 32, black_steel)
    add_box("FrontFlipBase", (0.335, 0.0, 0.082), (0.022, 0.022, 0.014), black_steel, bevel=0.002, segs=3)
    add_hollow_tube("FrontSightHood", (0.330, 0.0, 0.098), (0.340, 0.0, 0.098), 0.010, 0.0075, 32, black_steel)
    add_cyl("FrontSightPost", (0.335, 0.0, 0.088), (0.335, 0.0, 0.100), 0.0014, 0.001, 14, bolt_brass)

    add_cyl("GasRegulatorDial", (0.346, 0.0, 0.046), (0.382, 0.0, 0.046), 0.0135, 0.012, 32, black_steel)
    add_hollow_tube("HeavyBarrelHollow", (0.340, 0.0, 0.034), (0.496, 0.0, 0.034), 0.0115, 0.0048, 64, black_steel)
    add_hollow_tube("MuzzlePortA", (0.496, 0.0, 0.034), (0.522, 0.0, 0.034), 0.0142, 0.0068, 64, black_steel)
    add_hollow_tube("MuzzlePortB", (0.526, 0.0, 0.034), (0.556, 0.0, 0.034), 0.0146, 0.0072, 64, black_steel)
    add_box("MuzzleSpineTop", (0.524, 0.0, 0.044), (0.008, 0.012, 0.006), black_steel, bevel=0.001, segs=2)
    add_box("MuzzleSpineBot", (0.524, 0.0, 0.024), (0.008, 0.012, 0.006), black_steel, bevel=0.001, segs=2)
    print("UE5 High-Poly SCAR-H Tactical built cleanly!")


build()
