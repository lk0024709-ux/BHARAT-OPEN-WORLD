extends Node
## Manages distance-tiered NPCs (2-3 full + 4-6 simplified in Ultra Low, scaling with profile).

const NPC_POOL_KEY := "npc_agent"

var _world_root: Node3D = null
var _focus_node: Node3D = null
var _active_npcs: Array[NPCAgent] = []
var _max_full_npcs: int = 3
var _max_simplified_npcs: int = 5
var _simplified_accum: float = 0.0
var full_count: int = 0
var simplified_count: int = 0


func _ready() -> void:
	ObjectPoolManager.register_pool(NPC_POOL_KEY, func() -> Node:
		return NPCAgent.new()
	, 6, 24)
	QualityManager.profile_changed.connect(_on_profile_changed)
	_apply_profile(QualityManager.get_active_settings())


func initialize(world_root: Node3D, focus: Node3D) -> void:
	clear_npcs()
	_world_root = world_root
	_focus_node = focus
	_sync_population()


func clear_npcs() -> void:
	for npc in _active_npcs:
		if is_instance_valid(npc):
			ObjectPoolManager.release(NPC_POOL_KEY, npc)
	_active_npcs.clear()
	full_count = 0
	simplified_count = 0


func _process(delta: float) -> void:
	if _active_npcs.is_empty() or _focus_node == null or not is_instance_valid(_focus_node):
		return

	var focus_pos: Vector3 = _focus_node.global_position
	# Sort by distance to assign Full vs Simplified tiers cleanly.
	_active_npcs.sort_custom(func(a: NPCAgent, b: NPCAgent) -> bool:
		return a.global_position.distance_squared_to(focus_pos) < b.global_position.distance_squared_to(focus_pos)
	)

	_simplified_accum += delta
	var step_simplified := _simplified_accum >= 0.1
	var sim_dt := _simplified_accum if step_simplified else 0.0
	if step_simplified:
		_simplified_accum = 0.0

	full_count = 0
	simplified_count = 0
	for i in range(_active_npcs.size()):
		var npc: NPCAgent = _active_npcs[i]
		if not is_instance_valid(npc):
			continue
		if i < _max_full_npcs:
			if npc.sim_tier != NPCAgent.SimTier.FULL:
				npc.set_sim_tier(NPCAgent.SimTier.FULL)
			npc.step_simulation(delta)
			full_count += 1
		elif i < _max_full_npcs + _max_simplified_npcs:
			if npc.sim_tier != NPCAgent.SimTier.SIMPLIFIED:
				npc.set_sim_tier(NPCAgent.SimTier.SIMPLIFIED)
			if step_simplified:
				npc.step_simulation(sim_dt)
			simplified_count += 1
		else:
			if npc.sim_tier != NPCAgent.SimTier.DORMANT:
				npc.set_sim_tier(NPCAgent.SimTier.DORMANT)


func _sync_population() -> void:
	if _world_root == null or not is_instance_valid(_world_root):
		return
	var desired_total: int = _max_full_npcs + _max_simplified_npcs
	while _active_npcs.size() < desired_total:
		var node: Node = ObjectPoolManager.acquire(NPC_POOL_KEY)
		if not (node is NPCAgent):
			break
		var npc: NPCAgent = node as NPCAgent
		var idx: int = _active_npcs.size()
		var angle: float = float(idx) * 0.9
		var radius: float = 8.0 + float(idx) * 2.5
		var origin := (_focus_node.global_position if _focus_node != null else Vector3.ZERO) + Vector3(cos(angle) * radius, 0.0, sin(angle) * radius)
		npc.patrol_origin = origin
		npc.patrol_radius = 4.5 + float(idx % 4) * 1.5
		_world_root.add_child(npc)
		npc.global_position = origin
		_active_npcs.append(npc)

	while _active_npcs.size() > desired_total:
		var extra: NPCAgent = _active_npcs.pop_back()
		if is_instance_valid(extra):
			ObjectPoolManager.release(NPC_POOL_KEY, extra)


func _apply_profile(data: Dictionary) -> void:
	_max_full_npcs = clampi(int(data.get("max_full_npcs", 3)), 2, 10)
	_max_simplified_npcs = clampi(int(data.get("max_simplified_npcs", 5)), 4, 16)
	_sync_population()


func _on_profile_changed(_id: int, data: Dictionary) -> void:
	_apply_profile(data)


func get_counts() -> Dictionary:
	return {
		"full": full_count,
		"simplified": simplified_count,
		"total_active": _active_npcs.size(),
	}
