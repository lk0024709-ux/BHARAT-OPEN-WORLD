"""UE5-Grade High-Poly UMP-45 Tactical SMG + Trijicon MRO Red-Dot Optic with 1024x1024 PBR Textures."""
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
    poly = make_textured_pbr("UMP_MattePolymerPBR", "polymer", tint=(1.25, 1.25, 1.28), metallic=0.06, roughness=0.52, normal_strength=0.75)
    grip_poly = make_textured_pbr("UMP_DiamondStippleGripPBR", "polymer", metallic=0.04, roughness=0.68, normal_strength=1.45)
    steel = make_textured_pbr("UMP_BoltBarrelSteelPBR", "gunmetal", metallic=0.92, roughness=0.26, normal_strength=0.85)
    optic_mat = make_textured_pbr("UMP_AnodizedOpticPBR", "gunmetal", tint=(0.75, 0.78, 0.82), metallic=0.86, roughness=0.22, normal_strength=0.6)
    brass = make_solid_pbr("UMP_AmmoBrassPBR", (0.86, 0.68, 0.24), metallic=0.94, roughness=0.20)
    lens_mat = make_solid_pbr("UMP_OpticRubyLensPBR", (0.16, 0.04, 0.06), metallic=0.25, roughness=0.04, coat=1.0, emission=(0.85, 0.14, 0.14))
    red_mark = make_solid_pbr("UMP_SelectorRedPBR", (0.85, 0.10, 0.10), metallic=0.0, roughness=0.38)
    white_mark = make_solid_pbr("UMP_SelectorWhitePBR", (0.92, 0.92, 0.94), metallic=0.0, roughness=0.40)

    # 1. Polymer Upper & Lower Receivers + Recessed Ejection Port + Steel Bolt Face + Push Pins + Markings
    add_box("UpperReceiver", (0.06, 0.0, 0.036), (0.38, 0.042, 0.054), poly, bevel=0.005, segs=5)
    add_box("LowerReceiver", (-0.01, 0.0, -0.010), (0.20, 0.038, 0.044), poly, bevel=0.004, segs=5)
    add_box("EjectionPortBolt", (0.08, -0.018, 0.036), (0.066, 0.010, 0.024), steel, bevel=0.002, segs=4)
    add_box("ChargingHandleSlot", (0.17, -0.020, 0.048), (0.085, 0.004, 0.008), steel, bevel=0.001, segs=2)
    add_cyl("ChargingHandleKnob", (0.14, -0.021, 0.048), (0.14, -0.042, 0.054), 0.005, 0.006, 20, poly)
    for px, pz in ((-0.105, -0.005), (-0.025, -0.018), (0.065, -0.005)):
        add_cyl(f"TakedownPin_{px}", (px, -0.022, pz), (px, 0.022, pz), 0.0036, 0.0036, 20, steel)

    add_cyl("SafetySelectorDrum", (-0.06, -0.022, 0.002), (-0.06, 0.022, 0.002), 0.0065, 0.0065, 20, poly)
    add_box("SelectorLeverL", (-0.050, -0.023, 0.004), (0.020, 0.005, 0.006), poly, bevel=0.0012, segs=3, rot_y=-0.35)
    add_box("FireMarkRed", (-0.042, -0.020, -0.004), (0.014, 0.002, 0.0035), red_mark, bevel=0.0005, segs=2)
    add_box("SafeMarkWhite", (-0.072, -0.020,  0.008), (0.010, 0.002, 0.0035), white_mark, bevel=0.0005, segs=2)

    # 2. Chamfered 4-Sided Picatinny Rails
    add_picatinny_rail("TopRail", -0.075, 0.185, 0.0, 0.064, 0.013, 0.0065, 0.022, 0.006, poly)
    add_picatinny_rail("BotRail",  0.110, 0.240, 0.0, 0.008, 0.015, 0.0065, 0.020, -0.0055, poly)
    for sx in range(8):
        rx = 0.12 + sx * 0.015
        add_box(f"SideRailL_{sx}", (rx, -0.0235, 0.028), (0.007, 0.005, 0.016), poly, bevel=0.001, segs=2)
        add_box(f"SideRailR_{sx}", (rx,  0.0235, 0.028), (0.007, 0.005, 0.016), poly, bevel=0.001, segs=2)

    # 3. High-Poly Trijicon MRO Red-Dot Optic + Hollow Housing + Rheostat Dial + Turrets + Ruby Lenses
    add_box("OpticMountBase", (0.01, 0.0, 0.080), (0.046, 0.026, 0.022), optic_mat, bevel=0.003, segs=4)
    add_cyl("MountCrossBolt", (0.01, -0.016, 0.074), (0.01, 0.016, 0.074), 0.0042, 0.0042, 20, steel)
    add_hollow_tube("OpticMainBody", (-0.028, 0.0, 0.108), (0.036, 0.0, 0.108), 0.0215, 0.0180, 48, optic_mat)
    add_hollow_tube("OpticObjectiveBell", (0.036, 0.0, 0.108), (0.054, 0.0, 0.108), 0.0250, 0.0205, 48, optic_mat)
    add_cyl("OpticBrightnessDial", (0.008, 0.0, 0.125), (0.008, 0.0, 0.143), 0.0125, 0.0115, 32, optic_mat)
    add_cyl("OpticWindageTurret", (0.010, -0.020, 0.108), (0.010, -0.031, 0.108), 0.0072, 0.0072, 24, optic_mat)
    add_cyl("OpticLensFront", (0.042, 0.0, 0.108), (0.046, 0.0, 0.108), 0.020, 0.020, 32, lens_mat)
    add_cyl("OpticLensRear", (-0.025, 0.0, 0.108), (-0.022, 0.0, 0.108), 0.0175, 0.0175, 32, lens_mat)

    # Iron Sights
    add_box("RearSight", (-0.115, 0.0, 0.072), (0.022, 0.022, 0.022), poly, bevel=0.0025, segs=4)
    add_box("FrontSightHood", (0.232, 0.0, 0.074), (0.022, 0.022, 0.028), poly, bevel=0.0025, segs=4)

    # 4. Sculpted Hollow Skeleton Folding Stock + Latch + Rubber Buttpad + QD Loop
    add_box("StockHinge", (-0.138, 0.0, 0.024), (0.028, 0.036, 0.044), poly, bevel=0.004, segs=5)
    add_cyl("StockHingePin", (-0.138, 0.018, 0.002), (-0.138, 0.018, 0.046), 0.004, 0.004, 20, steel)
    add_box("StockButtplate", (-0.375, 0.0, -0.024), (0.022, 0.034, 0.105), grip_poly, bevel=0.004, segs=5, subsurf=1)
    add_cyl("StockTopStrut", (-0.145, 0.0, 0.036), (-0.370, 0.0, 0.018), 0.0115, 0.010, 28, poly)
    add_cyl("StockBotStrut", (-0.145, 0.0, 0.012), (-0.370, 0.0, -0.068), 0.0105, 0.010, 28, poly)
    add_cyl("StockMidBrace", (-0.255, 0.0, 0.026), (-0.265, 0.0, -0.032), 0.0095, 0.0095, 24, poly)
    add_cyl("StockQDSwivel", (-0.355, -0.018, -0.055), (-0.355, -0.025, -0.055), 0.005, 0.005, 16, steel)

    # 5. Stippled Grip, Trigger Guard, Curved 25-Round Magazine with Brass Witness Rounds
    add_box("PistolGrip", (-0.072, 0.0, -0.062), (0.038, 0.028, 0.098), grip_poly, bevel=0.0055, segs=5, subsurf=1, rot_y=-0.34)
    add_box("TriggerGuard", (-0.018, 0.0, -0.044), (0.058, 0.014, 0.005), poly, bevel=0.0015, segs=3)
    add_box("Trigger", (-0.022, 0.0, -0.028), (0.006, 0.006, 0.022), steel, bevel=0.0015, segs=3, rot_y=0.24)
    add_box("MagReleasePaddle", (0.032, 0.0, -0.034), (0.008, 0.018, 0.020), poly, bevel=0.0015, segs=3)

    n_arc = 18
    front_arc = [(0.088 + 0.085 * (t ** 1.3), -0.020 - 0.175 * t) for t in [i / float(n_arc) for i in range(n_arc + 1)]]
    back_arc = [(0.044 + 0.078 * (t ** 1.3), -0.020 - 0.195 * t) for t in [i / float(n_arc) for i in range(n_arc, -1, -1)]]
    add_loft_y("SMGMagazine", front_arc + back_arc, 0.013, 0.12, poly, subsurf=1)
    add_box("MagWitnessSlotL", (0.106, -0.0135, -0.105), (0.012, 0.0025, 0.095), steel, bevel=0.0005, segs=2, rot_y=0.38)
    for bi in range(4):
        bz = -0.070 - bi * 0.020
        bx = 0.090 + bi * 0.008
        add_cyl(f"WitnessRound_{bi}", (bx - 0.004, -0.0152, bz), (bx + 0.006, -0.0152, bz), 0.003, 0.003, 12, brass)
    add_box("MagFloorplate", (0.148, 0.0, -0.205), (0.052, 0.029, 0.009), grip_poly, bevel=0.0025, segs=4, rot_y=0.38)

    # 6. Hollow 64-Seg Barrel + 3-Lug Flash Mount + Thread Protector
    add_hollow_tube("StubBarrelHollow", (0.245, 0.0, 0.034), (0.298, 0.0, 0.034), 0.0108, 0.0054, 64, steel)
    add_hollow_tube("BarrelThreeLug", (0.276, 0.0, 0.034), (0.292, 0.0, 0.034), 0.0132, 0.0105, 32, steel)
    print("UE5 High-Poly UMP-45 Tactical built cleanly!")


build()
