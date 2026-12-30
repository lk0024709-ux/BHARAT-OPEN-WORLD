extends Node
## Manages Ultra Low, Low, Balanced, and High quality profiles with stable frame-time windowing and hysteresis.

signal profile_changed(profile_id: int, profile_data: Dictionary)

enum QualityProfile {
	ULTRA_LOW,
	LOW,
	BALANCED,
	HIGH,
}

const TARGET_FPS := 30.0
const TARGET_FRAME_MS := 33.33
const SAMPLE_WINDOW_SEC := 2.5
const MIN_SAMPLES_FOR_ADAPT := 35
const ADAPT_COOLDOWN_SEC := 6.0
const DOWNGRADE_AVG_FPS := 28.0
const DOWNGRADE_P95_MS := 39.0
const UPGRADE_AVG_FPS := 33.5
const UPGRADE_P95_MS := 29.5
const UPGRADE_CONSECUTIVE_WINDOWS := 2

const PROFILES := {
	QualityProfile.ULTRA_LOW: {
		"name": "Ultra Low",
		"resolution_p": 540,
		"min_resolution_p": 432,
		"shadows_enabled": false,
		"shadow_size": 0,
		"vegetation_density": 0.35,
		"max_full_npcs": 3,
		"max_simplified_npcs": 5,
		"max_traffic": 2,
		"chunk_load_radius": 2,
		"chunk_unload_radius": 3,
		"texture_size": 256,
		"lod_bias": 0.65,
		"fog_enabled": true,
	},
	QualityProfile.LOW: {
		"name": "Low",
		"resolution_p": 540,
		"min_resolution_p": 480,
		"shadows_enabled": false,
		"shadow_size": 512,
		"vegetation_density": 0.60,
		"max_full_npcs": 4,
		"max_simplified_npcs": 6,
		"max_traffic": 4,
		"chunk_load_radius": 2,
		"chunk_unload_radius": 4,
		"texture_size": 256,
		"lod_bias": 0.85,
		"fog_enabled": true,
	},
	QualityProfile.BALANCED: {
		"name": "Balanced",
		"resolution_p": 600,
		"min_resolution_p": 540,
		"shadows_enabled": true,
		"shadow_size": 512,
		"vegetation_density": 0.85,
		"max_full_npcs": 6,
		"max_simplified_npcs": 10,
		"max_traffic": 6,
		"chunk_load_radius": 3,
		"chunk_unload_radius": 5,
		"texture_size": 512,
		"lod_bias": 1.0,
		"fog_enabled": true,
	},
	QualityProfile.HIGH: {
		"name": "High",
		"resolution_p": 720,
		"min_resolution_p": 600,
		"shadows_enabled": true,
		"shadow_size": 1024,
		"vegetation_density": 1.0,
		"max_full_npcs": 8,
		"max_simplified_npcs": 14,
		"max_traffic": 8,
		"chunk_load_radius": 3,
		"chunk_unload_radius": 5,
		"texture_size": 512,
		"lod_bias": 1.25,
		"fog_enabled": true,
	},
}

var current_profile: QualityProfile = QualityProfile.LOW
var adaptive_enabled: bool = true
var adaptation_count: int = 0
var _frame_times_ms: Array[float] = []
var _window_elapsed: float = 0.0
var _cooldown_remaining: float = 3.0
var _upgrade_streak: int = 0
var last_window_avg_fps: float = 30.0
var last_window_p95_ms: float = 33.3


func _ready() -> void:
	var initial_tier := DeviceCapabilityManager.detected_tier
	var mapped := QualityProfile.LOW
	match initial_tier:
		DeviceCapabilityManager.HardwareTier.ULTRA_LOW:
			mapped = QualityProfile.ULTRA_LOW
		DeviceCapabilityManager.HardwareTier.LOW:
			mapped = QualityProfile.LOW
		DeviceCapabilityManager.HardwareTier.BALANCED:
			mapped = QualityProfile.BALANCED
		DeviceCapabilityManager.HardwareTier.HIGH:
			mapped = QualityProfile.HIGH
	set_profile(mapped)


func _process(delta: float) -> void:
	if not adaptive_enabled:
		return
	var frame_ms: float = clampf(delta * 1000.0, 1.0, 250.0)
	_frame_times_ms.append(frame_ms)
	_window_elapsed += delta
	if _cooldown_remaining > 0.0:
		_cooldown_remaining = maxf(0.0, _cooldown_remaining - delta)

	if _window_elapsed >= SAMPLE_WINDOW_SEC:
		_evaluate_window()


func set_profile(profile_id: QualityProfile) -> void:
	current_profile = profile_id
	var data: Dictionary = get_active_settings()
	var target_res_p: int = int(data["resolution_p"])
	ResolutionManager.apply_target_height(target_res_p)
	_apply_rendering_quality(data)
	profile_changed.emit(current_profile, data)


func _apply_rendering_quality(data: Dictionary) -> void:
	var shadow_size: int = int(data["shadow_size"])
	if shadow_size > 0:
		RenderingServer.directional_shadow_atlas_set_size(shadow_size, false)


func get_active_settings() -> Dictionary:
	return PROFILES[current_profile].duplicate(true)


func get_profile_name() -> String:
	return str(PROFILES[current_profile]["name"])


func feed_synthetic_window(samples_ms: Array[float], bypass_cooldown: bool = false) -> int:
	## Deterministic helper for tests and offline calibration.
	_frame_times_ms = samples_ms.duplicate()
	if bypass_cooldown:
		_cooldown_remaining = 0.0
	return _evaluate_window()


func _evaluate_window() -> int:
	if _frame_times_ms.size() < MIN_SAMPLES_FOR_ADAPT:
		_frame_times_ms.clear()
		_window_elapsed = 0.0
		return 0

	var sorted: Array[float] = _frame_times_ms.duplicate()
	sorted.sort()
	var total_ms := 0.0
	for ms in sorted:
		total_ms += ms
	var avg_ms: float = total_ms / float(sorted.size())
	var avg_fps: float = 1000.0 / maxf(avg_ms, 0.1)
	var p95_idx: int = clampi(int(floor(float(sorted.size()) * 0.95)), 0, sorted.size() - 1)
	var p95_ms: float = sorted[p95_idx]

	last_window_avg_fps = avg_fps
	last_window_p95_ms = p95_ms
	_frame_times_ms.clear()
	_window_elapsed = 0.0

	if _cooldown_remaining > 0.0:
		return 0

	var thermally_throttled: bool = ThermalManager.is_throttling()

	if avg_fps < DOWNGRADE_AVG_FPS or p95_ms > DOWNGRADE_P95_MS or thermally_throttled:
		_upgrade_streak = 0
		if current_profile > QualityProfile.ULTRA_LOW:
			set_profile(current_profile - 1)
			_cooldown_remaining = ADAPT_COOLDOWN_SEC
			adaptation_count += 1
			return -1
		else:
			var min_p: int = int(PROFILES[QualityProfile.ULTRA_LOW]["min_resolution_p"])
			if ResolutionManager.current_height_p > min_p:
				ResolutionManager.step_down_resolution(54)
				_cooldown_remaining = ADAPT_COOLDOWN_SEC
				adaptation_count += 1
				return -1
	elif avg_fps > UPGRADE_AVG_FPS and p95_ms < UPGRADE_P95_MS and not thermally_throttled:
		_upgrade_streak += 1
		if _upgrade_streak >= UPGRADE_CONSECUTIVE_WINDOWS and current_profile < QualityProfile.HIGH:
			_upgrade_streak = 0
			set_profile(current_profile + 1)
			_cooldown_remaining = ADAPT_COOLDOWN_SEC
			adaptation_count += 1
			return 1
	else:
		_upgrade_streak = 0

	return 0
