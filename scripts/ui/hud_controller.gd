extends Control
## HUDController: Displays Ragav/THE ALPHA telemetry, mission tracker, & Android touch controls.

@onready var district_label: Label = $TopLeft/VBox/DistrictLabel
@onready var alpha_label: Label = $TopLeft/VBox/AlphaLabel
@onready var health_bar: ProgressBar = $TopLeft/VBox/HealthBar

@onready var money_label: Label = $TopRight/VBox/MoneyLabel
@onready var speed_label: Label = $TopRight/VBox/SpeedLabel
@onready var perf_label: Label = $TopRight/VBox/PerfLabel

@onready var mission_title: Label = $BottomLeft/MissionBox/VBox/MissionTitle
@onready var mission_obj: Label = $BottomLeft/MissionBox/VBox/MissionObjective
@onready var toast_label: Label = $TopCenterToast

@onready var map_btn: Button = $TopRight/VBox/Buttons/MapButton
@onready var save_btn: Button = $TopRight/VBox/Buttons/SaveButton
@onready var interact_btn: Button = $TouchControls/InteractButton
@onready var up_btn: Button = $TouchControls/DPad/Up
@onready var down_btn: Button = $TouchControls/DPad/Down
@onready var left_btn: Button = $TouchControls/DPad/Left
@onready var right_btn: Button = $TouchControls/DPad/Right

var _current_objective_target: Vector3 = Vector3.ZERO
var _toast_timer: float = 0.0

func _ready() -> void:
	EconomyManager.balance_changed.connect(_on_balance_changed)
	PlayerManager.health_changed.connect(_on_health_changed)
	PlayerManager.exposure_changed.connect(_on_exposure_changed)
	MissionManager.mission_updated.connect(_on_mission_updated)
	GameManager.toast_message.connect(_on_toast)

	map_btn.pressed.connect(func() -> void:
		var ev := InputEventAction.new()
		ev.action = "toggle_map"
		ev.pressed = true
		Input.parse_input_event(ev)
	)
	save_btn.pressed.connect(func() -> void:
		GameManager.save_current_game(0)
	)
	interact_btn.pressed.connect(func() -> void:
		if is_instance_valid(PlayerManager.player_node) and PlayerManager.player_node.has_method("trigger_interact"):
			PlayerManager.player_node.call("trigger_interact")
	)

	_on_balance_changed(EconomyManager.balance_inr)
	_on_health_changed(PlayerManager.health, PlayerManager.max_health)
	_on_exposure_changed(PlayerManager.alpha_exposure)
	toast_label.visible = false

func _process(delta: float) -> void:
	if not visible:
		return
	var gpos: Vector3 = PlayerManager.get_player_global_position()
	district_label.text = WorldManager.get_district_at_global_pos(gpos)
	speed_label.text = "%d km/h" % int(round(PlayerManager.current_speed_kmh))
	perf_label.text = "FPS: %d  |  Chunks: %d" % [Engine.get_frames_per_second(), StreamingManager.get_loaded_chunk_count()]

	if _current_objective_target != Vector3.ZERO:
		var dist_m: int = int(Vector2(gpos.x, gpos.z).distance_to(Vector2(_current_objective_target.x, _current_objective_target.z)))
		mission_obj.text = "%s (%dm)" % [mission_obj.get_meta("base_text", ""), dist_m]

	if _toast_timer > 0.0:
		_toast_timer -= delta
		if _toast_timer <= 0.0:
			toast_label.visible = false

	_poll_touch_dpad()

func _poll_touch_dpad() -> void:
	var vec := Vector2.ZERO
	if up_btn.button_pressed:
		vec.y -= 1.0
	if down_btn.button_pressed:
		vec.y += 1.0
	if left_btn.button_pressed:
		vec.x -= 1.0
	if right_btn.button_pressed:
		vec.x += 1.0
	if is_instance_valid(PlayerManager.active_vehicle) and PlayerManager.active_vehicle.has_method("set_virtual_drive_input"):
		PlayerManager.active_vehicle.call("set_virtual_drive_input", vec)
	elif is_instance_valid(PlayerManager.player_node) and PlayerManager.player_node.has_method("set_virtual_move"):
		PlayerManager.player_node.call("set_virtual_move", vec, false)

func _on_balance_changed(amount: int) -> void:
	money_label.text = "₹%d" % amount

func _on_health_changed(cur: float, maximum: float) -> void:
	health_bar.max_value = maximum
	health_bar.value = cur

func _on_exposure_changed(exposure: float) -> void:
	var stars: String = "★".repeat(PoliceManager.wanted_stars)
	alpha_label.text = "THE ALPHA | Cover Exposure: %d%% %s" % [int(exposure), stars]

func _on_mission_updated(title: String, obj_text: String, target_global: Vector3) -> void:
	mission_title.text = title
	mission_obj.set_meta("base_text", obj_text)
	mission_obj.text = obj_text
	_current_objective_target = target_global

func _on_toast(msg: String) -> void:
	toast_label.text = msg
	toast_label.visible = true
	_toast_timer = 3.2
