class_name BenchmarkRunner
extends Node3D
## Repeatable benchmark scene with player, hero vehicle, buildings, 100+ MultiMesh vegetation, NPCs,
## 40m streaming chunks, camera sweep, daylight test, and telemetry export.

signal benchmark_completed(report: Dictionary)

const BENCHMARK_DURATION_SEC := 12.0
const REPORT_PATH := "user://benchmark_report.json"

var player: PlayerController = null
var hero_vehicle: VehicleController = null
var benchmark_camera: Camera3D = null
var _world_entities: Node3D = null
var _hud_label: Label = null
var _status_label: Label = null
var _profile_buttons: HBoxContainer = null
var _mode_button: Button = null

var is_benchmark_running: bool = true
var _elapsed: float = 0.0
var _frame_times_ms: Array[float] = []
var _cpu_times_ms: Array[float] = []
var _gpu_times_ms: Array[float] = []
var _loading_spikes_count: int = 0
var _report_saved: bool = false
var _last_report: Dictionary = {}


func _ready() -> void:
	_setup_hud()
	_setup_benchmark_entities()
	_enable_viewport_timing()
	start_benchmark()


func _enable_viewport_timing() -> void:
	var vp := get_viewport()
	if vp != null:
		RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true)


func _setup_benchmark_entities() -> void:
	_world_entities = Node3D.new()
	_world_entities.name = "BenchmarkEntities"
	add_child(_world_entities)

	player = PlayerController.new()
	player.name = "Player"
	player.position = Vector3(0.0, 0.2, 0.0)
	_world_entities.add_child(player)

	hero_vehicle = VehicleController.new()
	hero_vehicle.name = "HeroVehicle"
	hero_vehicle.configure_as_hero(true)
	hero_vehicle.position = Vector3(3.4, 0.1, -6.0)
	_world_entities.add_child(hero_vehicle)

	benchmark_camera = Camera3D.new()
	benchmark_camera.name = "BenchmarkCamera"
	benchmark_camera.far = 180.0
	benchmark_camera.fov = 65.0
	_world_entities.add_child(benchmark_camera)

	WorldManager.initialize_world(self, benchmark_camera)
	ChunkManager.set_benchmark_vegetation_lock(true)
	ChunkManager.force_load_ring(Vector3.ZERO, 2)
	NPCManager.initialize(_world_entities, player)
	TrafficManager.initialize(_world_entities, player)


func start_benchmark() -> void:
	is_benchmark_running = true
	_elapsed = 0.0
	_frame_times_ms.clear()
	_cpu_times_ms.clear()
	_gpu_times_ms.clear()
	_loading_spikes_count = 0
	_report_saved = false
	ChunkManager.set_benchmark_vegetation_lock(true)
	WorldManager.set_daylight_cycle_enabled(true)
	if benchmark_camera != null:
		benchmark_camera.current = true
	if player != null:
		player.set_camera_active(false)
	if _mode_button != null:
		_mode_button.text = "Switch to Free Roam"


func toggle_free_roam() -> void:
	is_benchmark_running = not is_benchmark_running
	if is_benchmark_running:
		start_benchmark()
	else:
		ChunkManager.set_benchmark_vegetation_lock(false)
		WorldManager.set_daylight_cycle_enabled(false)
		if player != null:
			player.set_camera_active(true)
		if benchmark_camera != null:
			benchmark_camera.current = false
		if _mode_button != null:
			_mode_button.text = "Re-run Benchmark"


func _process(delta: float) -> void:
	var frame_ms: float = delta * 1000.0
	var cpu_ms: float = (
		Performance.get_monitor(Performance.TIME_PROCESS)
		+ Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)
	) * 1000.0
	var gpu_ms: float = 0.0
	var vp := get_viewport()
	if vp != null:
		gpu_ms = RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid())

	if is_benchmark_running:
		_elapsed += delta
		_frame_times_ms.append(frame_ms)
		_cpu_times_ms.append(cpu_ms)
		if gpu_ms > 0.0:
			_gpu_times_ms.append(gpu_ms)
		if frame_ms > 50.0:
			_loading_spikes_count += 1

		_drive_benchmark_camera(_elapsed)
		_drive_benchmark_actors(_elapsed)

		if _elapsed >= BENCHMARK_DURATION_SEC and not _report_saved:
			_finalize_benchmark()

	_refresh_hud(frame_ms, cpu_ms, gpu_ms)


func _drive_benchmark_camera(t: float) -> void:
	if benchmark_camera == null:
		return
	var phase: float = clampf(t / BENCHMARK_DURATION_SEC, 0.0, 1.0)
	var travel_z: float = lerpf(24.0, -56.0, phase)
	var orbit_x: float = sin(phase * TAU * 1.5) * 12.0
	var cam_y: float = 6.5 + sin(phase * PI) * 5.0
	benchmark_camera.global_position = Vector3(orbit_x, cam_y, travel_z)
	benchmark_camera.look_at(Vector3(0.0, 1.5, travel_z - 16.0), Vector3.UP)


func _drive_benchmark_actors(t: float) -> void:
	if player != null:
		player.global_position = Vector3(sin(t * 0.8) * 2.5, 0.1, -t * 2.2)
	if hero_vehicle != null:
		hero_vehicle.global_position = Vector3(3.4, 0.1, -6.0 - t * 3.0)


func _finalize_benchmark() -> void:
	_report_saved = true
	is_benchmark_running = false
	WorldManager.set_daylight_cycle_enabled(false)
	_last_report = build_report()
	_save_report(_last_report)
	benchmark_completed.emit(_last_report)


func build_report() -> Dictionary:
	var sorted: Array[float] = _frame_times_ms.duplicate()
	sorted.sort()
	var n: int = sorted.size()
	var total_ms := 0.0
	var within_budget := 0
	for ms in sorted:
		total_ms += ms
		if ms <= 33.33:
			within_budget += 1

	var avg_ms: float = total_ms / float(maxi(1, n))
	var avg_fps: float = 1000.0 / maxf(avg_ms, 0.01)
	var min_ms: float = sorted[0] if n > 0 else 0.0
	var max_ms: float = sorted[n - 1] if n > 0 else 0.0
	var p50_ms: float = sorted[int(floor(float(n) * 0.50))] if n > 0 else 0.0
	var p95_ms: float = sorted[clampi(int(floor(float(n) * 0.95)), 0, maxi(0, n - 1))] if n > 0 else 0.0
	var p99_ms: float = sorted[clampi(int(floor(float(n) * 0.99)), 0, maxi(0, n - 1))] if n > 0 else 0.0

	var cpu_avg := 0.0
	for c in _cpu_times_ms:
		cpu_avg += c
	cpu_avg /= float(maxi(1, _cpu_times_ms.size()))

	var gpu_avg := 0.0
	for g in _gpu_times_ms:
		gpu_avg += g
	if not _gpu_times_ms.is_empty():
		gpu_avg /= float(_gpu_times_ms.size())

	return {
		"renderer": ProjectSettings.get_setting("rendering/renderer/rendering_method", "unknown"),
		"device": DeviceCapabilityManager.get_capability_report(),
		"quality_profile": QualityManager.get_profile_name(),
		"resolution": ResolutionManager.get_report(),
		"frames_sampled": n,
		"average_fps": snappedf(avg_fps, 0.1),
		"frame_time_distribution_ms": {
			"min": snappedf(min_ms, 0.01),
			"avg": snappedf(avg_ms, 0.01),
			"p50": snappedf(p50_ms, 0.01),
			"p95": snappedf(p95_ms, 0.01),
			"p99": snappedf(p99_ms, 0.01),
			"max": snappedf(max_ms, 0.01),
			"pct_within_33_3ms": snappedf((float(within_budget) / float(maxi(1, n))) * 100.0, 0.1),
		},
		"cpu_time_avg_ms": snappedf(cpu_avg, 0.02),
		"gpu_time_available": not _gpu_times_ms.is_empty(),
		"gpu_time_avg_ms": snappedf(gpu_avg, 0.02),
		"memory": MemoryManager.get_report(),
		"loading_spikes_over_50ms": _loading_spikes_count,
		"max_chunk_load_spike_ms": snappedf(ChunkManager.last_load_spike_ms, 0.02),
		"thermal": ThermalManager.get_report(),
		"scene_counts": {
			"active_chunks": ChunkManager.get_active_chunk_count(),
			"vegetation_instances": ChunkManager.get_total_vegetation_instances(),
			"npcs": NPCManager.get_counts(),
			"traffic_vehicles": TrafficManager.get_active_vehicle_count(),
		},
	}


func _save_report(report: Dictionary) -> void:
	var file := FileAccess.open(REPORT_PATH, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify(report, "\t"))
	print("BENCHMARK_REPORT_JSON=", JSON.stringify(report))


func _setup_hud() -> void:
	var canvas := CanvasLayer.new()
	canvas.name = "BenchmarkHUD"
	add_child(canvas)

	var panel := PanelContainer.new()
	panel.position = Vector2(12, 12)
	canvas.add_child(panel)

	var vbox := VBoxContainer.new()
	panel.add_child(vbox)

	_status_label = Label.new()
	_status_label.text = "Low-End Open World Benchmark (GLES 3.0 Compatibility)"
	vbox.add_child(_status_label)

	_hud_label = Label.new()
	_hud_label.text = "Initializing..."
	vbox.add_child(_hud_label)

	_profile_buttons = HBoxContainer.new()
	vbox.add_child(_profile_buttons)

	var profiles := [
		["Ultra Low", QualityManager.QualityProfile.ULTRA_LOW],
		["Low", QualityManager.QualityProfile.LOW],
		["Balanced", QualityManager.QualityProfile.BALANCED],
		["High", QualityManager.QualityProfile.HIGH],
	]
	for item in profiles:
		var btn := Button.new()
		btn.text = str(item[0])
		var pid: int = int(item[1])
		btn.pressed.connect(func() -> void:
			QualityManager.set_profile(pid)
		)
		_profile_buttons.add_child(btn)

	_mode_button = Button.new()
	_mode_button.text = "Switch to Free Roam"
	_mode_button.pressed.connect(toggle_free_roam)
	_profile_buttons.add_child(_mode_button)


func _refresh_hud(frame_ms: float, cpu_ms: float, gpu_ms: float) -> void:
	if _hud_label == null:
		return
	var mem: Dictionary = MemoryManager.get_report()
	var res: Dictionary = ResolutionManager.get_report()
	var npcs: Dictionary = NPCManager.get_counts()
	var phase_txt := "BENCHMARK %.1f/%.0fs" % [minf(_elapsed, BENCHMARK_DURATION_SEC), BENCHMARK_DURATION_SEC] if is_benchmark_running else "FREE ROAM (Report Saved)"
	if _status_label != null:
		_status_label.text = "%s | Profile: %s | %dx%d" % [
			phase_txt,
			QualityManager.get_profile_name(),
			int(res["internal_width"]),
			int(res["internal_height"]),
		]
	var gpu_txt := ("%.2f ms" % gpu_ms) if gpu_ms > 0.0 else "n/a"
	_hud_label.text = (
		"FPS: %.1f (%.1f ms) | CPU: %.2f ms | GPU: %s\n"
		+ "RAM: %.1f MB (Peak %.1f MB) | Tex: %.1f MB | Thermal: %s\n"
		+ "Chunks: %d (40m) | Veg: %d | NPCs: %dF/%dS | Traffic: %d"
	) % [
		1000.0 / maxf(frame_ms, 0.1),
		frame_ms,
		cpu_ms,
		gpu_txt,
		float(mem["process_static_mb"]),
		float(mem["process_peak_mb"]),
		float(mem["texture_mem_mb"]),
		ThermalManager.get_state_name(),
		ChunkManager.get_active_chunk_count(),
		ChunkManager.get_total_vegetation_instances(),
		int(npcs["full"]),
		int(npcs["simplified"]),
		TrafficManager.get_active_vehicle_count(),
	]
