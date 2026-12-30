class_name VehicleController
extends CharacterBody3D
## Lightweight vehicle supporting player driving and pooled low-cost traffic lane movement.

const MAX_DRIVE_SPEED := 18.0
const TRAFFIC_SPEED := 8.5

var is_hero_vehicle: bool = false
var driver: Node3D = null
var lane_direction: Vector3 = Vector3.FORWARD
var lane_active: bool = false
var _body_mesh: MeshInstance3D = null
var _collider: CollisionShape3D = null


func _ready() -> void:
	_setup_vehicle_body()


func _setup_vehicle_body() -> void:
	_collider = CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.9, 1.15, 4.1)
	_collider.shape = box
	_collider.position = Vector3(0.0, 0.65, 0.0)
	add_child(_collider)

	_body_mesh = MeshInstance3D.new()
	_body_mesh.mesh = ProceduralAssets.get_mesh("vehicle_body")
	_body_mesh.material_override = ProceduralAssets.get_material("vehicle_hero" if is_hero_vehicle else "vehicle_traffic")
	_body_mesh.position = Vector3(0.0, 0.65, 0.0)
	add_child(_body_mesh)


func configure_as_hero(hero: bool) -> void:
	is_hero_vehicle = hero
	if _body_mesh != null:
		_body_mesh.material_override = ProceduralAssets.get_material("vehicle_hero" if hero else "vehicle_traffic")


func set_driver(new_driver: Node3D) -> void:
	driver = new_driver
	lane_active = (driver == null and not is_hero_vehicle)


func on_pool_acquire() -> void:
	lane_active = true
	velocity = Vector3.ZERO


func on_pool_release() -> void:
	lane_active = false
	driver = null
	velocity = Vector3.ZERO


func _physics_process(delta: float) -> void:
	if driver != null:
		var steer: float = Input.get_axis("move_right", "move_left")
		var throttle: float = Input.get_axis("move_backward", "move_forward")
		rotation.y += steer * 1.9 * delta * (1.0 if throttle >= 0.0 else -1.0)
		var forward := -global_transform.basis.z
		velocity = forward * (throttle * MAX_DRIVE_SPEED)
		velocity.y = 0.0 if is_on_floor() else -9.8
		move_and_slide()
	elif lane_active:
		# Simple kinematic lane progression for low CPU cost on Android.
		global_position += lane_direction * (TRAFFIC_SPEED * delta)
	elif is_hero_vehicle:
		# Gentle idle demo roll during benchmark if no driver is attached.
		pass
