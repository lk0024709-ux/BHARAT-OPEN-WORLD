extends Node
## WorldManager: Loads the Bharat world graph, Jaipur region & floating-origin state.

signal origin_rebased(shift_delta: Vector3)
signal location_discovered(location_id: String, display_name: String)
signal region_changed(region_id: String)

const WORLD_GRAPH_PATH: String = "res://data/world_graph/bharat_world_graph.json"
const JAIPUR_REGION_PATH: String = "res://data/regions/jaipur_region.json"
const JAIPUR_CHUNKS_PATH: String = "res://data/chunks/jaipur_chunks.json"

var world_graph: Dictionary = {}
var current_region_id: String = "jaipur"
var region_data: Dictionary = {}
var chunk_manifest: Array[Dictionary] = []
var discovered_locations: Dictionary = {}

# Floating origin sector in global coordinates (sector * 2048m)
var origin_sector: Vector2i = Vector2i.ZERO

func _ready() -> void:
	_load_world_graph()
	load_region("jaipur")

func _load_world_graph() -> void:
	world_graph = _load_json(WORLD_GRAPH_PATH)

func load_region(region_id: String) -> void:
	current_region_id = region_id
	if region_id == "jaipur":
		region_data = _load_json(JAIPUR_REGION_PATH)
		var chunks_doc: Dictionary = _load_json(JAIPUR_CHUNKS_PATH)
		chunk_manifest.clear()
		for item in chunks_doc.get("chunks", []):
			if typeof(item) == TYPE_DICTIONARY:
				chunk_manifest.append(item)
		for loc in region_data.get("locations", []):
			if loc.get("discovered", false):
				discovered_locations[loc.get("id", "")] = true
	region_changed.emit(region_id)

func get_cities() -> Array:
	return world_graph.get("cities", [])

func get_corridors() -> Array:
	return world_graph.get("corridors", [])

func get_city_by_id(city_id: String) -> Dictionary:
	for city in get_cities():
		if city.get("id", "") == city_id:
			return city
	return {}

func get_region_locations() -> Array:
	return region_data.get("locations", [])

func get_districts() -> Array:
	return region_data.get("districts", [])

func get_district_at_global_pos(global_pos: Vector3) -> String:
	var best_name: String = "Jaipur Region"
	var best_dist: float = INF
	for d in get_districts():
		var c: Array = d.get("center", [0.0, 0.0])
		var dist: float = Vector2(global_pos.x, global_pos.z).distance_to(Vector2(float(c[0]), float(c[1])))
		if dist < best_dist:
			best_dist = dist
			best_name = d.get("name", best_name)
	return best_name

func global_to_local(global_pos: Vector3) -> Vector3:
	return Vector3(
		global_pos.x - float(origin_sector.x) * WorldCoordinate.SECTOR_SIZE_M,
		global_pos.y,
		global_pos.z - float(origin_sector.y) * WorldCoordinate.SECTOR_SIZE_M
	)

func local_to_global(local_pos: Vector3) -> Vector3:
	return Vector3(
		local_pos.x + float(origin_sector.x) * WorldCoordinate.SECTOR_SIZE_M,
		local_pos.y,
		local_pos.z + float(origin_sector.y) * WorldCoordinate.SECTOR_SIZE_M
	)

func check_floating_origin_rebase(player_local_pos: Vector3) -> void:
	var threshold: float = WorldCoordinate.SECTOR_SIZE_M
	if absf(player_local_pos.x) < threshold and absf(player_local_pos.z) < threshold:
		return
	var shift_x: int = int(floor(player_local_pos.x / threshold))
	var shift_z: int = int(floor(player_local_pos.z / threshold))
	if shift_x == 0 and shift_z == 0:
		return
	origin_sector.x += shift_x
	origin_sector.y += shift_z
	var delta := Vector3(-float(shift_x) * threshold, 0.0, -float(shift_z) * threshold)
	origin_rebased.emit(delta)

func check_location_discovery(global_pos: Vector3) -> void:
	for loc in get_region_locations():
		var loc_id: String = loc.get("id", "")
		if discovered_locations.get(loc_id, false):
			continue
		var p: Array = loc.get("pos", [0.0, 0.0, 0.0])
		var loc_vec := Vector3(float(p[0]), float(p[1]), float(p[2]))
		if global_pos.distance_to(loc_vec) <= 35.0:
			discovered_locations[loc_id] = true
			location_discovered.emit(loc_id, loc.get("name", loc_id))

func _load_json(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		push_warning("WorldManager missing JSON: " + path)
		return {}
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return {}
	var parsed: Variant = JSON.parse_string(file.get_as_text())
	file.close()
	return parsed if typeof(parsed) == TYPE_DICTIONARY else {}
