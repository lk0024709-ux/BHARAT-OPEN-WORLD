class_name NPCAgent
extends Node3D
## Distance-tiered NPC agent with FULL (30Hz), SIMPLIFIED (reduced rate), and DORMANT simulation modes.

enum SimTier {
	FULL,
	SIMPLIFIED,
	DORMANT,
}

var sim_tier: SimTier = SimTier.SIMPLIFIED
var walk_speed: float = 2.1
var patrol_origin: Vector3 = Vector3.ZERO
var patrol_radius: float = 10.0
var _patrol_angle: float = 0.0
var _anim_accum: float = 0.0
var _mesh: MeshInstance3D = null


func _ready() -> void:
	_mesh = MeshInstance3D.new()
	_mesh.mesh = ProceduralAssets.get_mesh("character_body")
	_mesh.position = Vector3(0.0, 0.85, 0.0)
	_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_mesh)
	set_sim_tier(sim_tier)


func set_sim_tier(tier: SimTier) -> void:
	sim_tier = tier
	visible = (tier != SimTier.DORMANT)
	if _mesh != null:
		_mesh.material_override = ProceduralAssets.get_material("npc_full" if tier == SimTier.FULL else "npc_simple")


func step_simulation(delta: float) -> void:
	if sim_tier == SimTier.DORMANT:
		return

	_patrol_angle = fmod(_patrol_angle + (walk_speed / maxf(2.0, patrol_radius)) * delta, TAU)
	var next_x: float = patrol_origin.x + cos(_patrol_angle) * patrol_radius
	var next_z: float = patrol_origin.z + sin(_patrol_angle) * patrol_radius
	var prev_pos: Vector3 = global_position
	global_position = Vector3(next_x, 0.0, next_z)

	var dir := global_position - prev_pos
	if dir.length_squared() > 0.0001:
		rotation.y = atan2(dir.x, dir.z)

	# Full tier updates animation every tick; Simplified tier reduces animation frequency.
	_anim_accum += delta
	var anim_interval: float = 0.033 if sim_tier == SimTier.FULL else 0.12
	if _anim_accum >= anim_interval:
		_anim_accum = 0.0
		if _mesh != null:
			var bob: float = 0.06 if sim_tier == SimTier.FULL else 0.03
			_mesh.position.y = 0.85 + absf(sin(_patrol_angle * 6.0)) * bob


func on_pool_acquire() -> void:
	_patrol_angle = randf() * TAU
	set_sim_tier(SimTier.SIMPLIFIED)


func on_pool_release() -> void:
	set_sim_tier(SimTier.DORMANT)
