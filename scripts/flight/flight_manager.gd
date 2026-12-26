extends Node
## FlightManager: Bharat Airways commercial flight quotes & airport lookup (Phase 6 ready).

const FLIGHT_PATH: String = "res://data/flight/bharat_airways.json"

var unlocked_airports: Array[String] = []
var flight_data: Dictionary = {}

func _ready() -> void:
	if FileAccess.file_exists(FLIGHT_PATH):
		var f := FileAccess.open(FLIGHT_PATH, FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			f.close()
			if typeof(parsed) == TYPE_DICTIONARY:
				flight_data = parsed

func get_airports() -> Array:
	return flight_data.get("airports", [])

func quote_ticket_inr(from_code: String, to_code: String, business_class: bool = false) -> int:
	if from_code == "" or to_code == "" or from_code == to_code:
		return -1
	var base: int = int(flight_data.get("base_fare_economy_inr", 4500))
	if (from_code == "JAI" and to_code == "BOM") or (from_code == "BOM" and to_code == "JAI"):
		base = 5000
	if business_class:
		return int(round(float(base) * float(flight_data.get("business_multiplier", 1.85))))
	return base
