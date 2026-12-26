extends SceneTree
## Headless verification suite for BHARAT: OPEN WORLD (run with `godot --headless -s res://tests/test_world_and_save.gd`).

func _init() -> void:
	var passed: int = 0
	var failed: int = 0

	# 1. Floating-origin coordinate precision check at 1200 km
	var wc := WorldCoordinate.from_global_meters(1235000.0, 2.0, 480000.0)
	if is_equal_approx(wc.global_x_m(), 1235000.0) and is_equal_approx(wc.global_z_m(), 480000.0):
		passed += 1
	else:
		failed += 1
		push_error("WorldCoordinate precision check failed")

	# 2. World graph has all 25 cities
	var wg_file := FileAccess.open("res://data/world_graph/bharat_world_graph.json", FileAccess.READ)
	var wg: Dictionary = JSON.parse_string(wg_file.get_as_text())
	wg_file.close()
	if wg.get("cities", []).size() == 25:
		passed += 1
	else:
		failed += 1
		push_error("Expected 25 initial cities in world graph")

	print("BHARAT: OPEN WORLD tests complete -> passed=%d failed=%d" % [passed, failed])
	quit(0 if failed == 0 else 1)
