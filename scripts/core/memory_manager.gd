extends Node
## Tracks process RAM and GPU texture/video residency budgets and triggers pressure trimming.

signal memory_pressure(level: int)

enum PressureLevel {
	NONE,
	MODERATE,
	HIGH,
}

# Target budgets from specification: 600-750 MB process RAM, 150-220 MB GPU texture residency.
const SOFT_PROCESS_MB := 550.0
const HARD_PROCESS_MB := 680.0
const SOFT_TEXTURE_MB := 150.0
const HARD_TEXTURE_MB := 205.0
const CHECK_INTERVAL_SEC := 1.5

var current_pressure: PressureLevel = PressureLevel.NONE
var process_static_mb: float = 0.0
var process_peak_mb: float = 0.0
var video_mem_mb: float = 0.0
var estimated_texture_mb: float = 0.0
var _check_timer: float = 0.0


func _process(delta: float) -> void:
	_check_timer += delta
	if _check_timer >= CHECK_INTERVAL_SEC:
		_check_timer = 0.0
		sample_memory()


func sample_memory() -> void:
	var static_bytes: float = float(OS.get_static_memory_usage())
	var peak_bytes: float = float(OS.get_static_memory_peak_usage())
	var vram_bytes: float = float(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED))
	var tex_bytes: float = float(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED))

	process_static_mb = static_bytes / (1024.0 * 1024.0)
	process_peak_mb = peak_bytes / (1024.0 * 1024.0)
	video_mem_mb = vram_bytes / (1024.0 * 1024.0)
	estimated_texture_mb = tex_bytes / (1024.0 * 1024.0)

	var next_level := PressureLevel.NONE
	if process_static_mb >= HARD_PROCESS_MB or estimated_texture_mb >= HARD_TEXTURE_MB:
		next_level = PressureLevel.HIGH
	elif process_static_mb >= SOFT_PROCESS_MB or estimated_texture_mb >= SOFT_TEXTURE_MB:
		next_level = PressureLevel.MODERATE

	if next_level != current_pressure:
		current_pressure = next_level
		if current_pressure > PressureLevel.NONE:
			memory_pressure.emit(current_pressure)


func get_report() -> Dictionary:
	sample_memory()
	return {
		"process_static_mb": snappedf(process_static_mb, 0.2),
		"process_peak_mb": snappedf(process_peak_mb, 0.2),
		"video_mem_mb": snappedf(video_mem_mb, 0.2),
		"texture_mem_mb": snappedf(estimated_texture_mb, 0.2),
		"pressure": PressureLevel.keys()[current_pressure],
		"within_process_budget": process_peak_mb <= 750.0,
		"within_texture_budget": estimated_texture_mb <= 220.0,
	}
