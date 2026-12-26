extends Node
## SettingsManager: Stores Android performance budgets and user preferences.

signal settings_changed

enum DensityProfile {
	BALANCED = 0,
	BALANCED_HIGH = 1,
	HIGH = 2
}

var target_fps: int = 30
var density_profile: DensityProfile = DensityProfile.BALANCED_HIGH
var forward_prefetch_min_m: float = 600.0
var forward_prefetch_max_m: float = 1000.0
var max_active_npcs: int = 18
var max_traffic_vehicles: int = 10
var max_physics_vehicles: int = 6
var master_volume_db: float = 0.0
var touch_controls_enabled: bool = true

func _ready() -> void:
	Engine.max_fps = target_fps
	if OS.get_name() != "Android":
		# Desktop/Editor testing still exposes touch HUD option cleanly
		touch_controls_enabled = true

func set_density_profile(profile: DensityProfile) -> void:
	density_profile = profile
	match profile:
		DensityProfile.BALANCED:
			max_active_npcs = 12
			max_traffic_vehicles = 6
			max_physics_vehicles = 5
		DensityProfile.BALANCED_HIGH:
			max_active_npcs = 18
			max_traffic_vehicles = 10
			max_physics_vehicles = 6
		DensityProfile.HIGH:
			max_active_npcs = 20
			max_traffic_vehicles = 12
			max_physics_vehicles = 8
	settings_changed.emit()
