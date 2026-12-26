extends Node
## StreamingManager: Predictive threaded chunk streaming for Android Mobile renderer.
## Uses ResourceLoader.load_threaded_request() for authored scenes and spreads
## chunk instantiation across frames so driving at 120 km/h stays smooth.

signal chunk_loaded(chunk_id: String)
signal chunk_unloaded(chunk_id: String)

var _streaming_root: Node3D = null
var _loaded_chunks: Dictionary = {}        # chunk_id -> {node, meta}
var _pending_threaded: Dictionary = {}     # chunk_id -> {path, meta}
var _instantiation_queue: Array[Dictionary] = []

var _last_player_global_pos: Vector3 = Vector3.ZERO
var _player_velocity_mps: Vector3 = Vector3.ZERO

func _ready() -> void:
	if WorldManager.origin_rebased.is_connected(_on_origin_rebased) == false:
		WorldManager.origin_rebased.connect(_on_origin_rebased)

func set_streaming_root(root_node: Node3D) -> void:
	_streaming_root = root_node

func update_streaming(player_local_pos: Vector3, player_vel_mps: Vector3, _delta: float) -> void:
	if _streaming_root == null:
		return

	_player_velocity_mps = player_vel_mps
	var player_global: Vector3 = WorldManager.local_to_global(player_local_pos)
	_last_player_global_pos = player_global

	WorldManager.check_floating_origin_rebase(player_local_pos)
	WorldManager.check_location_discovery(player_global)

	# Predictive look-ahead: 600-1000m along movement direction at highway speeds
	var speed_mps: float = player_vel_mps.length()
	var prefetch_dist: float = lerpf(
		SettingsManager.forward_prefetch_min_m,
		SettingsManager.forward_prefetch_max_m,
		clampf(speed_mps / 35.0, 0.0, 1.0)
	)
	var forward_dir: Vector3 = player_vel_mps.normalized() if speed_mps > 2.0 else Vector3.FORWARD
	var predicted_global: Vector3 = player_global + forward_dir * (prefetch_dist * 0.45)

	var desired_ids: Dictionary = {}
	for chunk_meta in WorldManager.chunk_manifest:
		var cid: String = chunk_meta.get("id", "")
		var c_arr: Array = chunk_meta.get("bounds_center", [0.0, 0.0, 0.0])
		var center := Vector3(float(c_arr[0]), float(c_arr[1]), float(c_arr[2]))
		var size_arr: Array = chunk_meta.get("size", [128.0, 128.0])
		var half_diag: float = Vector2(float(size_arr[0]), float(size_arr[1])).length() * 0.5

		var dist_now: float = center.distance_to(player_global)
		var dist_pred: float = center.distance_to(predicted_global)
		var load_radius: float = prefetch_dist + half_diag

		if dist_now <= load_radius or dist_pred <= load_radius * 0.85:
			desired_ids[cid] = true
			if not _loaded_chunks.has(cid) and not _pending_threaded.has(cid) and not _is_queued(cid):
				_request_chunk_load(chunk_meta)

	# Unload far chunks safely (save state before unloading)
	var to_unload: Array[String] = []
	for cid in _loaded_chunks.keys():
		if not desired_ids.has(cid):
			var meta: Dictionary = _loaded_chunks[cid]["meta"]
			var c_arr: Array = meta.get("bounds_center", [0.0, 0.0, 0.0])
			var center := Vector3(float(c_arr[0]), float(c_arr[1]), float(c_arr[2]))
			if center.distance_to(player_global) > SettingsManager.forward_prefetch_max_m + 350.0:
				to_unload.append(cid)

	for cid in to_unload:
		_unload_chunk(cid)

	_poll_threaded_loads()
	_process_instantiation_budget()

func force_load_around_position(global_pos: Vector3) -> void:
	for chunk_meta in WorldManager.chunk_manifest:
		var cid: String = chunk_meta.get("id", "")
		var c_arr: Array = chunk_meta.get("bounds_center", [0.0, 0.0, 0.0])
		var center := Vector3(float(c_arr[0]), float(c_arr[1]), float(c_arr[2]))
		if center.distance_to(global_pos) <= 450.0 and not _loaded_chunks.has(cid):
			var node: Node3D = _instantiate_chunk_sync(chunk_meta)
			if node != null:
				_mount_chunk(cid, node, chunk_meta)

func get_active_traffic_lanes_local() -> Array[Dictionary]:
	var lanes: Array[Dictionary] = []
	for cid in _loaded_chunks.keys():
		var meta: Dictionary = _loaded_chunks[cid]["meta"]
		for lane in meta.get("traffic_lanes", []):
			var f_arr: Array = lane.get("from", [0.0, 0.0, 0.0])
			var t_arr: Array = lane.get("to", [0.0, 0.0, 0.0])
			lanes.append({
				"from": WorldManager.global_to_local(Vector3(float(f_arr[0]), float(f_arr[1]), float(f_arr[2]))),
				"to": WorldManager.global_to_local(Vector3(float(t_arr[0]), float(t_arr[1]), float(t_arr[2])))
			})
	return lanes

func get_loaded_chunk_count() -> int:
	return _loaded_chunks.size()

func _request_chunk_load(chunk_meta: Dictionary) -> void:
	var cid: String = chunk_meta.get("id", "")
	if chunk_meta.get("procedural_builder", false):
		_instantiation_queue.append({"id": cid, "meta": chunk_meta, "packed": null})
		return

	var scene_path: String = chunk_meta.get("scene_path", "")
	if scene_path == "" or not ResourceLoader.exists(scene_path):
		_instantiation_queue.append({"id": cid, "meta": chunk_meta, "packed": null})
		return

	var err: Error = ResourceLoader.load_threaded_request(scene_path)
	if err == OK:
		_pending_threaded[cid] = {"path": scene_path, "meta": chunk_meta}
	else:
		_instantiation_queue.append({"id": cid, "meta": chunk_meta, "packed": null})

func _poll_threaded_loads() -> void:
	var done_ids: Array[String] = []
	for cid in _pending_threaded.keys():
		var entry: Dictionary = _pending_threaded[cid]
		var path: String = entry["path"]
		var status: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(path)
		if status == ResourceLoader.THREAD_LOAD_LOADED:
			var res: Resource = ResourceLoader.load_threaded_get(path)
			_instantiation_queue.append({"id": cid, "meta": entry["meta"], "packed": res})
			done_ids.append(cid)
		elif status == ResourceLoader.THREAD_LOAD_FAILED or status == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			_instantiation_queue.append({"id": cid, "meta": entry["meta"], "packed": null})
			done_ids.append(cid)
	for cid in done_ids:
		_pending_threaded.erase(cid)

func _process_instantiation_budget() -> void:
	# Spread instantiation across frames: at most 1 chunk mounted per frame
	if _instantiation_queue.is_empty() or _streaming_root == null:
		return
	var item: Dictionary = _instantiation_queue.pop_front()
	var cid: String = item["id"]
	if _loaded_chunks.has(cid):
		return
	var node: Node3D = null
	var packed: Resource = item["packed"]
	if packed is PackedScene:
		node = (packed as PackedScene).instantiate() as Node3D
	else:
		node = JaipurChunkBuilder.build_chunk(item["meta"])
	if node != null:
		_mount_chunk(cid, node, item["meta"])

func _instantiate_chunk_sync(chunk_meta: Dictionary) -> Node3D:
	if not chunk_meta.get("procedural_builder", false):
		var path: String = chunk_meta.get("scene_path", "")
		if path != "" and ResourceLoader.exists(path):
			var packed := ResourceLoader.load(path) as PackedScene
			if packed != null:
				return packed.instantiate() as Node3D
	return JaipurChunkBuilder.build_chunk(chunk_meta)

func _mount_chunk(cid: String, node: Node3D, meta: Dictionary) -> void:
	var c_arr: Array = meta.get("bounds_center", [0.0, 0.0, 0.0])
	var global_center := Vector3(float(c_arr[0]), float(c_arr[1]), float(c_arr[2]))
	node.position = WorldManager.global_to_local(global_center)
	_streaming_root.add_child(node)
	_loaded_chunks[cid] = {"node": node, "meta": meta}
	chunk_loaded.emit(cid)

func _unload_chunk(cid: String) -> void:
	if not _loaded_chunks.has(cid):
		return
	SaveManager.save_chunk_state(cid, {"last_unloaded_unix": Time.get_unix_time_from_system()})
	var node: Node3D = _loaded_chunks[cid]["node"]
	if is_instance_valid(node):
		node.queue_free()
	_loaded_chunks.erase(cid)
	chunk_unloaded.emit(cid)

func _on_origin_rebased(shift_delta: Vector3) -> void:
	for cid in _loaded_chunks.keys():
		var node: Node3D = _loaded_chunks[cid]["node"]
		if is_instance_valid(node):
			node.position += shift_delta

func _is_queued(cid: String) -> bool:
	for item in _instantiation_queue:
		if item["id"] == cid:
			return true
	return false
