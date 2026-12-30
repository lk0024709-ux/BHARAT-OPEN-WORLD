extends Node
## Monitors thermal pressure using sysfs thermal sensors (when readable) and sustained frame-time drift.

signal thermal_state_changed(new_state: int, temperature_c: float)

enum ThermalState {
	NOMINAL,
	FAIR,
	SERIOUS,
	CRITICAL,
}

var current_state: ThermalState = ThermalState.NOMINAL
var estimated_temp_c: float = 36.0
var throttle_factor: float = 1.0
var _sample_timer: float = 0.0
var _sustained_slow_seconds: float = 0.0
var _thermal_zone_paths: PackedStringArray = PackedStringArray()

const SAMPLE_INTERVAL_SEC := 2.0
const THERMAL_ZONE_MAX := 8


func _ready() -> void:
	_discover_thermal_zones()


func _process(delta: float) -> void:
	var frame_ms: float = delta * 1000.0
	if frame_ms > 38.0:
		_sustained_slow_seconds += delta
	else:
		_sustained_slow_seconds = maxf(0.0, _sustained_slow_seconds - delta * 0.5)

	_sample_timer += delta
	if _sample_timer >= SAMPLE_INTERVAL_SEC:
		_sample_timer = 0.0
		_evaluate_thermal_state()


func _discover_thermal_zones() -> void:
	_thermal_zone_paths.clear()
	for idx in range(THERMAL_ZONE_MAX):
		var path := "/sys/class/thermal/thermal_zone%d/temp" % idx
		if FileAccess.file_exists(path):
			_thermal_zone_paths.append(path)


func _read_max_sensor_temp_c() -> float:
	var max_temp := -1.0
	for path in _thermal_zone_paths:
		var file := FileAccess.open(path, FileAccess.READ)
		if file == null:
			continue
		var raw_text: String = file.get_as_text().strip_edges()
		if raw_text.is_valid_int():
			var val: float = float(raw_text.to_int())
			# Android sysfs typically reports millidegrees Celsius.
			if val > 200.0:
				val *= 0.001
			if val > 10.0 and val < 120.0:
				max_temp = maxf(max_temp, val)
	return max_temp


func _evaluate_thermal_state() -> void:
	var sensor_temp: float = _read_max_sensor_temp_c()
	if sensor_temp > 0.0:
		estimated_temp_c = sensor_temp
	else:
		# Software heuristic fallback when OS thermal sysfs is restricted.
		var drift_rise: float = minf(18.0, _sustained_slow_seconds * 0.35)
		estimated_temp_c = lerpf(estimated_temp_c, 36.0 + drift_rise, 0.35)

	var next_state := ThermalState.NOMINAL
	if estimated_temp_c >= 48.0 or _sustained_slow_seconds >= 45.0:
		next_state = ThermalState.CRITICAL
	elif estimated_temp_c >= 44.0 or _sustained_slow_seconds >= 25.0:
		next_state = ThermalState.SERIOUS
	elif estimated_temp_c >= 40.5 or _sustained_slow_seconds >= 12.0:
		next_state = ThermalState.FAIR

	if next_state != current_state:
		current_state = next_state
		match current_state:
			ThermalState.NOMINAL:
				throttle_factor = 1.0
			ThermalState.FAIR:
				throttle_factor = 0.90
			ThermalState.SERIOUS:
				throttle_factor = 0.78
			ThermalState.CRITICAL:
				throttle_factor = 0.65
		thermal_state_changed.emit(current_state, estimated_temp_c)


func is_throttling() -> bool:
	return current_state >= ThermalState.SERIOUS


func get_state_name() -> String:
	return ThermalState.keys()[current_state]


func get_report() -> Dictionary:
	return {
		"state": get_state_name(),
		"estimated_temp_c": snappedf(estimated_temp_c, 0.1),
		"throttle_factor": throttle_factor,
		"sustained_slow_seconds": snappedf(_sustained_slow_seconds, 0.1),
	}
