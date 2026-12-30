extends Node
## Manages 3-tier LOD and HLOD visibility across characters, vehicles, buildings, and vegetation.

enum LODLevel {
	LOD0,
	LOD1,
	LOD2,
	HLOD,
}

const BUDGET_ITEMS_PER_FRAME := 24
const BASE_LOD0_DIST := 26.0
const BASE_LOD1_DIST := 58.0
const BASE_LOD2_DIST := 96.0

var _registered: Array[Dictionary] = []
var _cursor: int = 0
var _focus_position: Vector3 = Vector3.ZERO
var _lod_bias: float = 1.0


func _ready() -> void:
	QualityManager.profile_changed.connect(_on_profile_changed)
	var settings: Dictionary = QualityManager.get_active_settings()
	_lod_bias = float(settings.get("lod_bias", 1.0))


func _process(_delta: float) -> void:
	if _registered.is_empty():
		return
	var count: int = mini(BUDGET_ITEMS_PER_FRAME, _registered.size())
	var checked := 0
	while checked < count and not _registered.is_empty():
		if _cursor >= _registered.size():
			_cursor = 0
		var entry: Dictionary = _registered[_cursor]
		var target_node: Node3D = entry.get("node", null)
		if target_node == null or not is_instance_valid(target_node):
			_registered.remove_at(_cursor)
			continue
		_update_entry_lod(entry, target_node.global_position.distance_to(_focus_position))
		_cursor += 1
		checked += 1


func set_focus_position(pos: Vector3) -> void:
	_focus_position = pos


func register_lod_group(root_node: Node3D, lod0: Node3D, lod1: Node3D = null, lod2: Node3D = null, hlod: Node3D = null) -> void:
	if root_node == null:
		return
	_registered.append({
		"node": root_node,
		"lod0": lod0,
		"lod1": lod1,
		"lod2": lod2,
		"hlod": hlod,
		"current": -1,
	})


func unregister_node(root_node: Node3D) -> void:
	for i in range(_registered.size() - 1, -1, -1):
		if _registered[i].get("node", null) == root_node:
			_registered.remove_at(i)


func compute_lod_for_distance(distance_m: float) -> LODLevel:
	var bias: float = maxf(0.4, _lod_bias)
	if distance_m <= BASE_LOD0_DIST * bias:
		return LODLevel.LOD0
	if distance_m <= BASE_LOD1_DIST * bias:
		return LODLevel.LOD1
	if distance_m <= BASE_LOD2_DIST * bias:
		return LODLevel.LOD2
	return LODLevel.HLOD


func _update_entry_lod(entry: Dictionary, dist: float) -> void:
	var level: LODLevel = compute_lod_for_distance(dist)
	if int(entry["current"]) == level:
		return
	entry["current"] = level

	var lod0: Node3D = entry.get("lod0", null)
	var lod1: Node3D = entry.get("lod1", null)
	var lod2: Node3D = entry.get("lod2", null)
	var hlod: Node3D = entry.get("hlod", null)

	if lod0 != null and is_instance_valid(lod0):
		lod0.visible = (level == LODLevel.LOD0) or (level == LODLevel.LOD1 and lod1 == null)
	if lod1 != null and is_instance_valid(lod1):
		lod1.visible = (level == LODLevel.LOD1)
	if lod2 != null and is_instance_valid(lod2):
		lod2.visible = (level == LODLevel.LOD2)
	if hlod != null and is_instance_valid(hlod):
		hlod.visible = (level == LODLevel.HLOD) or (level == LODLevel.LOD2 and lod2 == null)


func _on_profile_changed(_id: int, profile_data: Dictionary) -> void:
	_lod_bias = float(profile_data.get("lod_bias", 1.0))
	for entry in _registered:
		entry["current"] = -1


func get_registered_count() -> int:
	return _registered.size()
