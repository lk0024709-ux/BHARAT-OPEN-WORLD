extends Node
## SaveManager: Versioned, atomic offline-first save system with backup rotation.

signal save_completed(slot_id: int, success: bool)
signal load_completed(slot_id: int, data: Dictionary)

const SAVE_VERSION: int = 1
const SAVE_DIR: String = "user://saves"

var _cached_state: Dictionary = {}

func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(SAVE_DIR))

func get_slot_path(slot_id: int) -> String:
	return "%s/slot_%d.json" % [SAVE_DIR, slot_id]

func get_backup_path(slot_id: int) -> String:
	return "%s/slot_%d.json.bak" % [SAVE_DIR, slot_id]

func has_save(slot_id: int = 0) -> bool:
	return FileAccess.file_exists(get_slot_path(slot_id)) or FileAccess.file_exists(get_backup_path(slot_id))

func create_default_state() -> Dictionary:
	return {
		"version": SAVE_VERSION,
		"saved_at_unix": Time.get_unix_time_from_system(),
		"player": {
			"name": "Ragav",
			"codename": "THE ALPHA",
			"gang": "RAGA FOR REVENGE",
			"region_id": "jaipur",
			"chunk_id": "jpr_old_city_center",
			"world_pos": [0.0, 1.2, 18.0],
			"facing_deg": 0.0,
			"health": 100.0,
			"max_health": 100.0,
			"money_inr": 15000,
			"alpha_exposure": 0.0,
			"current_vehicle_id": ""
		},
		"inventory": ["acb_case_photo", "encrypted_burner_phone"],
		"properties": ["safehouse_johari"],
		"gang_resources": {
			"reputation": 10,
			"associates_ready": ["Karan", "Garv"]
		},
		"mission_progress": {
			"active_mission_id": "m01_buried_file",
			"active_objective_index": 0,
			"completed_missions": []
		},
		"discovered_locations": ["safehouse_johari", "tripolia_gate", "karan_garage", "metro_badi_chaupar"],
		"npc_states": {},
		"kali_territories": {
			"jaipur_industrial": 0.65,
			"nh48_corridor": 0.45
		},
		"unlocks": {
			"metro": ["jaipur"],
			"rail": [],
			"flight": []
		},
		"chunk_states": {}
	}

func write_state_atomic(data: Dictionary, slot_id: int = 0) -> bool:
	var payload: Dictionary = data.duplicate(true)
	payload["version"] = SAVE_VERSION
	payload["saved_at_unix"] = Time.get_unix_time_from_system()

	var target_path: String = get_slot_path(slot_id)
	var tmp_path: String = "%s.tmp" % target_path
	var bak_path: String = get_backup_path(slot_id)

	var json_text: String = JSON.stringify(payload, "\t")
	var tmp_file := FileAccess.open(tmp_path, FileAccess.WRITE)
	if tmp_file == null:
		save_completed.emit(slot_id, false)
		return false
	tmp_file.store_string(json_text)
	tmp_file.flush()
	tmp_file.close()

	var abs_dir: DirAccess = DirAccess.open(SAVE_DIR)
	if abs_dir == null:
		save_completed.emit(slot_id, false)
		return false

	if FileAccess.file_exists(target_path):
		if FileAccess.file_exists(bak_path):
			abs_dir.remove(bak_path.get_file())
		abs_dir.rename(target_path.get_file(), bak_path.get_file())

	var rename_err: Error = abs_dir.rename(tmp_path.get_file(), target_path.get_file())
	if rename_err != OK:
		save_completed.emit(slot_id, false)
		return false

	_cached_state = payload
	save_completed.emit(slot_id, true)
	return true

func read_state(slot_id: int = 0) -> Dictionary:
	var primary: Dictionary = _try_parse_file(get_slot_path(slot_id))
	if not primary.is_empty():
		_cached_state = primary
		load_completed.emit(slot_id, primary)
		return primary

	var backup: Dictionary = _try_parse_file(get_backup_path(slot_id))
	if not backup.is_empty():
		_cached_state = backup
		load_completed.emit(slot_id, backup)
		return backup

	var fresh: Dictionary = create_default_state()
	_cached_state = fresh
	load_completed.emit(slot_id, fresh)
	return fresh

func save_chunk_state(chunk_id: String, state: Dictionary) -> void:
	if _cached_state.is_empty():
		_cached_state = create_default_state()
	var chunks: Dictionary = _cached_state.get("chunk_states", {})
	chunks[chunk_id] = state
	_cached_state["chunk_states"] = chunks

func get_chunk_state(chunk_id: String) -> Dictionary:
	var chunks: Dictionary = _cached_state.get("chunk_states", {})
	return chunks.get(chunk_id, {})

func _try_parse_file(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var text: String = file.get_as_text()
	file.close()
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) == TYPE_DICTIONARY:
		return parsed
	return {}
