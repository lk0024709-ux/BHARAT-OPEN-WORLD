extends CharacterBody3D
## VehicleController: Stable Mobile-optimized arcade-physics road vehicle
## (supports cars & motorcycles) with km/h telemetry, fuel & chase camera.

@export var vehicle_id: String = "sedan_amber"
@export var display_name: String = "Rathore Street Sedan"
@export var max_speed_kmh: float = 135.0
@export var acceleration_mps2: float = 11.5
@export var brake_mps2: float = 20.0
@export var turn_rate_rad: float = 2.1
@export var fuel: float = 50.0
@export var max_fuel: float = 50.0

@onready var chase_cam: Camera3D = $ChasePivot/Camera3D
@onready var chase_pivot: Node3D = $ChasePivot

var _is_player_driven: bool = false
var _forward_speed_mps: float = 0.0
var _virtual_input: Vector2 = Vector2.ZERO
var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")

func _ready() -> void:
	add_to_group("driveable_vehicles")
	if is_instance_valid(chase_cam):
		chase_cam.current = false
	if not WorldManager.origin_rebased.is_connected(_on_origin_rebased):
		WorldManager.origin_rebased.connect(_on_origin_rebased)

func set_player_driven(active: bool) -> void:
	_is_player_driven = active
	if is_instance_valid(chase_cam):
		chase_cam.current = active

func set_virtual_drive_input(vec: Vector2) -> void:
	_virtual_input = vec

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= _gravity * delta
	else:
		velocity.y = 0.0

	if _is_player_driven and GameManager.current_state == GameManager.GameState.PLAYING:
		var inp := Input.get_vector("move_left", "move_right", "move_forward", "move_backward")
		if _virtual_input.length() > 0.05:
			inp = _virtual_input
		var throttle: float = -inp.y # W / Up is negative Y in get_vector
		var steer: float = -inp.x

		var max_mps: float = max_speed_kmh / 3.6
		if fuel <= 0.0:
			throttle = minf(throttle, 0.0)

		if throttle > 0.05:
			_forward_speed_mps = move_toward(_forward_speed_mps, max_mps * throttle, acceleration_mps2 * delta)
			fuel = maxf(0.0, fuel - 0.015 * delta * absf(throttle))
		elif throttle < -0.05:
			if _forward_speed_mps > 1.0:
				_forward_speed_mps = move_toward(_forward_speed_mps, 0.0, brake_mps2 * delta)
			else:
				_forward_speed_mps = move_toward(_forward_speed_mps, -12.0, acceleration_mps2 * 0.7 * delta)
		else:
			_forward_speed_mps = move_toward(_forward_speed_mps, 0.0, 5.5 * delta)

		var speed_factor: float = clampf(absf(_forward_speed_mps) / 6.0, 0.0, 1.0)
		var dir_sign: float = 1.0 if _forward_speed_mps >= 0.0 else -1.0
		rotation.y += steer * turn_rate_rad * speed_factor * dir_sign * delta

		if Input.is_action_just_pressed("horn"):
			AudioManager.play_horn()

		PlayerManager.current_speed_kmh = absf(_forward_speed_mps) * 3.6
	else:
		_forward_speed_mps = move_toward(_forward_speed_mps, 0.0, 10.0 * delta)

	var forward_vec: Vector3 = -global_transform.basis.z
	velocity.x = forward_vec.x * _forward_speed_mps
	velocity.z = forward_vec.z * _forward_speed_mps
	move_and_slide()

func _on_origin_rebased(shift_delta: Vector3) -> void:
	global_position += shift_delta
