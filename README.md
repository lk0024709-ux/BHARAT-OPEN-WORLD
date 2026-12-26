# BHARAT: OPEN WORLD — *THE ALPHA*

An original, India-inspired, offline-first 3D open-world action game built with **Godot 4 (Mobile Renderer)** for **Android**.

> *"They took his father. He built an empire for revenge."*

## Confirmed Design Choices
- **Starting City**: Jaipur (Old City / Pink City District → Palace District → Outer Ring → NH-48 Highway Junction → Aravalli Rural Edge)
- **Distance Scale**: Near-realistic (`1 unit = 1 metre`), backed by sector-based floating-origin rebasing (`WorldCoordinate`, 2048 m sectors) to eliminate precision jitter across 1000+ km corridors.
- **World Density**: Balanced-High (Android 30 FPS target, MultiMesh repeated props, LOD cutoffs, 10–18 active NPCs, 5–10 traffic vehicles).

## Implemented Phases
- **Phase 1: Foundation**
  - Godot 4.3 Mobile renderer configuration (`project.godot`, `export_presets.cfg`, GitHub Actions Android APK workflow)
  - One-directional manager/autoload architecture (`SettingsManager`, `SaveManager`, `AudioManager`, `EconomyManager`, `WorldManager`, `StreamingManager`, `PlayerManager`, `PoliceManager`, `TrafficManager`, `MissionManager`, `MetroManager`, `RailManager`, `FlightManager`, `GameManager`)
  - 25-city Bharat World Graph + 10 highway corridors + Jaipur Metro, Express Rail & Bharat Airways data schemas
  - Threaded predictive world streaming (`ResourceLoader.load_threaded_request`, 600–1000 m velocity look-ahead, frame-budgeted instantiation)
  - Versioned atomic save/load system (`slot_0.json` + `.bak` rotation)
  - Third-person Ragav (`THE ALPHA`) controller + driveable Sedan & Motorcycle + Android touch controls
- **Phase 2: First City (Jaipur)**
  - Authored `jaipur_old_city_chunk.tscn` (Surya Pol gate, RAGA Safehouse, Karan's Custom Garage, Badi Chaupar Metro kiosk, starter vehicles)
  - Authored `highway_segment_256.tscn` (NH-48 Expressway gantry & Bharat Fuel Rest Stop)
  - Deterministic modular `JaipurChunkBuilder` connecting Jaipur Old City → Palace District → Outer Ring → NH-48 Corridor → Aravalli Rural Edge
  - Ambient Jaipur traffic & pedestrian pools + Act I missions (`Buried Case File`, `The Alpha Protocol`)
  - Layered World Map UI (`M` key / Map button) with toggleable Highways, Metro, Rail, Flight & Mission layers plus working Jaipur Metro ticketed fast travel

## Controls
- **Walk / Drive**: `W A S D` or Arrow keys (or on-screen Android D-Pad)
- **Sprint**: `Shift`
- **Camera Orbit**: Hold Right Mouse Button + Drag (or right-side screen drag on touch)
- **Enter / Exit Vehicle**: `E` (or `DRIVE / E` button)
- **World Map**: `M` (or `Map (M)` button)
- **Horn**: `H`
- **Pause**: `Esc`

## PBR Assets & Blender Pipeline
- **512×512 PBR Textures** (`assets/textures/`): Seamless Albedo, Tangent-Space Normal, Roughness, AO, and ORM maps for Jaipur Pink Sandstone, Asphalt Roads, Aravalli Earth, and Metallic Vehicle Paint.
- **PBR `.glb` 3D Assets** (`assets/buildings/`, `assets/vehicles/`, `assets/characters/`): `jaipur_haveli.glb`, `surya_pol_gate.glb`, `sedan_amber.glb`, `bike_alpha.glb`, `auto_rickshaw.glb`, `ragav_alpha.glb`.
- **Blender Script (`blender/generate_bharat_pbr_assets.py`)**: Run inside Blender APK / Desktop Scripting (`blender --background --python blender/generate_bharat_pbr_assets.py`) or via `.github/workflows/blender-pbr-assets.yml` (`blender` or `cpp` backend) to regenerate curved, lathed, arched Principled BSDF PBR `.glb` models straight to GitHub.
- **C++20 Native Mesh Generator (`cpp/bharat_mesh_gen.cpp`)**: Build and run natively on Android/Termux or Linux (`make -C cpp run`) to generate all 6 lathed, lofted, arched PBR `.glb` models with embedded textures in milliseconds.

## Opening & Exporting
1. Open `BHARAT_OPEN_WORLD/project.godot` in **Godot 4.3+**.
2. Press **Play (`F5`)** to launch `scenes/bootstrap/main.tscn`.
3. For Android APK builds, install Godot 4 Android Export Templates and export the `Android` preset (`export_presets.cfg`), or trigger `.github/workflows/android-apk.yml`.
