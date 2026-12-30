extends Node
## Coordinates world focus, single primary DirectionalLight3D, cheap ambient lighting, and distance fog.

var _world_container: Node3D = null
var _sun_light: DirectionalLight3D = null
var _world_env: WorldEnvironment = null
var _focus_node: Node3D = null
var time_of_day_hours: float = 10.5
var _auto_cycle_daylight: bool = false


func _ready() -> void:
	QualityManager.profile_changed.connect(_on_profile_changed)


func _process(delta: float) -> void:
	if _focus_node != null and is_instance_valid(_focus_node):
		var pos: Vector3 = _focus_node.global_position
		ChunkManager.update_focus(pos)
		LODManager.set_focus_position(pos)

	if _auto_cycle_daylight:
		set_time_of_day(fmod(time_of_day_hours + delta * 1.2, 24.0))


func initialize_world(parent_node: Node3D, focus: Node3D) -> void:
	_focus_node = focus
	if _world_container != null and is_instance_valid(_world_container):
		_world_container.queue_free()

	_world_container = Node3D.new()
	_world_container.name = "StreamingWorldRoot"
	parent_node.add_child(_world_container)

	_setup_lighting(_world_container)
	ChunkManager.attach_world_root(_world_container)
	ChunkManager.force_load_ring(focus.global_position if focus != null else Vector3.ZERO, 1)
	_apply_quality_lighting(QualityManager.get_active_settings())


func _setup_lighting(container: Node3D) -> void:
	_sun_light = DirectionalLight3D.new()
	_sun_light.name = "PrimarySunLight"
	_sun_light.light_energy = 1.15
	_sun_light.shadow_bias = 0.08
	container.add_child(_sun_light)

	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.56, 0.74, 0.88)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.68, 0.74)
	env.ambient_light_energy = 0.75
	env.fog_enabled = true
	env.fog_light_color = Color(0.68, 0.78, 0.86)
	env.fog_density = 0.0085
	# Explicitly keep expensive effects disabled for GLES 3.0 low-end GPUs.
	env.ssao_enabled = false
	env.ssil_enabled = false
	env.sdfgi_enabled = false
	env.glow_enabled = false
	env.volumetric_fog_enabled = false

	_world_env = WorldEnvironment.new()
	_world_env.name = "LowCostEnvironment"
	_world_env.environment = env
	container.add_child(_world_env)

	set_time_of_day(time_of_day_hours)


func set_daylight_cycle_enabled(enabled: bool) -> void:
	_auto_cycle_daylight = enabled


func set_time_of_day(hours: float) -> void:
	time_of_day_hours = clampf(hours, 0.0, 24.0)
	if _sun_light == null or _world_env == null or _world_env.environment == null:
		return

	var sun_angle_deg: float = clampf(((time_of_day_hours - 6.0) / 12.0) * 160.0 + 10.0, 12.0, 168.0)
	_sun_light.rotation_degrees = Vector3(-sun_angle_deg, -35.0, 0.0)

	var daylight_factor: float = clampf(sin(deg_to_rad(sun_angle_deg)), 0.18, 1.0)
	_sun_light.light_energy = lerpf(0.35, 1.25, daylight_factor)
	_sun_light.light_color = Color(1.0, lerpf(0.68, 0.97, daylight_factor), lerpf(0.48, 0.92, daylight_factor))

	var sky_col := Color(0.14, 0.20, 0.34).lerp(Color(0.56, 0.74, 0.88), daylight_factor)
	_world_env.environment.background_color = sky_col
	_world_env.environment.fog_light_color = sky_col.lightened(0.15)


func _apply_quality_lighting(data: Dictionary) -> void:
	var tex_size: int = int(data.get("texture_size", 256))
	ProceduralAssets.configure_texture_resolution(tex_size)
	if _sun_light != null and is_instance_valid(_sun_light):
		_sun_light.shadow_enabled = bool(data.get("shadows_enabled", false))
	if _world_env != null and _world_env.environment != null:
		_world_env.environment.fog_enabled = bool(data.get("fog_enabled", true))


func _on_profile_changed(_id: int, data: Dictionary) -> void:
	_apply_quality_lighting(data)
