extends Node
## MetroManager: Jaipur & Metro-city local rail booking & unlock state (Phase 3 ready).

const JAIPUR_METRO_PATH: String = "res://data/metro/jaipur_metro.json"

var unlocked_cities: Array[String] = ["jaipur"]
var metro_data: Dictionary = {}

func _ready() -> void:
	if FileAccess.file_exists(JAIPUR_METRO_PATH):
		var f := FileAccess.open(JAIPUR_METRO_PATH, FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			f.close()
			if typeof(parsed) == TYPE_DICTIONARY:
				metro_data = parsed

func get_jaipur_stations() -> Array:
	var lines: Array = metro_data.get("lines", [])
	if lines.is_empty():
		return []
	return lines[0].get("stations", [])

func get_ticket_fare_inr() -> int:
	var lines: Array = metro_data.get("lines", [])
	if lines.is_empty():
		return 20
	return int(lines[0].get("fare_inr", 20))
