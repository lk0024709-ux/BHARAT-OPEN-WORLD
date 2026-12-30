extends Node
## Streams 40m world chunks asynchronously/budgeted around focus position and unloads distant chunks.

signal chunk_loaded(coord: Vector2i)
signal chunk_unloaded(coord: Vector2i)

const MAX_CHUNKS_SPAWNED_PER_FRAME := 1
const MAX_CHUNK_BUILD_BUDGET_MS := 6.0

var _chunks: Dictionary = {}
var _load_queue: Array[Vector2i] = []
var _world_root: Node3D = null
var _focus_chunk: Vector2i = Vector2i(99999, 99999)
var _load_radius: int = 2
var _unload_radius: int = 3
var _veg_density: float = 0.6
var _benchmark_lock_density: bool = false
var last_load_spike_ms: float = 0.0
var total_chunks_loaded: int = 0
var total_chunks_unloaded: int = 0


func _ready() -> void:
	QualityManager.profile_changed.connect(_on_profile_changed)
	MemoryManager.memory_pressure.connect(_on_memory_pressure)
	_apply_profile_settings(QualityManager.get_active_settings())


func attach_world_root(root_node: Node3D) -> void:
	_world_root = root_node
	clear_all_chunks()


func clear_all_chunks() -> void:
	for coord in _chunks.keys():
		var chunk: WorldChunk = _chunks[coord]
		if is_instance_valid(chunk):
			chunk.queue_free()
	_chunks.clear()
	_load_queue.clear()
	_focus_chunk = Vector2i(99999, 99999)


func world_to_chunk(pos: Vector3) -> Vector2i:
	return Vector2i(
		int(floor((pos.x + WorldChunk.CHUNK_SIZE * 0.5) / WorldChunk.CHUNK_SIZE)),
		int(floor((pos.z + WorldChunk.CHUNK_SIZE * 0.5) / WorldChunk.CHUNK_SIZE))
	)


func update_focus(world_pos: Vector3) -> void:
	if _world_root == null:
		return
	var next_chunk: Vector2i = world_to_chunk(world_pos)
	if next_chunk != _focus_chunk:
		_focus_chunk = next_chunk
		_refresh_streaming_targets()
		_update_existing_chunk_details()

	_process_load_queue()


func force_load_ring(center_pos: Vector3, radius: int = 1) -> void:
	if _world_root == null:
		return
	_focus_chunk = world_to_chunk(center_pos)
	for dz in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			var c := Vector2i(_focus_chunk.x + dx, _focus_chunk.y + dz)
			if not _chunks.has(c):
				_spawn_chunk(c)
	_update_existing_chunk_details()


func _refresh_streaming_targets() -> void:
	for dz in range(-_load_radius, _load_radius + 1):
		for dx in range(-_load_radius, _load_radius + 1):
			var c := Vector2i(_focus_chunk.x + dx, _focus_chunk.y + dz)
			if not _chunks.has(c) and not (c in _load_queue):
				_load_queue.append(c)

	# Sort closest chunks first.
	_load_queue.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		return a.distance_squared_to(_focus_chunk) < b.distance_squared_to(_focus_chunk)
	)

	var to_unload: Array[Vector2i] = []
	for c in _chunks.keys():
		var dist: int = maxi(absi(c.x - _focus_chunk.x), absi(c.y - _focus_chunk.y))
		if dist > _unload_radius:
			to_unload.append(c)
	for c in to_unload:
		_unload_chunk(c)


func _process_load_queue() -> void:
	if _load_queue.is_empty():
		return
	var start_us: int = Time.get_ticks_usec()
	var spawned := 0
	while not _load_queue.is_empty() and spawned < MAX_CHUNKS_SPAWNED_PER_FRAME:
		var coord: Vector2i = _load_queue.pop_front()
		if not _chunks.has(coord):
			_spawn_chunk(coord)
			spawned += 1
		var elapsed_ms: float = float(Time.get_ticks_usec() - start_us) / 1000.0
		if elapsed_ms > MAX_CHUNK_BUILD_BUDGET_MS:
			break
	var total_ms: float = float(Time.get_ticks_usec() - start_us) / 1000.0
	if total_ms > last_load_spike_ms:
		last_load_spike_ms = total_ms


func _spawn_chunk(coord: Vector2i) -> void:
	var chunk := WorldChunk.new()
	var dist: int = maxi(absi(coord.x - _focus_chunk.x), absi(coord.y - _focus_chunk.y))
	var detail := _detail_for_distance(dist)
	var is_anchor := (absi(coord.x) <= 1 and absi(coord.y) <= 1)
	var density: float = 1.0 if _benchmark_lock_density else _veg_density
	chunk.setup(coord, detail, density, is_anchor)
	_world_root.add_child(chunk)
	_chunks[coord] = chunk
	total_chunks_loaded += 1
	chunk_loaded.emit(coord)


func _unload_chunk(coord: Vector2i) -> void:
	if not _chunks.has(coord):
		return
	var chunk: WorldChunk = _chunks[coord]
	_chunks.erase(coord)
	if is_instance_valid(chunk):
		chunk.queue_free()
	total_chunks_unloaded += 1
	chunk_unloaded.emit(coord)


func _update_existing_chunk_details() -> void:
	for c in _chunks.keys():
		var chunk: WorldChunk = _chunks[c]
		if not is_instance_valid(chunk):
			continue
		var dist: int = maxi(absi(c.x - _focus_chunk.x), absi(c.y - _focus_chunk.y))
		chunk.set_detail_level(_detail_for_distance(dist))


func _detail_for_distance(chunk_dist: int) -> WorldChunk.DetailLevel:
	if chunk_dist <= 1:
		return WorldChunk.DetailLevel.NEAR
	if chunk_dist == 2:
		return WorldChunk.DetailLevel.MID
	return WorldChunk.DetailLevel.FAR


func set_benchmark_vegetation_lock(locked: bool) -> void:
	_benchmark_lock_density = locked
	for c in _chunks.keys():
		var chunk: WorldChunk = _chunks[c]
		if is_instance_valid(chunk):
			chunk.apply_vegetation_density(1.0 if locked else _veg_density)


func get_active_chunk_count() -> int:
	return _chunks.size()


func get_total_vegetation_instances() -> int:
	var total := 0
	for c in _chunks.keys():
		var chunk: WorldChunk = _chunks[c]
		if is_instance_valid(chunk):
			total += chunk.get_vegetation_instance_count()
	return total


func _apply_profile_settings(data: Dictionary) -> void:
	_load_radius = int(data.get("chunk_load_radius", 2))
	_unload_radius = int(data.get("chunk_unload_radius", 3))
	_veg_density = float(data.get("vegetation_density", 0.6))
	if not _benchmark_lock_density:
		for c in _chunks.keys():
			var chunk: WorldChunk = _chunks[c]
			if is_instance_valid(chunk):
				chunk.apply_vegetation_density(_veg_density)
	_refresh_streaming_targets()


func _on_profile_changed(_id: int, data: Dictionary) -> void:
	_apply_profile_settings(data)


func _on_memory_pressure(level: int) -> void:
	if level >= MemoryManager.PressureLevel.HIGH:
		_unload_radius = maxi(2, _load_radius)
		_refresh_streaming_targets()
