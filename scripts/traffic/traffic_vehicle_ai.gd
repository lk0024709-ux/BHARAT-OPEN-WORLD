extends CharacterBody3D
## TrafficVehicleAI: Lightweight road-lane traffic vehicle for Jaipur & NH-48.

@export var cruise_speed_mps: float = 12.5

var _start_pt: Vector3 = Vector3.ZERO
var _end_pt: Vector3 = Vector3.FORWARD * 64.0
var _dir: Vector3 = Vector3.FORWARD

func configure_lane(from_pt: Vector3, to_pt: Vector3) -> void:
	_start_pt = from_pt
	_end_pt = to_pt
	var flat_dir := Vector3(to_pt.x - from_pt.x, 0.0, to_pt.z - from_pt.z)
	if flat_dir.length() > 0.1:
		_dir = flat_dir.normalized()
		look_at(global_position + _dir, Vector3.UP)

func _physics_process(delta: float) -> void:
	if GameManager.current_state != GameManager.GameState.PLAYING:
		return
	# Yield near player if directly ahead
	var ppos: Vector3 = PlayerManager.get_player_local_position()
	var to_player: Vector3 = ppos - global_position
	if to_player.length() < 9.0 and to_player.normalized().dot(_dir) > 0.6:
		velocity = Vector3.ZERO
	else:
		velocity = _dir * cruise_speed_mps
	move_and_slide()

	if global_position.distance_to(_end_pt) < 4.0:
		global_position = _start_pt + Vector3(0.0, 0.6, 0.0)
