class_name ProceduralAssets
extends RefCounted
## Generates lightweight open-source procedural meshes and mipmapped PBR textures without external tools.

static var _material_cache: Dictionary = {}
static var _mesh_cache: Dictionary = {}
static var _current_tex_size: int = 256


static func configure_texture_resolution(tex_size: int) -> void:
	var clamped: int = 256 if tex_size <= 256 else 512
	if clamped != _current_tex_size:
		_current_tex_size = clamped
		_material_cache.clear()


static func clear_caches() -> void:
	_material_cache.clear()
	_mesh_cache.clear()


static func get_material(mat_id: String) -> StandardMaterial3D:
	var key := "%s_%d" % [mat_id, _current_tex_size]
	if _material_cache.has(key):
		return _material_cache[key]

	var mat := StandardMaterial3D.new()
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL
	mat.diffuse_mode = BaseMaterial3D.DIFFUSE_BURLEY
	mat.specular_mode = BaseMaterial3D.SPECULAR_SCHLICK_GGX

	match mat_id:
		"terrain":
			mat.albedo_texture = _make_checker_noise_texture(Color(0.36, 0.48, 0.27), Color(0.42, 0.44, 0.29), 16)
			mat.roughness = 0.92
			mat.metallic = 0.0
			mat.uv1_scale = Vector3(6.0, 6.0, 1.0)
		"road":
			mat.albedo_texture = _make_checker_noise_texture(Color(0.18, 0.19, 0.21), Color(0.22, 0.23, 0.25), 32)
			mat.roughness = 0.85
			mat.metallic = 0.0
			mat.uv1_scale = Vector3(2.0, 8.0, 1.0)
		"building_warm":
			mat.albedo_texture = _make_facade_texture(Color(0.79, 0.65, 0.52), Color(0.25, 0.30, 0.36))
			mat.roughness = 0.78
			mat.metallic = 0.05
		"building_cool":
			mat.albedo_texture = _make_facade_texture(Color(0.66, 0.71, 0.76), Color(0.20, 0.26, 0.34))
			mat.roughness = 0.74
			mat.metallic = 0.08
		"foliage":
			mat.albedo_texture = _make_checker_noise_texture(Color(0.21, 0.45, 0.20), Color(0.28, 0.53, 0.24), 12)
			mat.roughness = 0.88
			mat.metallic = 0.0
		"trunk":
			mat.albedo_color = Color(0.34, 0.24, 0.16)
			mat.roughness = 0.92
		"vehicle_hero":
			mat.albedo_color = Color(0.84, 0.24, 0.16)
			mat.roughness = 0.35
			mat.metallic = 0.45
		"vehicle_traffic":
			mat.albedo_color = Color(0.20, 0.47, 0.72)
			mat.roughness = 0.40
			mat.metallic = 0.35
		"player":
			mat.albedo_color = Color(0.16, 0.52, 0.78)
			mat.roughness = 0.65
		"npc_full":
			mat.albedo_color = Color(0.86, 0.62, 0.22)
			mat.roughness = 0.72
		"npc_simple":
			mat.albedo_color = Color(0.58, 0.58, 0.64)
			mat.roughness = 0.78
		"bullet":
			mat.albedo_color = Color(1.0, 0.85, 0.25)
			mat.roughness = 0.3
			mat.emission_enabled = true
			mat.emission = Color(1.0, 0.7, 0.1)
			mat.emission_energy_multiplier = 1.2
		_:
			mat.albedo_color = Color(0.75, 0.75, 0.75)
			mat.roughness = 0.8

	_material_cache[key] = mat
	return mat


static func get_mesh(mesh_id: String) -> Mesh:
	if _mesh_cache.has(mesh_id):
		return _mesh_cache[mesh_id]

	var mesh: Mesh
	match mesh_id:
		"terrain_near":
			var p := PlaneMesh.new()
			p.size = Vector2(40.0, 40.0)
			p.subdivide_width = 4
			p.subdivide_depth = 4
			mesh = p
		"terrain_far":
			var p := PlaneMesh.new()
			p.size = Vector2(40.0, 40.0)
			p.subdivide_width = 1
			p.subdivide_depth = 1
			mesh = p
		"road_strip":
			var p := PlaneMesh.new()
			p.size = Vector2(7.0, 40.0)
			p.subdivide_width = 1
			p.subdivide_depth = 1
			mesh = p
		"building_lod0":
			var b := BoxMesh.new()
			b.size = Vector3(1.0, 1.0, 1.0)
			mesh = b
		"building_lod1":
			var b := BoxMesh.new()
			b.size = Vector3(1.0, 1.0, 1.0)
			mesh = b
		"building_hlod":
			var b := BoxMesh.new()
			b.size = Vector3(1.0, 1.0, 1.0)
			mesh = b
		"tree_canopy":
			var c := CylinderMesh.new()
			c.top_radius = 0.3
			c.bottom_radius = 1.35
			c.height = 2.8
			c.radial_segments = 6
			c.rings = 1
			mesh = c
		"shrub_low":
			var s := SphereMesh.new()
			s.radius = 0.75
			s.height = 1.1
			s.radial_segments = 6
			s.rings = 3
			mesh = s
		"character_body":
			var cap := CapsuleMesh.new()
			cap.radius = 0.32
			cap.height = 1.7
			cap.radial_segments = 8
			cap.rings = 2
			mesh = cap
		"vehicle_body":
			var vb := BoxMesh.new()
			vb.size = Vector3(1.9, 1.15, 4.1)
			mesh = vb
		"bullet_sphere":
			var bs := SphereMesh.new()
			bs.radius = 0.12
			bs.height = 0.24
			bs.radial_segments = 6
			bs.rings = 2
			mesh = bs
		_:
			var fallback := BoxMesh.new()
			mesh = fallback

	_mesh_cache[mesh_id] = mesh
	return mesh


static func _make_checker_noise_texture(c1: Color, c2: Color, cell_px: int) -> ImageTexture:
	var size: int = _current_tex_size
	var img := Image.create_empty(size, size, false, Image.FORMAT_RGB8)
	var step: int = maxi(4, int(float(cell_px) * (float(size) / 256.0)))
	for y in range(size):
		var cy: int = int(y / step)
		for x in range(size):
			var cx: int = int(x / step)
			var h: int = ((cx * 73856093) ^ (cy * 19349663)) & 7
			var t: float = float(h) / 7.0
			img.set_pixel(x, y, c1.lerp(c2, t))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


static func _make_facade_texture(wall_color: Color, window_color: Color) -> ImageTexture:
	var size: int = _current_tex_size
	var img := Image.create_empty(size, size, false, Image.FORMAT_RGB8)
	img.fill(wall_color)
	var cell: int = maxi(16, int(size / 8))
	var pad: int = maxi(3, int(cell / 4))
	for y in range(size):
		var ly: int = y % cell
		for x in range(size):
			var lx: int = x % cell
			if lx >= pad and lx < cell - pad and ly >= pad and ly < cell - pad:
				img.set_pixel(x, y, window_color)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)
