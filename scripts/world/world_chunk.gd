class_name WorldChunk
extends Node3D
## Represents a single 40m x 40m open-world chunk with 3 detail tiers, MultiMesh vegetation, and LOD/HLOD buildings.

enum DetailLevel {
	NEAR,
	MID,
	FAR,
}

const CHUNK_SIZE := 40.0

var coord: Vector2i = Vector2i.ZERO
var detail_level: DetailLevel = DetailLevel.NEAR
var _terrain_near: MeshInstance3D = null
var _terrain_far: MeshInstance3D = null
var _ground_collider: StaticBody3D = null
var _road_strip: MeshInstance3D = null
var _buildings_near_root: Node3D = null
var _hlod_cluster: MeshInstance3D = null
var _veg_multimesh: MultiMeshInstance3D = null
var _base_veg_transforms: Array[Transform3D] = []
var _is_benchmark_anchor: bool = false


func setup(chunk_coord: Vector2i, initial_detail: DetailLevel, vegetation_density: float, benchmark_anchor: bool = false) -> void:
	coord = chunk_coord
	_is_benchmark_anchor = benchmark_anchor
	name = "Chunk_%d_%d" % [coord.x, coord.y]
	position = Vector3(float(coord.x) * CHUNK_SIZE, 0.0, float(coord.y) * CHUNK_SIZE)

	_build_terrain()
	_build_road_if_needed()
	_build_buildings()
	_build_vegetation(vegetation_density)
	set_detail_level(initial_detail)


func _build_terrain() -> void:
	_terrain_near = MeshInstance3D.new()
	_terrain_near.mesh = ProceduralAssets.get_mesh("terrain_near")
	_terrain_near.material_override = ProceduralAssets.get_material("terrain")
	_terrain_near.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_terrain_near)

	_terrain_far = MeshInstance3D.new()
	_terrain_far.mesh = ProceduralAssets.get_mesh("terrain_far")
	_terrain_far.material_override = ProceduralAssets.get_material("terrain")
	_terrain_far.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_terrain_far)

	_ground_collider = StaticBody3D.new()
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(CHUNK_SIZE, 0.5, CHUNK_SIZE)
	shape.shape = box
	shape.position = Vector3(0.0, -0.25, 0.0)
	_ground_collider.add_child(shape)
	add_child(_ground_collider)


func _build_road_if_needed() -> void:
	if coord.x == 0 or (abs(coord.x) % 2 == 0 and abs(coord.y) % 2 == 0):
		_road_strip = MeshInstance3D.new()
		_road_strip.mesh = ProceduralAssets.get_mesh("road_strip")
		_road_strip.material_override = ProceduralAssets.get_material("road")
		_road_strip.position = Vector3(0.0, 0.03, 0.0)
		_road_strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_road_strip)


func _build_buildings() -> void:
	_buildings_near_root = Node3D.new()
	add_child(_buildings_near_root)

	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector3i(coord.x, coord.y, 1337))
	var building_count: int = 3 if _is_benchmark_anchor else rng.randi_range(1, 3)

	var avg_height := 0.0
	for i in range(building_count):
		var side: float = -1.0 if (i % 2 == 0) else 1.0
		var bx: float = side * rng.randf_range(9.0, 15.5)
		var bz: float = rng.randf_range(-14.0, 14.0)
		var bw: float = rng.randf_range(5.0, 7.5)
		var bd: float = rng.randf_range(5.0, 7.5)
		var bh: float = rng.randf_range(5.0, 13.0)
		avg_height += bh

		var building := StaticBody3D.new()
		building.position = Vector3(bx, bh * 0.5, bz)

		var mesh_lod0 := MeshInstance3D.new()
		mesh_lod0.mesh = ProceduralAssets.get_mesh("building_lod0")
		mesh_lod0.scale = Vector3(bw, bh, bd)
		mesh_lod0.material_override = ProceduralAssets.get_material("building_warm" if i % 2 == 0 else "building_cool")
		building.add_child(mesh_lod0)

		var col := CollisionShape3D.new()
		var cshape := BoxShape3D.new()
		cshape.size = Vector3(bw, bh, bd)
		col.shape = cshape
		building.add_child(col)

		_buildings_near_root.add_child(building)

	# Single merged HLOD proxy block for distant chunk rendering (1 draw call).
	_hlod_cluster = MeshInstance3D.new()
	_hlod_cluster.mesh = ProceduralAssets.get_mesh("building_hlod")
	var mean_h: float = maxf(6.0, avg_height / float(maxi(1, building_count)))
	_hlod_cluster.scale = Vector3(14.0, mean_h * 0.85, 18.0)
	_hlod_cluster.position = Vector3(11.0, mean_h * 0.42, 0.0)
	_hlod_cluster.material_override = ProceduralAssets.get_material("building_cool")
	_hlod_cluster.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_hlod_cluster)


func _build_vegetation(density: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(Vector3i(coord.x, coord.y, 9001))
	var max_instances: int = 34 if _is_benchmark_anchor else 24

	_base_veg_transforms.clear()
	for _i in range(max_instances):
		var side: float = -1.0 if rng.randf() < 0.5 else 1.0
		var vx: float = side * rng.randf_range(5.0, 18.5)
		var vz: float = rng.randf_range(-18.5, 18.5)
		var sc: float = rng.randf_range(0.7, 1.35)
		var rot: float = rng.randf_range(0.0, TAU)
		var xf := Transform3D(Basis(Vector3.UP, rot).scaled(Vector3(sc, sc, sc)), Vector3(vx, 1.35 * sc, vz))
		_base_veg_transforms.append(xf)

	_veg_multimesh = MultiMeshInstance3D.new()
	_veg_multimesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_veg_multimesh.material_override = ProceduralAssets.get_material("foliage")

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = ProceduralAssets.get_mesh("tree_canopy")
	_veg_multimesh.multimesh = mm
	add_child(_veg_multimesh)
	apply_vegetation_density(density)


func apply_vegetation_density(density: float) -> void:
	if _veg_multimesh == null or _veg_multimesh.multimesh == null:
		return
	var mm: MultiMesh = _veg_multimesh.multimesh
	var target_count: int = clampi(int(round(float(_base_veg_transforms.size()) * clampf(density, 0.1, 1.0))), 1, _base_veg_transforms.size())
	mm.instance_count = target_count
	for i in range(target_count):
		mm.set_instance_transform(i, _base_veg_transforms[i])


func get_vegetation_instance_count() -> int:
	if _veg_multimesh == null or _veg_multimesh.multimesh == null:
		return 0
	return _veg_multimesh.multimesh.instance_count


func set_detail_level(level: DetailLevel) -> void:
	detail_level = level
	match detail_level:
		DetailLevel.NEAR:
			_terrain_near.visible = true
			_terrain_far.visible = false
			_ground_collider.process_mode = Node.PROCESS_MODE_INHERIT
			_buildings_near_root.visible = true
			_hlod_cluster.visible = false
			_veg_multimesh.visible = true
			_set_building_collisions(true)
		DetailLevel.MID:
			_terrain_near.visible = false
			_terrain_far.visible = true
			_ground_collider.process_mode = Node.PROCESS_MODE_DISABLED
			_buildings_near_root.visible = true
			_hlod_cluster.visible = false
			_veg_multimesh.visible = true
			_set_building_collisions(false)
		DetailLevel.FAR:
			_terrain_near.visible = false
			_terrain_far.visible = true
			_ground_collider.process_mode = Node.PROCESS_MODE_DISABLED
			_buildings_near_root.visible = false
			_hlod_cluster.visible = true
			_veg_multimesh.visible = false
			_set_building_collisions(false)


func _set_building_collisions(enabled: bool) -> void:
	for child in _buildings_near_root.get_children():
		if child is StaticBody3D:
			child.process_mode = Node.PROCESS_MODE_INHERIT if enabled else Node.PROCESS_MODE_DISABLED
