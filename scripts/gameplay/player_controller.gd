class_name PlayerController
extends CharacterBody3D
## Third-person player controller supporting desktop WASD and Android virtual touch input.

const WALK_SPEED := 5.5
const SPRINT_SPEED := 9.0
const GRAVITY := 18.0

var move_input_override: Vector2 = Vector2.ZERO
var sprint_override: bool = false
var current_vehicle: VehicleController = null
var _mesh: MeshInstance3D = null
var _camera_pivot: Node3D = null
var _camera: Camera3D = null
var _anim_phase: float = 0.0


func _ready() -> void:
	_setup_visual_and_collider()
	_setup_camera()


func _setup_visual_and_collider() -> void:
	var col := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.35
	cap.height = 1.7
	col.shape = cap
	col.position = Vector3(0.0, 0.85, 0.0)
	add_child(col)

	_mesh = MeshInstance3D.new()
	_mesh.mesh = ProceduralAssets.get_mesh("character_body")
	_mesh.material_override = ProceduralAssets.get_material("player")
	_mesh.position = Vector3(0.0, 0.85, 0.0)
	add_child(_mesh)


func _setup_camera() -> void:
	_camera_pivot = Node3D.new()
	_camera_pivot.position = Vector3(0.0, 1.8, 0.0)
	add_child(_camera_pivot)

	_camera = Camera3D.new()
	_camera.current = true
	_camera.far = 180.0
	_camera.fov = 65.0
	_camera.position = Vector3(0.0, 2.2, 6.2)
	_camera_pivot.add_child(_camera)
	_camera.look_at(_camera_pivot.global_position, Vector3.UP)


func get_camera() -> Camera3D:
	return _camera


func set_camera_active(active: bool) -> void:
	if _camera != null:
		_camera.current = active


func _physics_process(delta: float) -> void:
	if current_vehicle != null and is_instance_valid(current_vehicle):
		global_position = current_vehicle.global_position + Vector3(0.0, 1.4, 0.0)
		return

	var input_vec: Vector2 = move_input_override
	if input_vec.length_squared() < 0.01:
		input_vec = Input.get_vector("move_left", "move_right", "move_forward", "move_backward")

	var speed: float = SPRINT_SPEED if (sprint_override or Input.is_action_pressed("sprint")) else WALK_SPEED
	var wish_dir := Vector3(input_vec.x, 0.0, input_vec.y)
	if wish_dir.length_squared() > 0.001:
		wish_dir = wish_dir.normalized()
		velocity.x = wish_dir.x * speed
		velocity.z = wish_dir.z * speed
		_mesh.rotation.y = atan2(wish_dir.x, wish_dir.z)
		_anim_phase += delta * speed * 1.4
		_mesh.position.y = 0.85 + absf(sin(_anim_phase)) * 0.08
	else:
		velocity.x = move_toward(velocity.x, 0.0, speed * 8.0 * delta)
		velocity.z = move_toward(velocity.z, 0.0, speed * 8.0 * delta)
		_mesh.position.y = 0.85

	if not is_on_floor():
		velocity.y -= GRAVITY * delta
	else:
		velocity.y = 0.0

	move_and_slide()


func enter_vehicle(vehicle: VehicleController) -> void:
	if vehicle == null:
		return
	current_vehicle = vehicle
	vehicle.set_driver(self)
	_mesh.visible = false


func exit_vehicle() -> void:
	if current_vehicle == null:
		return
	var exit_pos: Vector3 = current_vehicle.global_position + Vector3(2.2, 0.1, 0.0)
	current_vehicle.set_driver(null)
	current_vehicle = null
	global_position = exit_pos
	_mesh.visible = true
