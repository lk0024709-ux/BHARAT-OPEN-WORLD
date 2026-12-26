extends Node
## MissionManager: Tracks Ragav (THE ALPHA) Act I Jaipur story objectives & rewards.

signal mission_updated(title: String, objective_text: String, target_global_pos: Vector3)
signal mission_completed(mission_id: String, reward_inr: int)

const ACT1_PATH: String = "res://data/missions/act1_jaipur_missions.json"

var missions: Dictionary = {}
var active_mission_id: String = ""
var active_objective_index: int = 0
var completed_missions: Array[String] = []

func _ready() -> void:
	_load_missions()

func _load_missions() -> void:
	if not FileAccess.file_exists(ACT1_PATH):
		return
	var file := FileAccess.open(ACT1_PATH, FileAccess.READ)
	if file == null:
		return
	var parsed: Variant = JSON.parse_string(file.get_as_text())
	file.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return
	for m in parsed.get("missions", []):
		missions[m.get("id", "")] = m

func start_or_restore_mission(mission_id: String, obj_idx: int = 0, completed_list: Array = []) -> void:
	completed_missions.clear()
	for cid in completed_list:
		completed_missions.append(str(cid))
	active_mission_id = mission_id
	active_objective_index = obj_idx
	_emit_current_objective()

func check_player_progress(player_global_pos: Vector3) -> void:
	if active_mission_id == "" or not missions.has(active_mission_id):
		return
	var m: Dictionary = missions[active_mission_id]
	var objs: Array = m.get("objectives", [])
	if active_objective_index >= objs.size():
		return
	var obj: Dictionary = objs[active_objective_index]
	var t_arr: Array = obj.get("target_pos", [0.0, 0.0, 0.0])
	var target := Vector3(float(t_arr[0]), float(t_arr[1]), float(t_arr[2]))
	var radius: float = float(obj.get("radius", 6.0))
	if Vector2(player_global_pos.x, player_global_pos.z).distance_to(Vector2(target.x, target.z)) <= radius:
		_advance_objective()

func _advance_objective() -> void:
	var m: Dictionary = missions[active_mission_id]
	var objs: Array = m.get("objectives", [])
	active_objective_index += 1
	if active_objective_index >= objs.size():
		var reward_inr: int = int(m.get("reward_inr", 0))
		var reward_rep: int = int(m.get("reward_rep", 0))
		EconomyManager.credit(reward_inr, "Mission: " + m.get("title", ""))
		EconomyManager.add_reputation(reward_rep)
		completed_missions.append(active_mission_id)
		var finished_id: String = active_mission_id
		var next_id: String = m.get("next_mission", "")
		active_mission_id = next_id
		active_objective_index = 0
		mission_completed.emit(finished_id, reward_inr)
	_emit_current_objective()

func _emit_current_objective() -> void:
	if active_mission_id == "" or not missions.has(active_mission_id):
		mission_updated.emit("Free Roam - THE ALPHA", "Explore Jaipur & NH-48. Press M for World Map.", Vector3.ZERO)
		return
	var m: Dictionary = missions[active_mission_id]
	var objs: Array = m.get("objectives", [])
	if active_objective_index < objs.size():
		var obj: Dictionary = objs[active_objective_index]
		var t_arr: Array = obj.get("target_pos", [0.0, 0.0, 0.0])
		var target := Vector3(float(t_arr[0]), float(t_arr[1]), float(t_arr[2]))
		mission_updated.emit(m.get("title", ""), obj.get("text", ""), target)

func export_progress_dict() -> Dictionary:
	return {
		"active_mission_id": active_mission_id,
		"active_objective_index": active_objective_index,
		"completed_missions": completed_missions.duplicate()
	}
