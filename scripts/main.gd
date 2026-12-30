extends Control
## Bootstrap scene launching the repeatable benchmark or interactive world.

const BENCHMARK_SCENE := "res://scenes/benchmark/benchmark.tscn"

@onready var _info_label: Label = $CenterContainer/VBoxContainer/InfoLabel
@onready var _bench_btn: Button = $CenterContainer/VBoxContainer/BenchmarkButton


func _ready() -> void:
	var cap: Dictionary = DeviceCapabilityManager.get_capability_report()
	var res: Dictionary = ResolutionManager.get_report()
	_info_label.text = (
		"Renderer: %s (GLES 3.0)\n"
		+ "Device: %s | GPU: %s | RAM: %d MB\n"
		+ "Profile: %s | Initial Res: %dx%d"
	) % [
		ProjectSettings.get_setting("rendering/renderer/rendering_method", "gl_compatibility"),
		str(cap["os_name"]),
		str(cap["gpu_name"]),
		int(cap["total_ram_mb"]),
		QualityManager.get_profile_name(),
		int(res["internal_width"]),
		int(res["internal_height"]),
	]
	_bench_btn.pressed.connect(_launch_benchmark)

	if "--benchmark" in OS.get_cmdline_user_args() or OS.get_name() == "Android":
		call_deferred("_launch_benchmark")


func _launch_benchmark() -> void:
	get_tree().change_scene_to_file(BENCHMARK_SCENE)
