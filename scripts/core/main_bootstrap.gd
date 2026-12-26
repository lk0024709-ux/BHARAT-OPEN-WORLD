extends Node
## MainBootstrap: Entry scene script for BHARAT: OPEN WORLD.

@onready var world_root: Node3D = $WorldRoot
@onready var title_overlay: Control = $MenuLayer/TitleOverlay
@onready var continue_btn: Button = $MenuLayer/TitleOverlay/Panel/VBox/ContinueButton
@onready var new_game_btn: Button = $MenuLayer/TitleOverlay/Panel/VBox/NewGameButton
@onready var hud: Control = $UILayer/HUD
@onready var map_ui: Control = $UILayer/WorldMapUI

func _ready() -> void:
	GameManager.set_game_state(GameManager.GameState.MAIN_MENU)
	hud.visible = false
	map_ui.visible = false
	continue_btn.disabled = not SaveManager.has_save(0)

	continue_btn.pressed.connect(_on_continue_pressed)
	new_game_btn.pressed.connect(_on_new_game_pressed)

func _unhandled_input(event: InputEvent) -> void:
	if GameManager.current_state == GameManager.GameState.MAIN_MENU:
		return
	if event.is_action_pressed("toggle_map"):
		_toggle_map()
	elif event.is_action_pressed("pause_game"):
		if map_ui.visible:
			_toggle_map()
		else:
			var next_state := GameManager.GameState.PAUSED if GameManager.current_state == GameManager.GameState.PLAYING else GameManager.GameState.PLAYING
			GameManager.set_game_state(next_state)

func _on_continue_pressed() -> void:
	var state: Dictionary = GameManager.load_saved_game(0)
	_start_world(state)

func _on_new_game_pressed() -> void:
	var fresh: Dictionary = SaveManager.create_default_state()
	SaveManager.write_state_atomic(fresh, 0)
	GameManager.load_saved_game(0)
	_start_world(fresh)

func _start_world(state: Dictionary) -> void:
	var pdata: Dictionary = state.get("player", {})
	var pos_arr: Array = pdata.get("world_pos", [0.0, 1.2, 18.0])
	var spawn_global := Vector3(float(pos_arr[0]), float(pos_arr[1]), float(pos_arr[2]))

	var streaming_root: Node3D = world_root.get_node("StreamingRoot") as Node3D
	var traffic_root: Node3D = world_root.get_node("TrafficPool") as Node3D
	var npc_root: Node3D = world_root.get_node("NPCPool") as Node3D
	StreamingManager.set_streaming_root(streaming_root)
	TrafficManager.set_pools(traffic_root, npc_root)

	StreamingManager.force_load_around_position(spawn_global)

	var player: Node3D = world_root.get_node("PlayerRagav") as Node3D
	if player != null:
		player.global_position = WorldManager.global_to_local(spawn_global)

	title_overlay.visible = false
	hud.visible = true
	GameManager.set_game_state(GameManager.GameState.PLAYING)
	GameManager.toast_message.emit("Jaipur - Old City | Codename: THE ALPHA")

func _toggle_map() -> void:
	map_ui.visible = not map_ui.visible
	if map_ui.visible:
		map_ui.call("refresh_map")
		GameManager.set_game_state(GameManager.GameState.PAUSED)
	else:
		GameManager.set_game_state(GameManager.GameState.PLAYING)
