extends Node
## Reusable object pooling for bullets, particles, vehicles, NPCs, and chunk props.

var _pools: Dictionary = {}
var _factories: Dictionary = {}
var _max_sizes: Dictionary = {}
var _pool_container: Node = null


func _ready() -> void:
	_pool_container = Node.new()
	_pool_container.name = "InactivePools"
	add_child(_pool_container)
	MemoryManager.memory_pressure.connect(_on_memory_pressure)


func register_pool(pool_key: String, factory: Callable, initial_count: int = 0, max_size: int = 32) -> void:
	if not _pools.has(pool_key):
		_pools[pool_key] = []
	_factories[pool_key] = factory
	_max_sizes[pool_key] = maxi(1, max_size)

	var pool: Array = _pools[pool_key]
	while pool.size() < initial_count and pool.size() < _max_sizes[pool_key]:
		var obj: Node = factory.call()
		if obj == null:
			break
		_deactivate_node(obj)
		pool.append(obj)


func acquire(pool_key: String) -> Node:
	if not _pools.has(pool_key):
		return null
	var pool: Array = _pools[pool_key]
	var obj: Node = null
	while pool.size() > 0:
		var candidate = pool.pop_back()
		if is_instance_valid(candidate):
			obj = candidate
			break
	if obj == null and _factories.has(pool_key):
		obj = _factories[pool_key].call()
	if obj != null:
		if obj.get_parent() == _pool_container:
			_pool_container.remove_child(obj)
		_activate_node(obj)
	return obj


func release(pool_key: String, obj: Node) -> void:
	if obj == null or not is_instance_valid(obj):
		return
	if not _pools.has(pool_key):
		obj.queue_free()
		return
	var pool: Array = _pools[pool_key]
	var cap: int = int(_max_sizes.get(pool_key, 32))
	if pool.size() >= cap:
		obj.queue_free()
		return
	_deactivate_node(obj)
	pool.append(obj)


func trim_pools(retain_ratio: float = 0.5) -> int:
	var freed_count := 0
	for pool_key in _pools.keys():
		var pool: Array = _pools[pool_key]
		var target_size: int = int(floor(float(pool.size()) * clampf(retain_ratio, 0.0, 1.0)))
		while pool.size() > target_size:
			var obj = pool.pop_back()
			if is_instance_valid(obj):
				obj.queue_free()
			freed_count += 1
	return freed_count


func get_pool_stats() -> Dictionary:
	var counts := {}
	for key in _pools.keys():
		counts[key] = _pools[key].size()
	return counts


func _activate_node(obj: Node) -> void:
	obj.set_process(true)
	obj.set_physics_process(true)
	if obj is Node3D:
		(obj as Node3D).visible = true
	if obj.has_method("on_pool_acquire"):
		obj.call("on_pool_acquire")


func _deactivate_node(obj: Node) -> void:
	if obj.has_method("on_pool_release"):
		obj.call("on_pool_release")
	obj.set_process(false)
	obj.set_physics_process(false)
	if obj is Node3D:
		(obj as Node3D).visible = false
	if obj.get_parent() != _pool_container:
		if obj.get_parent() != null:
			obj.get_parent().remove_child(obj)
		_pool_container.add_child(obj)


func _on_memory_pressure(level: int) -> void:
	if level >= MemoryManager.PressureLevel.HIGH:
		trim_pools(0.25)
	elif level == MemoryManager.PressureLevel.MODERATE:
		trim_pools(0.6)
