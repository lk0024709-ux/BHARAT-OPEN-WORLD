extends Node
## Probes device hardware (CPU, GPU, RAM, screen) and recommends an initial quality tier.

enum HardwareTier {
	ULTRA_LOW,
	LOW,
	BALANCED,
	HIGH,
}

var os_name: String = ""
var cpu_name: String = ""
var cpu_cores: int = 0
var gpu_name: String = ""
var gpu_vendor: String = ""
var total_ram_mb: int = 0
var available_ram_mb: int = 0
var screen_size: Vector2i = Vector2i(960, 540)
var detected_tier: HardwareTier = HardwareTier.LOW
var is_low_end_target: bool = true

const LOW_END_GPU_TOKENS := [
	"adreno (tm) 505",
	"adreno 505",
	"adreno (tm) 506",
	"adreno 506",
	"adreno (tm) 504",
	"adreno 504",
	"adreno (tm) 308",
	"adreno 308",
	"powervr rogue ge8322",
	"ge8322",
	"powervr rogue ge8300",
	"mali-t820",
	"mali-t720",
	"mali-400",
	"mali-g52 mc1",
	"mali-g57",
]

const ULTRA_LOW_GPU_TOKENS := [
	"adreno (tm) 505",
	"adreno 505",
	"adreno (tm) 504",
	"adreno 504",
	"adreno (tm) 308",
	"adreno 308",
	"ge8322",
	"ge8300",
	"mali-t720",
	"mali-400",
]


func _ready() -> void:
	probe_device()


func probe_device() -> void:
	os_name = OS.get_name()
	cpu_name = OS.get_processor_name()
	cpu_cores = maxi(1, OS.get_processor_count())
	gpu_name = RenderingServer.get_video_adapter_name()
	gpu_vendor = RenderingServer.get_video_adapter_vendor()

	var mem_info: Dictionary = OS.get_memory_info()
	var physical_bytes: int = int(mem_info.get("physical", 0))
	var available_bytes: int = int(mem_info.get("available", 0))
	total_ram_mb = int(physical_bytes / (1024 * 1024)) if physical_bytes > 0 else 4096
	available_ram_mb = int(available_bytes / (1024 * 1024)) if available_bytes > 0 else 2048

	if DisplayServer.get_name() != "headless":
		screen_size = DisplayServer.screen_get_size()

	detected_tier = classify_hardware(gpu_name, total_ram_mb, cpu_cores)
	is_low_end_target = detected_tier <= HardwareTier.LOW


func classify_hardware(adapter_name: String, ram_mb: int, cores: int) -> HardwareTier:
	var lower_gpu: String = adapter_name.to_lower()
	for token in ULTRA_LOW_GPU_TOKENS:
		if token in lower_gpu:
			return HardwareTier.ULTRA_LOW
	for token in LOW_END_GPU_TOKENS:
		if token in lower_gpu:
			return HardwareTier.LOW

	if ram_mb > 0 and ram_mb <= 3200:
		return HardwareTier.ULTRA_LOW
	if ram_mb > 0 and ram_mb <= 4300:
		return HardwareTier.LOW
	if cores <= 4:
		return HardwareTier.LOW
	if ram_mb >= 6144 and cores >= 8 and os_name != "Android":
		return HardwareTier.HIGH
	return HardwareTier.BALANCED


func get_capability_report() -> Dictionary:
	return {
		"os_name": os_name,
		"cpu_name": cpu_name,
		"cpu_cores": cpu_cores,
		"gpu_name": gpu_name,
		"gpu_vendor": gpu_vendor,
		"total_ram_mb": total_ram_mb,
		"available_ram_mb": available_ram_mb,
		"screen_size": "%dx%d" % [screen_size.x, screen_size.y],
		"detected_tier": HardwareTier.keys()[detected_tier],
		"is_low_end_target": is_low_end_target,
	}
