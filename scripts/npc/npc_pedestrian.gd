extends CharacterBody3D
## NPCPedestrian: Lightweight ambient Jaipur sidewalk NPC.

@export var walk_speed_mps: float = 1.4

var _dir: Vector3 = Vector3.FORWARD
var _turn_timer: float = 0.0

func _ready() -> void:
	var angle: float = randf() * TAU
	_dir = Vector3(cos(angle), 0.0, sin(angle))
	_turn_timer = randf_range(3.0, 8.0)

func _physics_process(delta: float) -> void:
	if GameManager.current_state != GameManager.GameState.PLAYING:
		return
	_turn_timer -= delta
	if _turn_timer <= 0.0:
		_turn_timer = randf_range(3.0, 8.0)
		var angle: float = randf() * TAU
		_dir = Vector3(cos(angle), 0.0, sin(angle))
	velocity.x = _dir.x * walk_speed_mps
	velocity.z = _dir.z * walk_speed_mps
	if not is_on_floor():
		velocity.y -= 9.8 * delta
	move_and_slide()
