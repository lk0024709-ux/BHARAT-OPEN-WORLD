extends CharacterBody3D
## PlayerController: Third-person controller for Ragav (THE ALPHA).
## Supports keyboard/mouse and Android touch virtual joystick + swipe-look.

@export var walk_speed: float = 5.2
@export var sprint_speed: float = 9.0
@export var rotation_speed: float = 10.0
@export var mouse_sensitivity: float = 0.003

@onready var camera_pivot: Node3D = $CameraPivot
@onready var spring_arm: SpringArm3D = $CameraPivot/SpringArm3D
@onready var visual_mesh: Node3D = $VisualMesh

var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _yaw: float = 0.0
var _pitch: float = -0.25
var _virtual_move: Vector2 = Vector2.ZERO
var _virtual_sprint: bool = false
var _is_driving: bool = false
var _nearby_vehicle: Node3D = null

func _ready() -> void:
	PlayerManager.register_player(self)
	if not WorldManager.origin_rebased.is_connected(_on_origin_rebased):
		WorldManager.origin_rebased.connect(_on_origin_rebased)

func set_virtual_move(vec: Vector2, is_sprinting: bool = false) -> void:
	_virtual_move = vec
	_virtual_sprint = is_sprinting

func add_look_delta(delta_xy: Vector2) -> void:
	_yaw -= delta_xy.x * mouse_sensitivity
	_pitch = clampf(_pitch - delta_xy.y * mouse_sensitivity, -0.95, 0.35)

func _unhandled_input(event: InputEvent) -> void:
	if GameManager.current_state != GameManager.GameState.PLAYING:
		return
	if event is InputEventMouseMotion and Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT):
		add_look_delta(event.relative)
	elif event is InputEventScreenDrag and event.position.x > get_viewport().get_visible_rect().size.x * 0.45:
		add_look_delta(event.relative)
	elif event.is_action_pressed("interact"):
		trigger_interact()

func trigger_interact() -> void:
	if _is_driving and is_instance_valid(PlayerManager.active_vehicle):
		_exit_current_vehicle()
		return
	var candidate: Node3D = _find_nearest_vehicle()
	if candidate != null:
		_enter_vehicle(candidate)

func _enter_vehicle(vehicle: Node3D) -> void:
	_is_driving = true
	visible = false
	$CollisionShape3D.disabled = true
	camera_pivot.visible = false
	vehicle.call("set_player_driven", true)
	var vname: String = vehicle.get("display_name") if "display_name" in vehicle else "Vehicle"
	PlayerManager.enter_vehicle(vehicle, vname)

func _exit_current_vehicle() -> void:
	var veh: Node3D = PlayerManager.active_vehicle
	if is_instance_valid(veh):
		veh.call("set_player_driven", false)
		global_position = veh.global_position + veh.global_transform.basis.x * 2.4 + Vector3(0, 0.5, 0)
	_is_driving = false
	visible = true
	$CollisionShape3D.disabled = false
	camera_pivot.visible = true
	PlayerManager.exit_vehicle()

func _physics_process(delta: float) -> void:
	if GameManager.current_state != GameManager.GameState.PLAYING:
		return

	if _is_driving:
		# Follow vehicle for streaming/mission checks while vehicle handles physics
		if is_instance_valid(PlayerManager.active_vehicle):
			global_position = PlayerManager.active_vehicle.global_position
		StreamingManager.update_streaming(global_position, PlayerManager.get_player_velocity_mps(), delta)
		MissionManager.check_player_progress(WorldManager.local_to_global(global_position))
		return

	camera_pivot.rotation = Vector3(_pitch, _yaw, 0.0)

	if not is_on_floor():
		velocity.y -= _gravity * delta

	var input_vec := Input.get_vector("move_left", "move_right", "move_forward", "move_backward")
	if _virtual_move.length() > 0.05:
		input_vec = _virtual_move

	var cam_basis := Basis(Vector3.UP, _yaw)
	var move_dir := (cam_basis * Vector3(input_vec.x, 0.0, input_vec.y)).normalized()
	var sprinting: bool = Input.is_action_pressed("sprint") or _virtual_sprint
	var target_speed: float = sprint_speed if sprinting else walk_speed

	if move_dir.length() > 0.01:
		velocity.x = move_dir.x * target_speed
		velocity.z = move_dir.z * target_speed
		var target_angle := atan2(move_dir.x, move_dir.z)
		visual_mesh.rotation.y = lerp_angle(visual_mesh.rotation.y, target_angle, rotation_speed * delta)
	else:
		velocity.x = move_toward(velocity.x, 0.0, walk_speed * 8.0 * delta)
		velocity.z = move_toward(velocity.z, 0.0, walk_speed * 8.0 * delta)

	move_and_slide()
	StreamingManager.update_streaming(global_position, velocity, delta)
	MissionManager.check_player_progress(WorldManager.local_to_global(global_position))

func _find_nearest_vehicle() -> Node3D:
	var best: Node3D = null
	var best_dist: float = 4.2
	for node in get_tree().get_nodes_in_group("driveable_vehicles"):
		if node is Node3D:
			var d: float = global_position.distance_to((node as Node3D).global_position)
			if d < best_dist:
				best_dist = d
				best = node
	return best

func _on_origin_rebased(shift_delta: Vector3) -> void:
	global_position += shift_delta
