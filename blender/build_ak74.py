"""UE5-Grade High-Poly AK-74M Assault Rifle with 1024x1024 PBR Textures & micro-details."""
import os
import sys

BLENDER_DIR = os.path.dirname(os.path.abspath(__file__))
if BLENDER_DIR not in sys.path:
    sys.path.insert(0, BLENDER_DIR)

from ue5_weapon_helpers import (
    clear_scene, make_textured_pbr, make_solid_pbr,
    add_box, add_cyl, add_hollow_tube, add_loft_y,
)


def build():
    clear_scene()
    gunmetal = make_textured_pbr("AK_GunmetalSteelPBR", "gunmetal", metallic=0.88, roughness=0.34, normal_strength=0.95)
    chrome_bolt = make_solid_pbr("AK_FlutedChromeBoltPBR", (0.72, 0.74, 0.78), metallic=0.96, roughness=0.18)
    wood = make_textured_pbr("AK_LacqueredWoodPBR", "ak_wood", metallic=0.02, roughness=0.28, coat=0.75, normal_strength=1.0)
    bakelite = make_textured_pbr("AK_BakeliteMagPBR", "bakelite", metallic=0.03, roughness=0.32, coat=0.55, normal_strength=0.85)
    grip_mat = make_textured_pbr("AK_BakeliteGripPBR", "bakelite", tint=(0.68, 0.52, 0.45), metallic=0.02, roughness=0.45, normal_strength=1.2)
    grip_knurl = make_textured_pbr("AK_KnurledCheckeringPBR", "polymer", tint=(0.55, 0.25, 0.14), metallic=0.02, roughness=0.55, normal_strength=1.4)

    # 1. Stamped Steel Receiver + Rear Trunnion + Side Dovetail Rail + 16 Domed Rivets
    add_box("ReceiverMain", (-0.01, 0.0, 0.014), (0.26, 0.036, 0.066), gunmetal, bevel=0.0035, segs=5)
    add_box("MagwellDimpleL", (0.045, -0.0185, -0.006), (0.034, 0.004, 0.014), gunmetal, bevel=0.0015, segs=3)
    add_box("MagwellDimpleR", (0.045,  0.0185, -0.006), (0.034, 0.004, 0.014), gunmetal, bevel=0.0015, segs=3)
    add_box("SideOpticRail", (-0.055, 0.020, 0.022), (0.105, 0.007, 0.022), gunmetal, bevel=0.0015, segs=3)
    add_box("RearTrunnionTang", (-0.145, 0.0, 0.040), (0.032, 0.022, 0.008), gunmetal, bevel=0.0015, segs=3)
    for rx in (-0.125, -0.105, -0.072, 0.065, 0.088, 0.108):
        add_cyl(f"RivetL_{rx}", (rx, -0.020, 0.022), (rx, -0.016, 0.022), 0.0032, 0.0024, 16, gunmetal)
        add_cyl(f"RivetR_{rx}", (rx,  0.016, 0.022), (rx,  0.020, 0.022), 0.0024, 0.0032, 16, gunmetal)
    # Trigger pins
    for px in (-0.062, -0.036):
        add_cyl(f"TriggerPin_{px}", (px, -0.020, -0.004), (px, 0.020, -0.004), 0.0028, 0.0028, 16, chrome_bolt)

    # 2. Ribbed Top Dust Cover + Fluted Chrome Bolt Carrier + Selector Lever
    add_loft_y("DustCover", [(-0.142, 0.047), (-0.126, 0.078), (0.085, 0.078), (0.122, 0.056), (0.122, 0.047)], 0.017, 0.22, gunmetal, subsurf=1)
    for rib in range(5):
        add_box(f"DustRib_{rib}", (-0.095 + rib * 0.036, 0.0, 0.079), (0.011, 0.024, 0.004), gunmetal, bevel=0.0012, segs=3)
    add_box("BoltCarrierVisible", (0.045, -0.015, 0.044), (0.092, 0.014, 0.020), chrome_bolt, bevel=0.0025, segs=4)
    add_cyl("ChargingStem", (0.052, -0.017, 0.044), (0.052, -0.042, 0.044), 0.0055, 0.0075, 24, chrome_bolt)
    add_cyl("ChargingKnob", (0.052, -0.042, 0.044), (0.052, -0.050, 0.048), 0.0075, 0.0055, 24, chrome_bolt)
    add_box("SelectorLever", (0.010, -0.021, 0.022), (0.115, 0.0045, 0.014), gunmetal, bevel=0.0018, segs=4, rot_y=0.07)
    add_box("SelectorFingerTab", (-0.045, -0.025, 0.016), (0.014, 0.009, 0.008), gunmetal, bevel=0.0015, segs=3)

    # 3. Sculpted Lacquered Birch Wood Buttstock + Recessed Lightening Slots + Buttplate + Screws
    add_loft_y("Buttstock", [
        (-0.422, -0.092), (-0.422, 0.018), (-0.140, 0.043), (-0.140, -0.015), (-0.285, -0.042)
    ], 0.0195, 0.16, wood, subsurf=2)
    add_box("ButtstockRecessL", (-0.312, -0.0185, -0.016), (0.145, 0.005, 0.024), grip_mat, bevel=0.002, segs=4, rot_y=-0.12)
    add_box("ButtstockRecessR", (-0.312,  0.0185, -0.016), (0.145, 0.005, 0.024), grip_mat, bevel=0.002, segs=4, rot_y=-0.12)
    add_box("Buttplate", (-0.426, 0.0, -0.037), (0.010, 0.036, 0.112), gunmetal, bevel=0.003, segs=4)
    add_cyl("ButtScrewTop", (-0.432, 0.0, 0.005), (-0.422, 0.0, 0.005), 0.0035, 0.0035, 16, chrome_bolt)
    add_cyl("ButtScrewBot", (-0.432, 0.0, -0.075), (-0.422, 0.0, -0.075), 0.0035, 0.0035, 16, chrome_bolt)
    add_cyl("SlingSwivelLoop", (-0.382, 0.0, -0.078), (-0.382, 0.0, -0.098), 0.0035, 0.0035, 20, gunmetal)

    # 4. Diamond-Checkered Bakelite Pistol Grip + Trigger Guard + Curved Trigger + Mag Catch
    add_box("PistolGripCore", (-0.105, 0.0, -0.072), (0.036, 0.028, 0.115), grip_mat, bevel=0.006, segs=5, subsurf=1, rot_y=-0.30)
    add_box("PistolGripPanelL", (-0.105, -0.0135, -0.074), (0.024, 0.004, 0.088), grip_knurl, bevel=0.0018, segs=3, rot_y=-0.30)
    add_box("PistolGripPanelR", (-0.105,  0.0135, -0.074), (0.024, 0.004, 0.088), grip_knurl, bevel=0.0018, segs=3, rot_y=-0.30)
    add_box("GripFerrule", (-0.090, 0.0, -0.022), (0.040, 0.030, 0.010), gunmetal, bevel=0.002, segs=3, rot_y=-0.30)
    add_box("TriggerGuardBottom", (-0.042, 0.0, -0.052), (0.062, 0.014, 0.004), gunmetal, bevel=0.0015, segs=3)
    add_box("TriggerGuardFront", (-0.012, 0.0, -0.034), (0.005, 0.014, 0.038), gunmetal, bevel=0.0015, segs=3)
    add_box("TriggerCurved", (-0.048, 0.0, -0.032), (0.006, 0.006, 0.026), chrome_bolt, bevel=0.0015, segs=4, rot_y=0.28)
    add_box("MagCatchPaddle", (-0.004, 0.0, -0.026), (0.011, 0.016, 0.024), gunmetal, bevel=0.002, segs=3)

    # 5. High-Poly Curved 30-Round Bakelite Magazine + Molded Ribs + Steel Floorplate
    n_arc = 20
    front_arc = [(0.072 + 0.098 * (t ** 1.6), -0.018 - 0.215 * t) for t in [i / float(n_arc) for i in range(n_arc + 1)]]
    back_arc = [(0.006 + 0.088 * (t ** 1.6), -0.018 - 0.200 * t) for t in [i / float(n_arc) for i in range(n_arc, -1, -1)]]
    add_loft_y("BakeliteMagazine", front_arc + back_arc, 0.014, 0.12, bakelite, subsurf=1)
    add_box("MagFloorplate", (0.138, 0.0, -0.228), (0.074, 0.031, 0.009), gunmetal, bevel=0.0025, segs=4, rot_y=0.22)
    add_cyl("MagLockButton", (0.138, 0.0, -0.235), (0.138, 0.0, -0.230), 0.005, 0.005, 16, chrome_bolt)

    # 6. Sculpted Wooden Handguards + Steel Retainer + Lever + Palm Grooves
    add_loft_y("LowerHandguard", [(0.120, -0.018), (0.120, 0.038), (0.282, 0.036), (0.296, 0.018), (0.260, -0.018)], 0.020, 0.16, wood, subsurf=2)
    add_loft_y("UpperHandguard", [(0.125, 0.042), (0.125, 0.070), (0.275, 0.068), (0.275, 0.042)], 0.016, 0.20, wood, subsurf=2)
    add_box("HandguardGrooveL", (0.202, -0.020, 0.012), (0.115, 0.005, 0.016), grip_mat, bevel=0.0018, segs=3)
    add_box("HandguardGrooveR", (0.202,  0.020, 0.012), (0.115, 0.005, 0.016), grip_mat, bevel=0.0018, segs=3)
    add_box("HandguardRetainer", (0.288, 0.0, 0.022), (0.014, 0.036, 0.042), gunmetal, bevel=0.002, segs=4)

    # 7. Tangent Rear Sight, Hollow 64-Seg Barrel & Gas Tube, Cleaning Rod, Front Sight & Ported AK-74 Muzzle Brake
    add_box("RearSightBlock", (0.125, 0.0, 0.068), (0.044, 0.024, 0.026), gunmetal, bevel=0.003, segs=4)
    add_box("RearSightLeaf", (0.132, 0.0, 0.083), (0.036, 0.014, 0.006), gunmetal, bevel=0.0015, segs=3)
    add_box("RearSightSlider", (0.128, 0.0, 0.087), (0.010, 0.018, 0.007), chrome_bolt, bevel=0.0015, segs=3)

    add_hollow_tube("GasTubeHollow", (0.27, 0.0, 0.056), (0.372, 0.0, 0.056), 0.0102, 0.0075, 48, gunmetal)
    add_cyl("GasBlock", (0.352, 0.0, 0.044), (0.382, 0.0, 0.044), 0.0145, 0.013, 48, gunmetal)
    add_hollow_tube("MainBarrelHollow", (0.11, 0.0, 0.032), (0.506, 0.0, 0.032), 0.0106, 0.0042, 64, gunmetal)
    add_cyl("CleaningRod", (0.28, 0.0, 0.014), (0.468, 0.0, 0.014), 0.0034, 0.0034, 24, chrome_bolt)
    add_box("BayonetLug", (0.375, 0.0, 0.016), (0.022, 0.012, 0.014), gunmetal, bevel=0.002, segs=3)

    add_box("FrontSightBase", (0.472, 0.0, 0.048), (0.024, 0.016, 0.034), gunmetal, bevel=0.002, segs=4)
    add_box("FrontSightHoodL", (0.472, -0.007, 0.072), (0.014, 0.003, 0.020), gunmetal, bevel=0.001, segs=3)
    add_box("FrontSightHoodR", (0.472,  0.007, 0.072), (0.014, 0.003, 0.020), gunmetal, bevel=0.001, segs=3)
    add_cyl("FrontSightDrum", (0.472, -0.009, 0.062), (0.472, 0.009, 0.062), 0.004, 0.004, 20, chrome_bolt)
    add_cyl("FrontSightPin", (0.472, 0.0, 0.062), (0.472, 0.0, 0.078), 0.0015, 0.001, 16, chrome_bolt)

    # Slotted 2-chamber hollow AK-74 muzzle brake
    add_hollow_tube("MuzzleRearChamber", (0.506, 0.0, 0.032), (0.542, 0.0, 0.032), 0.0138, 0.0065, 64, gunmetal)
    add_hollow_tube("MuzzleFrontChamber", (0.546, 0.0, 0.032), (0.576, 0.0, 0.032), 0.0146, 0.0070, 64, gunmetal)
    add_hollow_tube("MuzzleBridgeTop", (0.540, 0.0, 0.042), (0.548, 0.0, 0.042), 0.0045, 0.0015, 24, gunmetal)
    add_hollow_tube("MuzzleBridgeBot", (0.540, 0.0, 0.022), (0.548, 0.0, 0.022), 0.0045, 0.0015, 24, gunmetal)
    print("UE5 High-Poly AK-74M built cleanly!")


build()
