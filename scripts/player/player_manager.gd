extends Node
## PlayerManager: Tracks Ragav (THE ALPHA) runtime state, identity secrecy & active vehicle.

signal health_changed(current: float, maximum: float)
signal exposure_changed(exposure: float)
signal vehicle_state_changed(in_vehicle: bool, vehicle_name: String)

var player_node: Node3D = null
var active_vehicle: Node3D = null

var health: float = 100.0
var max_health: float = 100.0
var alpha_exposure: float = 0.0   # 0.0 = secret identity safe; 100.0 = public/KALI suspect Ragav
var inventory: Array[String] = ["acb_case_photo", "encrypted_burner_phone"]
var properties: Array[String] = ["safehouse_johari"]
var current_speed_kmh: float = 0.0

func register_player(node: Node3D) -> void:
	player_node = node

func get_player_local_position() -> Vector3:
	if is_instance_valid(active_vehicle):
		return active_vehicle.global_position
	if is_instance_valid(player_node):
		return player_node.global_position
	return Vector3.ZERO

func get_player_global_position() -> Vector3:
	return WorldManager.local_to_global(get_player_local_position())

func get_player_velocity_mps() -> Vector3:
	if is_instance_valid(active_vehicle) and "velocity" in active_vehicle:
		return active_vehicle.velocity
	if is_instance_valid(player_node) and "velocity" in player_node:
		return player_node.velocity
	return Vector3.ZERO

func enter_vehicle(vehicle_node: Node3D, display_name: String) -> void:
	active_vehicle = vehicle_node
	vehicle_state_changed.emit(true, display_name)

func exit_vehicle() -> void:
	active_vehicle = null
	current_speed_kmh = 0.0
	vehicle_state_changed.emit(false, "")

func add_alpha_exposure(delta_val: float) -> void:
	alpha_exposure = clampf(alpha_exposure + delta_val, 0.0, 100.0)
	exposure_changed.emit(alpha_exposure)

func set_health(value: float) -> void:
	health = clampf(value, 0.0, max_health)
	health_changed.emit(health, max_health)

func export_save_dict() -> Dictionary:
	var gpos: Vector3 = get_player_global_position()
	var vehicle_id: String = ""
	if is_instance_valid(active_vehicle) and "vehicle_id" in active_vehicle:
		vehicle_id = str(active_vehicle.vehicle_id)
	return {
		"name": "Ragav",
		"codename": "THE ALPHA",
		"gang": "RAGA FOR REVENGE",
		"region_id": WorldManager.current_region_id,
		"chunk_id": "",
		"world_pos": [gpos.x, gpos.y, gpos.z],
		"facing_deg": rad_to_deg(player_node.rotation.y) if is_instance_valid(player_node) else 0.0,
		"health": health,
		"max_health": max_health,
		"money_inr": EconomyManager.balance_inr,
		"alpha_exposure": alpha_exposure,
		"current_vehicle_id": vehicle_id
	}

func apply_save_dict(data: Dictionary) -> void:
	health = float(data.get("health", 100.0))
	max_health = float(data.get("max_health", 100.0))
	alpha_exposure = float(data.get("alpha_exposure", 0.0))
	EconomyManager.set_balance(int(data.get("money_inr", 15000)))
	health_changed.emit(health, max_health)
	exposure_changed.emit(alpha_exposure)
