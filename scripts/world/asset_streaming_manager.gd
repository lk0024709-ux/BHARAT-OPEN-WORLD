extends Node
## Manages threaded async resource loading and frame-budgeted instantiation with LRU trimming.

signal asset_loaded(path: String, resource: Resource)

const MAX_IN_FLIGHT := 3
const MAX_CACHE_ENTRIES := 48

var _pending_queue: Array[String] = []
var _in_flight: Dictionary = {}
var _cache: Dictionary = {}
var _lru_order: Array[String] = []
var _callbacks: Dictionary = {}
var active_load_count: int = 0
var total_loads_completed: int = 0


func _ready() -> void:
	MemoryManager.memory_pressure.connect(_on_memory_pressure)


func _process(_delta: float) -> void:
	_start_queued_requests()
	_poll_in_flight()


func request_asset(path: String, callback: Callable = Callable()) -> void:
	if _cache.has(path):
		_touch_lru(path)
		if callback.is_valid():
			callback.call(_cache[path])
		asset_loaded.emit(path, _cache[path])
		return

	if callback.is_valid():
		if not _callbacks.has(path):
			_callbacks[path] = []
		_callbacks[path].append(callback)

	if _in_flight.has(path) or path in _pending_queue:
		return
	_pending_queue.append(path)


func _start_queued_requests() -> void:
	while _in_flight.size() < MAX_IN_FLIGHT and _pending_queue.size() > 0:
		var path: String = _pending_queue.pop_front()
		if not ResourceLoader.exists(path):
			_dispatch_callbacks(path, null)
			continue
		var err: Error = ResourceLoader.load_threaded_request(path, "", true)
		if err == OK:
			_in_flight[path] = true
		else:
			_dispatch_callbacks(path, null)
	active_load_count = _in_flight.size()


func _poll_in_flight() -> void:
	var finished: Array[String] = []
	for path in _in_flight.keys():
		var status: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(path)
		if status == ResourceLoader.THREAD_LOAD_LOADED:
			var res: Resource = ResourceLoader.load_threaded_get(path)
			_store_cache(path, res)
			_dispatch_callbacks(path, res)
			asset_loaded.emit(path, res)
			total_loads_completed += 1
			finished.append(path)
		elif status == ResourceLoader.THREAD_LOAD_FAILED or status == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
			_dispatch_callbacks(path, null)
			finished.append(path)
	for path in finished:
		_in_flight.erase(path)
	active_load_count = _in_flight.size()


func _dispatch_callbacks(path: String, res: Resource) -> void:
	if not _callbacks.has(path):
		return
	var list: Array = _callbacks[path]
	_callbacks.erase(path)
	for cb in list:
		if cb is Callable and (cb as Callable).is_valid():
			(cb as Callable).call(res)


func _store_cache(path: String, res: Resource) -> void:
	if res == null:
		return
	_cache[path] = res
	_touch_lru(path)
	while _lru_order.size() > MAX_CACHE_ENTRIES:
		var oldest: String = _lru_order.pop_front()
		_cache.erase(oldest)


func _touch_lru(path: String) -> void:
	_lru_order.erase(path)
	_lru_order.append(path)


func trim_cache(retain_fraction: float = 0.5) -> int:
	var target: int = int(floor(float(_lru_order.size()) * clampf(retain_fraction, 0.0, 1.0)))
	var removed := 0
	while _lru_order.size() > target:
		var oldest: String = _lru_order.pop_front()
		_cache.erase(oldest)
		removed += 1
	return removed


func _on_memory_pressure(level: int) -> void:
	if level >= MemoryManager.PressureLevel.HIGH:
		trim_cache(0.25)
	elif level == MemoryManager.PressureLevel.MODERATE:
		trim_cache(0.6)
