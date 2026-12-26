extends Node
## TrafficManager: Maintains Android-budgeted NPC pedestrian & road traffic pools.

const TRAFFIC_CAR_SCENE_PATH: String = "res://scenes/traffic/traffic_car.tscn"
const NPC_PEDESTRIAN_SCENE_PATH: String = "res://scenes/npc/npc_pedestrian.tscn"
const NPC_FEMALE_SCENE_PATH: String = "res://scenes/npc/npc_female.tscn"

var _traffic_root: Node3D = null
var _npc_root: Node3D = null
var _active_traffic: Array[Node3D] = []
var _active_npcs: Array[Node3D] = []
var _spawn_timer: float = 0.0

func _ready() -> void:
	if not WorldManager.origin_rebased.is_connected(_on_origin_rebased):
		WorldManager.origin_rebased.connect(_on_origin_rebased)

func set_pools(traffic_root: Node3D, npc_root: Node3D) -> void:
	_traffic_root = traffic_root
	_npc_root = npc_root

func _process(delta: float) -> void:
	if _traffic_root == null or _npc_root == null:
		return
	_spawn_timer += delta
	if _spawn_timer < 1.25:
		return
	_spawn_timer = 0.0
	_prune_far_entities()
	_populate_traffic_budget()
	_populate_npc_budget()

func _prune_far_entities() -> void:
	var ppos: Vector3 = PlayerManager.get_player_local_position()
	_active_traffic = _active_traffic.filter(func(n: Node3D) -> bool:
		if not is_instance_valid(n):
			return false
		if n.global_position.distance_to(ppos) > 280.0:
			n.queue_free()
			return false
		return true
	)
	_active_npcs = _active_npcs.filter(func(n: Node3D) -> bool:
		if not is_instance_valid(n):
			return false
		if n.global_position.distance_to(ppos) > 150.0:
			n.queue_free()
			return false
		return true
	)

func _populate_traffic_budget() -> void:
	if _active_traffic.size() >= SettingsManager.max_traffic_vehicles:
		return
	var lanes: Array[Dictionary] = StreamingManager.get_active_traffic_lanes_local()
	if lanes.is_empty():
		return
	if not ResourceLoader.exists(TRAFFIC_CAR_SCENE_PATH):
		return
	var packed := ResourceLoader.load(TRAFFIC_CAR_SCENE_PATH) as PackedScene
	if packed == null:
		return

	var lane: Dictionary = lanes[randi() % lanes.size()]
	var from_pt: Vector3 = lane["from"]
	var to_pt: Vector3 = lane["to"]
	var spawn_pt: Vector3 = from_pt.lerp(to_pt, randf_range(0.15, 0.75))
	spawn_pt.y = 0.6

	var ppos: Vector3 = PlayerManager.get_player_local_position()
	if spawn_pt.distance_to(ppos) < 24.0 or spawn_pt.distance_to(ppos) > 240.0:
		return

	var car := packed.instantiate() as Node3D
	car.position = spawn_pt
	_traffic_root.add_child(car)
	if car.has_method("configure_lane"):
		car.call("configure_lane", from_pt, to_pt)
	_active_traffic.append(car)

func _populate_npc_budget() -> void:
	if _active_npcs.size() >= SettingsManager.max_active_npcs:
		return
	var npc_path: String = NPC_FEMALE_SCENE_PATH if (randi() % 2 == 0 and ResourceLoader.exists(NPC_FEMALE_SCENE_PATH)) else NPC_PEDESTRIAN_SCENE_PATH
	if not ResourceLoader.exists(npc_path):
		return
	var packed := ResourceLoader.load(npc_path) as PackedScene
	if packed == null:
		return

	var ppos: Vector3 = PlayerManager.get_player_local_position()
	var angle: float = randf() * TAU
	var dist: float = randf_range(18.0, 85.0)
	var spawn_pt := Vector3(ppos.x + cos(angle) * dist, 1.0, ppos.z + sin(angle) * dist)
	# Keep pedestrians off center asphalt road
	if absf(spawn_pt.x) < 10.5:
		spawn_pt.x = 12.0 if spawn_pt.x >= 0.0 else -12.0

	var npc := packed.instantiate() as Node3D
	npc.position = spawn_pt
	_npc_root.add_child(npc)
	_active_npcs.append(npc)

func _on_origin_rebased(shift_delta: Vector3) -> void:
	for car in _active_traffic:
		if is_instance_valid(car):
			car.position += shift_delta
	for npc in _active_npcs:
		if is_instance_valid(npc):
			npc.position += shift_delta
