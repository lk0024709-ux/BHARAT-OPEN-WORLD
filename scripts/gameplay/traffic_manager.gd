extends Node
## Spawns and recycles limited traffic vehicles and registers reusable bullet/particle pools.

const TRAFFIC_POOL_KEY := "traffic_vehicle"
const BULLET_POOL_KEY := "bullet_proj"
const PARTICLE_POOL_KEY := "simple_fx"
const RECYCLE_DISTANCE_M := 95.0

var _world_root: Node3D = null
var _focus_node: Node3D = null
var _vehicles: Array[VehicleController] = []
var _max_traffic: int = 2


func _ready() -> void:
	ObjectPoolManager.register_pool(TRAFFIC_POOL_KEY, func() -> Node:
		var v := VehicleController.new()
		v.configure_as_hero(false)
		return v
	, 3, 12)

	ObjectPoolManager.register_pool(BULLET_POOL_KEY, func() -> Node:
		var m := MeshInstance3D.new()
		m.mesh = ProceduralAssets.get_mesh("bullet_sphere")
		m.material_override = ProceduralAssets.get_material("bullet")
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		return m
	, 8, 48)

	ObjectPoolManager.register_pool(PARTICLE_POOL_KEY, func() -> Node:
		var m := MeshInstance3D.new()
		m.mesh = ProceduralAssets.get_mesh("shrub_low")
		m.scale = Vector3(0.3, 0.3, 0.3)
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		return m
	, 6, 24)

	QualityManager.profile_changed.connect(_on_profile_changed)
	_apply_profile(QualityManager.get_active_settings())


func initialize(world_root: Node3D, focus: Node3D) -> void:
	clear_traffic()
	_world_root = world_root
	_focus_node = focus
	_sync_traffic_count()


func clear_traffic() -> void:
	for v in _vehicles:
		if is_instance_valid(v):
			ObjectPoolManager.release(TRAFFIC_POOL_KEY, v)
	_vehicles.clear()


func _process(_delta: float) -> void:
	if _focus_node == null or not is_instance_valid(_focus_node):
		return
	var focus_pos: Vector3 = _focus_node.global_position
	for i in range(_vehicles.size()):
		var v: VehicleController = _vehicles[i]
		if not is_instance_valid(v):
			continue
		if v.global_position.distance_to(focus_pos) > RECYCLE_DISTANCE_M:
			var lane_x: float = -1.9 if (i % 2 == 0) else 1.9
			var dir_z: float = 1.0 if (i % 2 == 0) else -1.0
			v.lane_direction = Vector3(0.0, 0.0, dir_z)
			v.global_position = Vector3(lane_x, 0.0, focus_pos.z - dir_z * 65.0)
			v.rotation.y = 0.0 if dir_z < 0.0 else PI


func _sync_traffic_count() -> void:
	if _world_root == null or not is_instance_valid(_world_root):
		return
	while _vehicles.size() < _max_traffic:
		var node: Node = ObjectPoolManager.acquire(TRAFFIC_POOL_KEY)
		if not (node is VehicleController):
			break
		var v: VehicleController = node as VehicleController
		var idx: int = _vehicles.size()
		var lane_x: float = -1.9 if (idx % 2 == 0) else 1.9
		var dir_z: float = 1.0 if (idx % 2 == 0) else -1.0
		v.configure_as_hero(false)
		v.lane_direction = Vector3(0.0, 0.0, dir_z)
		var base_z: float = _focus_node.global_position.z if _focus_node != null else 0.0
		v.global_position = Vector3(lane_x, 0.0, base_z + float(idx - 1) * 22.0)
		v.rotation.y = 0.0 if dir_z < 0.0 else PI
		_world_root.add_child(v)
		_vehicles.append(v)

	while _vehicles.size() > _max_traffic:
		var extra: VehicleController = _vehicles.pop_back()
		if is_instance_valid(extra):
			ObjectPoolManager.release(TRAFFIC_POOL_KEY, extra)


func _apply_profile(data: Dictionary) -> void:
	_max_traffic = clampi(int(data.get("max_traffic", 2)), 1, 10)
	_sync_traffic_count()


func _on_profile_changed(_id: int, data: Dictionary) -> void:
	_apply_profile(data)


func get_active_vehicle_count() -> int:
	return _vehicles.size()
