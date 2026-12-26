extends Control
## WorldMapUI: Layered Bharat & Jaipur Map Interface (Section 9).
## Supports Roads, Highways, Metro, Express Rail, Airports, Cities, Missions, Safehouses.

@onready var map_canvas: Control = $Panel/HBox/MapCanvas
@onready var details_label: RichTextLabel = $Panel/HBox/SidePanel/DetailsLabel
@onready var action_btn: Button = $Panel/HBox/SidePanel/TravelButton
@onready var mode_btn: Button = $Panel/HBox/SidePanel/ModeToggleButton
@onready var close_btn: Button = $Panel/HBox/SidePanel/CloseButton

@onready var chk_highways: CheckBox = $Panel/HBox/SidePanel/Layers/HighwaysCheck
@onready var chk_metro: CheckBox = $Panel/HBox/SidePanel/Layers/MetroCheck
@onready var chk_rail: CheckBox = $Panel/HBox/SidePanel/Layers/RailCheck
@onready var chk_flight: CheckBox = $Panel/HBox/SidePanel/Layers/FlightCheck
@onready var chk_missions: CheckBox = $Panel/HBox/SidePanel/Layers/MissionsCheck

var _local_jaipur_mode: bool = true
var _selected_item: Dictionary = {}

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	map_canvas.draw.connect(_on_canvas_draw)
	map_canvas.gui_input.connect(_on_canvas_input)
	close_btn.pressed.connect(func() -> void:
		var ev := InputEventAction.new()
		ev.action = "toggle_map"
		ev.pressed = true
		Input.parse_input_event(ev)
	)
	mode_btn.pressed.connect(func() -> void:
		_local_jaipur_mode = not _local_jaipur_mode
		mode_btn.text = "Switch to All-Bharat Map" if _local_jaipur_mode else "Switch to Jaipur Region"
		_selected_item = {}
		action_btn.disabled = true
		map_canvas.queue_redraw()
	)
	action_btn.pressed.connect(_on_travel_pressed)
	for chk in [chk_highways, chk_metro, chk_rail, chk_flight, chk_missions]:
		chk.toggled.connect(func(_v: bool) -> void: map_canvas.queue_redraw())

func refresh_map() -> void:
	map_canvas.queue_redraw()

func _on_canvas_draw() -> void:
	var rect: Rect2 = map_canvas.get_rect()
	var size: Vector2 = rect.size
	map_canvas.draw_rect(Rect2(Vector2.ZERO, size), Color(0.08, 0.10, 0.14))

	if _local_jaipur_mode:
		_draw_jaipur_map(size)
	else:
		_draw_bharat_map(size)

func _draw_jaipur_map(size: Vector2) -> void:
	var center := size * 0.5
	var scale: float = minf(size.x, size.y) / 1800.0
	var to_px := func(world_xz: Vector2) -> Vector2:
		return center + Vector2(world_xz.x, world_xz.y + 400.0) * scale

	# NH-48 Highway line
	if chk_highways.button_pressed:
		map_canvas.draw_line(to_px.call(Vector2(0, 200)), to_px.call(Vector2(0, -1800)), Color(0.95, 0.65, 0.2), 4.0)
		map_canvas.draw_line(to_px.call(Vector2(-300, 0)), to_px.call(Vector2(300, 0)), Color(0.7, 0.7, 0.75), 2.5)

	# Metro Pink Line
	if chk_metro.button_pressed:
		var stations: Array = MetroManager.get_jaipur_stations()
		for i in range(stations.size() - 1):
			var p1: Array = stations[i]["pos"]
			var p2: Array = stations[i + 1]["pos"]
			map_canvas.draw_line(to_px.call(Vector2(float(p1[0]), float(p1[2]))), to_px.call(Vector2(float(p2[0]), float(p2[2]))), Color(0.92, 0.36, 0.44), 3.0)
		for st in stations:
			var p: Array = st["pos"]
			map_canvas.draw_circle(to_px.call(Vector2(float(p[0]), float(p[2]))), 6.0, Color(0.95, 0.5, 0.6))

	# Region Locations (Safehouses, Fuel, Landmarks)
	for loc in WorldManager.get_region_locations():
		var p: Array = loc["pos"]
		var pt: Vector2 = to_px.call(Vector2(float(p[0]), float(p[2])))
		var col := Color(0.4, 0.85, 0.55) if loc.get("type") == "safehouse" else Color(0.85, 0.85, 0.9)
		map_canvas.draw_circle(pt, 5.0, col)

	# Player marker
	var pg: Vector3 = PlayerManager.get_player_global_position()
	map_canvas.draw_circle(to_px.call(Vector2(pg.x, pg.z)), 7.0, Color(1.0, 0.92, 0.25))

func _draw_bharat_map(size: Vector2) -> void:
	var to_px := func(km_arr: Array) -> Vector2:
		var nx: float = (float(km_arr[0]) + 600.0) / 2300.0
		var ny: float = (float(km_arr[1]) + 350.0) / 2350.0
		return Vector2(nx * size.x, ny * size.y)

	# Highway corridors
	if chk_highways.button_pressed:
		for c in WorldManager.get_corridors():
			var stops: Array = c.get("stops", [])
			for i in range(stops.size() - 1):
				var c1: Dictionary = WorldManager.get_city_by_id(stops[i])
				var c2: Dictionary = WorldManager.get_city_by_id(stops[i + 1])
				if not c1.is_empty() and not c2.is_empty():
					map_canvas.draw_line(to_px.call(c1["world_km"]), to_px.call(c2["world_km"]), Color(0.9, 0.6, 0.2, 0.8), 2.5)

	# Express Rail routes
	if chk_rail.button_pressed:
		for r in RailManager.rail_data.get("routes", []):
			var c1: Dictionary = WorldManager.get_city_by_id(r["from"])
			var c2: Dictionary = WorldManager.get_city_by_id(r["to"])
			if not c1.is_empty() and not c2.is_empty():
				map_canvas.draw_line(to_px.call(c1["world_km"]), to_px.call(c2["world_km"]), Color(0.35, 0.75, 0.95, 0.85), 2.0)

	# Flight routes from JAI
	if chk_flight.button_pressed:
		var jai: Dictionary = WorldManager.get_city_by_id("jaipur")
		for ap in FlightManager.get_airports():
			var cid: String = ap.get("city_id", "")
			if cid != "jaipur":
				var target: Dictionary = WorldManager.get_city_by_id(cid)
				if not target.is_empty():
					map_canvas.draw_line(to_px.call(jai["world_km"]), to_px.call(target["world_km"]), Color(0.85, 0.45, 0.95, 0.45), 1.5)

	# All 25 Cities
	for city in WorldManager.get_cities():
		var pt: Vector2 = to_px.call(city["world_km"])
		var col := Color(1.0, 0.85, 0.25) if city.get("id") == "jaipur" else Color(0.92, 0.94, 0.98)
		map_canvas.draw_circle(pt, 5.5, col)

func _on_canvas_input(event: InputEvent) -> void:
	if not (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT):
		return
	var click_pos: Vector2 = (event as InputEventMouseButton).position
	var size: Vector2 = map_canvas.get_rect().size

	if _local_jaipur_mode:
		var center := size * 0.5
		var scale: float = minf(size.x, size.y) / 1800.0
		for st in MetroManager.get_jaipur_stations():
			var p: Array = st["pos"]
			var pt: Vector2 = center + Vector2(float(p[0]), float(p[2]) + 400.0) * scale
			if click_pos.distance_to(pt) <= 18.0:
				_selected_item = {"kind": "metro", "data": st}
				var fare: int = MetroManager.get_ticket_fare_inr()
				details_label.text = "[b]Jaipur Metro: %s[/b]\nPink Line Station\nTicket: ₹%d\nFast travel within Jaipur." % [st["name"], fare]
				action_btn.text = "Book Metro (₹%d)" % fare
				action_btn.disabled = false
				return
	else:
		for city in WorldManager.get_cities():
			var km_arr: Array = city["world_km"]
			var pt := Vector2(((float(km_arr[0]) + 600.0) / 2300.0) * size.x, ((float(km_arr[1]) + 350.0) / 2350.0) * size.y)
			if click_pos.distance_to(pt) <= 16.0:
				_selected_item = {"kind": "city", "data": city}
				var metro_str: String = "Yes" if city.get("has_metro", false) else "No"
				var rail_str: String = "Yes" if city.get("has_rail", false) else "No"
				var air_str: String = city.get("airport_code", "None")
				if air_str == "":
					air_str = "None"
				details_label.text = "[b]%s[/b] (%s)\nMetro: %s | Rail: %s | Airport: %s\nStatus: %s" % [
					city["name"], city["state"], metro_str, rail_str, air_str,
					"Active Region" if city.get("unlocked_at_start", false) else "Future Expansion Corridor"
				]
				action_btn.text = "Region Info Only"
				action_btn.disabled = true
				return

func _on_travel_pressed() -> void:
	if _selected_item.get("kind", "") == "metro":
		var st: Dictionary = _selected_item["data"]
		var p: Array = st["pos"]
		var dest := Vector3(float(p[0]), 1.2, float(p[2]))
		var fare: int = MetroManager.get_ticket_fare_inr()
		if GameManager.execute_fast_travel(dest, fare, "Metro: " + st["name"]):
			var ev := InputEventAction.new()
			ev.action = "toggle_map"
			ev.pressed = true
			Input.parse_input_event(ev)
