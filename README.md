# Low-End-First Open-World Android Game (Godot 4)

Built for **4 GB RAM**, **Snapdragon 430/450-class CPUs**, **Adreno 505/506 GPUs**, and comparable entry-level **Unisoc** devices, targeting sustained **30 FPS (33.3 ms)**.

## Technical Choices
- **Engine**: Godot `4.8-stable` (GDScript)
- **Renderer**: `gl_compatibility` (OpenGL ES 3.0) — no Vulkan, no Forward+, no Blender/bpy dependency
- **Internal Resolution**: `540p` (`960x540` initial), dynamically scalable between `432p` and `720p`
- **Android ABIs**: `arm64-v8a` + `armeabi-v7a` in [export_presets.cfg](export_presets.cfg)

## Core Systems (12 Autoloads)
1. `DeviceCapabilityManager` — probes CPU/GPU/RAM and classifies hardware tier (`ULTRA_LOW`..`HIGH`)
2. `QualityManager` — adaptive quality (`Ultra Low`, `Low`, `Balanced`, `High`) using a 2.5s sampling window, 6s cooldown, and 2-window upgrade hysteresis
3. `MemoryManager` — enforces 600–750 MB process RAM and 150–220 MB GPU texture residency budgets with pressure signals
4. `ResolutionManager` — aspect-aware viewport resolution scaling (`540p` initial, up to `720p`)
5. `ThermalManager` — sysfs thermal zone monitoring (when readable) + sustained frame-time drift detector
6. `WorldManager` — world coordination, single `DirectionalLight3D`, cheap ambient lighting, simple distance fog
7. `ChunkManager` — streams `40m x 40m` chunks with 3 detail levels (`NEAR`, `MID`, `FAR`), MultiMesh vegetation, HLOD proxies, and automatic unloading
8. `LODManager` — budgeted 3-tier LOD + HLOD visibility controller
9. `AssetStreamingManager` — threaded `ResourceLoader` queue with LRU cache trimming
10. `NPCManager` — distance-tiered NPCs (`2–3` full + `4–6` simplified in Ultra Low, reduced distant animation rate)
11. `TrafficManager` — pooled kinematic traffic vehicles + bullet/FX pools
12. `ObjectPoolManager` — reusable node pooling with memory-pressure trimming

## Repeatable Benchmark Scene
Open [scenes/benchmark/benchmark.tscn](scenes/benchmark/benchmark.tscn) (auto-launched on Android or `--benchmark`) to test:
- 1 player character, 1 hero vehicle, modular buildings, `100+` MultiMesh vegetation instances, distance-tiered NPCs, streaming `40m` chunks, automated camera sweep, and daylight transitions.
- Exports telemetry JSON (`user://benchmark_report.json`) covering average FPS, frame-time percentiles (`p50`/`p95`/`p99`/`max`), CPU time, GPU time (where supported), memory, loading spikes, and thermal state.

## Validation Status
- **Headless Godot 4.8 import, unit tests, and Android APK build**: automated via [.github/workflows/android-apk.yml](.github/workflows/android-apk.yml).
- **Physical device 30 FPS validation**: not yet executed on physical Snapdragon 430/450 or Unisoc hardware; 30 FPS target remains unverified on physical hardware until tested on-device.
