extends Node
## GameManager: Top-level orchestrator for boot, save/load, pause & safe fast-travel.

signal game_state_changed(new_state: GameState)
signal toast_message(text: String)

enum GameState {
	BOOT,
	MAIN_MENU,
	PLAYING,
	PAUSED,
	FAST_TRAVEL
}

var current_state: GameState = GameState.BOOT
var _fast_travel_in_progress: bool = false

func set_game_state(new_state: GameState) -> void:
	current_state = new_state
	get_tree().paused = (new_state == GameState.PAUSED)
	game_state_changed.emit(new_state)

func save_current_game(slot_id: int = 0) -> bool:
	var state: Dictionary = SaveManager.read_state(slot_id) if SaveManager.has_save(slot_id) else SaveManager.create_default_state()
	state["player"] = PlayerManager.export_save_dict()
	state["mission_progress"] = MissionManager.export_progress_dict()
	state["gang_resources"] = {
		"reputation": EconomyManager.gang_reputation,
		"associates_ready": ["Karan", "Garv"]
	}
	state["discovered_locations"] = WorldManager.discovered_locations.keys()
	state["unlocks"] = {
		"metro": MetroManager.unlocked_cities.duplicate(),
		"rail": RailManager.unlocked_routes.duplicate(),
		"flight": FlightManager.unlocked_airports.duplicate()
	}
	var ok: bool = SaveManager.write_state_atomic(state, slot_id)
	toast_message.emit("Game Saved" if ok else "Save Failed!")
	return ok

func load_saved_game(slot_id: int = 0) -> Dictionary:
	var state: Dictionary = SaveManager.read_state(slot_id)
	var pdata: Dictionary = state.get("player", {})
	PlayerManager.apply_save_dict(pdata)

	var gang: Dictionary = state.get("gang_resources", {})
	EconomyManager.gang_reputation = int(gang.get("reputation", 10))

	for loc_id in state.get("discovered_locations", []):
		WorldManager.discovered_locations[str(loc_id)] = true

	var mp: Dictionary = state.get("mission_progress", {})
	MissionManager.start_or_restore_mission(
		str(mp.get("active_mission_id", "m01_buried_file")),
		int(mp.get("active_objective_index", 0)),
		mp.get("completed_missions", [])
	)
	return state

func execute_fast_travel(dest_global_pos: Vector3, cost_inr: int, label: String) -> bool:
	# Guard against double-charging or concurrent transitions
	if _fast_travel_in_progress:
		return false
	if cost_inr < 0:
		toast_message.emit("Invalid destination")
		return false
	if not EconomyManager.can_afford(cost_inr):
		toast_message.emit("Need ₹%d for %s" % [cost_inr, label])
		return false

	_fast_travel_in_progress = true
	set_game_state(GameState.FAST_TRAVEL)

	# 1-2: Validate & debit payment once
	if not EconomyManager.spend(cost_inr, "FastTravel:" + label):
		_fast_travel_in_progress = false
		set_game_state(GameState.PLAYING)
		return false

	# 3: Save pre-travel state
	save_current_game(0)

	# 4-5: Transition & restore player state at destination
	if is_instance_valid(PlayerManager.active_vehicle):
		PlayerManager.exit_vehicle()

	var local_target: Vector3 = WorldManager.global_to_local(dest_global_pos)
	if is_instance_valid(PlayerManager.player_node):
		PlayerManager.player_node.global_position = local_target
		if "velocity" in PlayerManager.player_node:
			PlayerManager.player_node.velocity = Vector3.ZERO
	StreamingManager.force_load_around_position(dest_global_pos)

	# 6: Save post-arrival state
	save_current_game(0)
	_fast_travel_in_progress = false
	set_game_state(GameState.PLAYING)
	toast_message.emit("Arrived: " + label)
	return true
