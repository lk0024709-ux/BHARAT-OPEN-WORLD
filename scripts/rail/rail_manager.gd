extends Node
## RailManager: Intercity Express Rail schedule & route data (Phase 6 ready).

const RAIL_PATH: String = "res://data/rail/express_rail.json"

var unlocked_routes: Array[String] = []
var rail_data: Dictionary = {}

func _ready() -> void:
	if FileAccess.file_exists(RAIL_PATH):
		var f := FileAccess.open(RAIL_PATH, FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			f.close()
			if typeof(parsed) == TYPE_DICTIONARY:
				rail_data = parsed

func get_routes_from_city(city_id: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for r in rail_data.get("routes", []):
		if r.get("from", "") == city_id or r.get("to", "") == city_id:
			out.append(r)
	return out
