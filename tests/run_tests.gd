extends SceneTree
## Headless verification test suite for all 12 core systems, renderer settings, and benchmark scene.

var _failures: int = 0
var _passed: int = 0


func _init() -> void:
	call_deferred("_run_all")


func _assert_true(cond: bool, label: String) -> void:
	if cond:
		_passed += 1
		print("[PASS] %s" % label)
	else:
		_failures += 1
		push_error("[FAIL] %s" % label)


func _run_all() -> void:
	print("=== Running Low-End Open World Core System Tests ===")

	# 1. Verify Compatibility renderer (no Vulkan / Forward+)
	var renderer_main: String = str(ProjectSettings.get_setting("rendering/renderer/rendering_method"))
	var renderer_mob: String = str(ProjectSettings.get_setting("rendering/renderer/rendering_method.mobile"))
	_assert_true(renderer_main == "gl_compatibility", "Desktop/editor renderer is gl_compatibility")
	_assert_true(renderer_mob == "gl_compatibility", "Mobile renderer is gl_compatibility")

	# 2. Verify all 12 autoload managers exist
	var required_autoloads := [
		"DeviceCapabilityManager",
		"QualityManager",
		"MemoryManager",
		"ResolutionManager",
		"ThermalManager",
		"WorldManager",
		"ChunkManager",
		"LODManager",
		"AssetStreamingManager",
		"NPCManager",
		"TrafficManager",
		"ObjectPoolManager",
	]
	for mgr_name in required_autoloads:
		var node := root.get_node_or_null(mgr_name)
		_assert_true(node != null, "Autoload present: %s" % mgr_name)

	var cap_mgr := root.get_node("DeviceCapabilityManager")
	var qual_mgr := root.get_node("QualityManager")
	var mem_mgr := root.get_node("MemoryManager")
	var res_mgr := root.get_node("ResolutionManager")
	var pool_mgr := root.get_node("ObjectPoolManager")
	var chunk_mgr := root.get_node("ChunkManager")
	var lod_mgr := root.get_node("LODManager")
	var npc_mgr := root.get_node("NPCManager")
	var traffic_mgr := root.get_node("TrafficManager")

	# 3. Verify DeviceCapabilityManager classification for target low-end GPUs
	_assert_true(
		cap_mgr.classify_hardware("Adreno (TM) 505", 4096, 8) == 0,
		"Adreno 505 classifies as ULTRA_LOW"
	)
	_assert_true(
		cap_mgr.classify_hardware("Adreno (TM) 506", 4096, 8) == 1,
		"Adreno 506 classifies as LOW"
	)
	_assert_true(
		cap_mgr.classify_hardware("PowerVR Rogue GE8322", 3072, 8) == 0,
		"Unisoc PowerVR GE8322 classifies as ULTRA_LOW"
	)

	# 4. Verify initial resolution is 540p and scales up to 720p
	res_mgr.apply_target_height(540)
	_assert_true(res_mgr.current_height_p == 540, "Initial resolution height is 540p")
	res_mgr.apply_target_height(720)
	_assert_true(res_mgr.current_height_p == 720, "Resolution scales up to 720p")
	res_mgr.apply_target_height(540)

	# 5. Verify QualityManager hysteresis and cooldown (does not flip every frame)
	qual_mgr.set_profile(2) # BALANCED
	var slow_samples: Array[float] = []
	for _i in range(45):
		slow_samples.append(45.0) # ~22 FPS
	var delta_step: int = qual_mgr.feed_synthetic_window(slow_samples, true)
	_assert_true(delta_step == -1 and qual_mgr.current_profile == 1, "Quality downgrades on sustained slow window")
	var immediate_flip: int = qual_mgr.feed_synthetic_window(slow_samples, false)
	_assert_true(immediate_flip == 0, "Cooldown prevents repeated frame-to-frame quality flips")

	var fast_samples: Array[float] = []
	for _i in range(45):
		fast_samples.append(24.0) # ~41 FPS
	var first_fast: int = qual_mgr.feed_synthetic_window(fast_samples, true)
	_assert_true(first_fast == 0, "Hysteresis requires 2 consecutive fast windows before upgrade")
	var second_fast: int = qual_mgr.feed_synthetic_window(fast_samples, true)
	_assert_true(second_fast == 1 and qual_mgr.current_profile == 2, "Quality upgrades after 2 consecutive fast windows")

	# 6. Verify Ultra Low NPC counts match 2-3 full and 4-6 simplified
	qual_mgr.set_profile(0) # ULTRA_LOW
	var ul_settings: Dictionary = qual_mgr.get_active_settings()
	_assert_true(int(ul_settings["max_full_npcs"]) >= 2 and int(ul_settings["max_full_npcs"]) <= 3, "Ultra Low full NPC cap is 2-3")
	_assert_true(int(ul_settings["max_simplified_npcs"]) >= 4 and int(ul_settings["max_simplified_npcs"]) <= 6, "Ultra Low simplified NPC cap is 4-6")

	# 7. Verify ObjectPoolManager acquire/release reuse
	pool_mgr.register_pool("test_item", func() -> Node:
		return Node3D.new()
	, 2, 4)
	var item_a: Node = pool_mgr.acquire("test_item")
	_assert_true(item_a != null, "ObjectPoolManager acquires node")
	pool_mgr.release("test_item", item_a)
	var item_b: Node = pool_mgr.acquire("test_item")
	_assert_true(item_b == item_a, "ObjectPoolManager reuses released node")
	pool_mgr.release("test_item", item_b)

	# 8. Verify LODManager distance tiers
	_assert_true(lod_mgr.compute_lod_for_distance(10.0) == 0, "LOD0 selected at 10m")
	_assert_true(lod_mgr.compute_lod_for_distance(140.0) == 3, "HLOD selected at 140m")

	# 9. Verify MemoryManager budget report
	var mem_report: Dictionary = mem_mgr.get_report()
	_assert_true(bool(mem_report["within_process_budget"]), "Headless process memory within 750 MB budget")

	# 10. Instantiate Benchmark scene and verify chunks, >=100 vegetation, NPCs, traffic, and report generation
	var bench_packed: PackedScene = load("res://scenes/benchmark/benchmark.tscn")
	_assert_true(bench_packed != null, "Benchmark scene loads cleanly")
	var bench_inst: Node = bench_packed.instantiate()
	root.add_child(bench_inst)
	await process_frame
	await process_frame

	var active_chunks: int = chunk_mgr.get_active_chunk_count()
	var veg_count: int = chunk_mgr.get_total_vegetation_instances()
	_assert_true(active_chunks >= 9 and active_chunks <= 30, "ChunkManager streams bounded chunks (%d active, never entire world)" % active_chunks)
	_assert_true(veg_count >= 100, "Benchmark scene has >= 100 MultiMesh vegetation instances (%d)" % veg_count)
	_assert_true(npc_mgr.get_counts()["total_active"] >= 6, "NPCManager spawned tiered NPCs")
	_assert_true(traffic_mgr.get_active_vehicle_count() >= 1, "TrafficManager spawned pooled traffic")

	# Test chunk unloading when focus moves far away
	chunk_mgr.update_focus(Vector3(400.0, 0.0, 400.0))
	_assert_true(chunk_mgr.total_chunks_unloaded > 0, "ChunkManager unloads distant chunks automatically")

	# Test Benchmark report structure
	var report: Dictionary = bench_inst.build_report()
	_assert_true(report.has("frame_time_distribution_ms") and report.has("memory") and report.has("thermal"), "Benchmark report contains required metrics")

	print("=== Test Summary: %d passed, %d failed ===" % [_passed, _failures])
	quit(1 if _failures > 0 else 0)
