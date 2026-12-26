class_name JaipurChunkBuilder
extends RefCounted
## JaipurChunkBuilder: Generates modular, Mobile-renderer-friendly 3D chunks
## for Jaipur districts, NH-48 highway segments, and Aravalli rural edges.
## Uses MultiMeshInstance3D for repeated props and simplified colliders.

static func build_chunk(chunk_meta: Dictionary) -> Node3D:
	var root := Node3D.new()
	var chunk_id: String = chunk_meta.get("id", "chunk")
	root.name = chunk_id

	var size_arr: Array = chunk_meta.get("size", [128.0, 128.0])
	var width_m: float = float(size_arr[0])
	var depth_m: float = float(size_arr[1])
	var archetype: String = chunk_meta.get("archetype", "jaipur_bazaar")

	_add_ground_plane(root, width_m, depth_m, archetype)
	_add_main_road_corridor(root, width_m, depth_m, archetype)

	match archetype:
		"jaipur_palace", "jaipur_bazaar", "jaipur_market_south":
			_add_city_blocks(root, width_m, depth_m, archetype, chunk_id.hash())
			_add_streetlights_multimesh(root, depth_m, 26.0, 11.5)
		"jaipur_outer":
			_add_city_blocks(root, width_m, depth_m, archetype, chunk_id.hash())
			_add_trees_multimesh(root, width_m, depth_m, 18, chunk_id.hash())
			_add_streetlights_multimesh(root, depth_m, 32.0, 12.0)
		"nh48_highway_512":
			_add_highway_median_and_signs(root, depth_m, "DELHI 242 KM  |  JAIPUR 8 KM")
			_add_streetlights_multimesh(root, depth_m, 42.0, 13.5)
			_add_trees_multimesh(root, width_m, depth_m, 24, chunk_id.hash())
		"rajasthan_rural_highway":
			_add_aravalli_ridges(root, width_m, depth_m, chunk_id.hash())
			_add_trees_multimesh(root, width_m, depth_m, 30, chunk_id.hash())

	return root

static func _add_ground_plane(root: Node3D, w: float, d: float, archetype: String) -> void:
	var static_body := StaticBody3D.new()
	static_body.name = "Ground"
	var col := CollisionShape3D.new()
	var box_shape := BoxShape3D.new()
	box_shape.size = Vector3(w, 1.0, d)
	col.shape = box_shape
	col.position = Vector3(0.0, -0.5, 0.0)
	static_body.add_child(col)

	var mesh_inst := MeshInstance3D.new()
	var plane := BoxMesh.new()
	plane.size = Vector3(w, 1.0, d)
	mesh_inst.mesh = plane
	mesh_inst.position = Vector3(0.0, -0.5, 0.0)

	var mat := StandardMaterial3D.new()
	if archetype.begins_with("rajasthan_rural"):
		mat = _make_pbr_material(
			"res://assets/textures/aravalli_earth_albedo.png",
			"res://assets/textures/aravalli_earth_normal.png",
			"res://assets/textures/aravalli_earth_roughness.png",
			"",
			Color(0.86, 0.78, 0.64),
			0.95,
			0.12
		)
	elif archetype.begins_with("nh48"):
		mat = _make_pbr_material(
			"res://assets/textures/aravalli_earth_albedo.png",
			"res://assets/textures/aravalli_earth_normal.png",
			"res://assets/textures/aravalli_earth_roughness.png",
			"",
			Color(0.76, 0.70, 0.60),
			0.94,
			0.12
		)
	else:
		mat.albedo_color = Color(0.56, 0.51, 0.46) # Urban Jaipur stone ground
		mat.roughness = 0.95
	mesh_inst.material_override = mat
	static_body.add_child(mesh_inst)
	root.add_child(static_body)

static func _add_main_road_corridor(root: Node3D, w: float, d: float, archetype: String) -> void:
	var road_w: float = 20.0 if (archetype.begins_with("nh48") or archetype.begins_with("rajasthan")) else 18.0
	var road_mesh := MeshInstance3D.new()
	road_mesh.name = "NorthSouthRoad"
	var box := BoxMesh.new()
	box.size = Vector3(road_w, 0.08, d)
	road_mesh.mesh = box
	road_mesh.position = Vector3(0.0, 0.04, 0.0)

	var asphalt := _make_pbr_material(
		"res://assets/textures/asphalt_road_albedo.png",
		"res://assets/textures/asphalt_road_normal.png",
		"res://assets/textures/asphalt_road_roughness.png",
		"",
		Color(1, 1, 1),
		0.88,
		0.20
	)
	road_mesh.material_override = asphalt
	root.add_child(road_mesh)

	# Cross street for urban chunks
	if not archetype.begins_with("nh48") and not archetype.begins_with("rajasthan"):
		var cross := MeshInstance3D.new()
		cross.name = "EastWestRoad"
		var cross_box := BoxMesh.new()
		cross_box.size = Vector3(w, 0.075, 16.0)
		cross.mesh = cross_box
		cross.position = Vector3(0.0, 0.038, 0.0)
		cross.material_override = asphalt
		root.add_child(cross)

	# Dashed centerline via MultiMesh
	var dash_count: int = int(d / 12.0)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var dash_mesh := BoxMesh.new()
	dash_mesh.size = Vector3(0.28, 0.02, 4.5)
	mm.mesh = dash_mesh
	mm.instance_count = dash_count
	for i in range(dash_count):
		var z_pos: float = -d * 0.5 + 6.0 + float(i) * 12.0
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(0.0, 0.09, z_pos)))

	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	var white_mat := StandardMaterial3D.new()
	white_mat.albedo_color = Color(0.95, 0.92, 0.82)
	mmi.material_override = white_mat
	root.add_child(mmi)

static func _add_city_blocks(root: Node3D, w: float, d: float, archetype: String, seed_val: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val

	var pink_sandstone := _make_pbr_material(
		"res://assets/textures/jaipur_sandstone_albedo.png",
		"res://assets/textures/jaipur_sandstone_normal.png",
		"res://assets/textures/jaipur_sandstone_roughness.png",
		"res://assets/textures/jaipur_sandstone_ao.png",
		Color(1.0, 0.95, 0.92),
		0.86,
		0.22
	)

	var cream_trim := StandardMaterial3D.new()
	cream_trim.albedo_color = Color(0.94, 0.88, 0.78)
	cream_trim.roughness = 0.8

	var dark_shop := StandardMaterial3D.new()
	dark_shop.albedo_color = Color(0.32, 0.25, 0.24)

	var step: float = 28.0 if archetype != "jaipur_outer" else 42.0
	var half_w: float = w * 0.5 - 16.0
	var half_d: float = d * 0.5 - 16.0

	var x: float = -half_w
	while x <= half_w:
		var z: float = -half_d
		while z <= half_d:
			# Leave roads clear
			if absf(x) < 18.0 or absf(z) < 16.0:
				z += step
				continue
			var bw: float = rng.randf_range(12.0, 20.0)
			var bd: float = rng.randf_range(12.0, 20.0)
			var bh: float = rng.randf_range(7.0, 16.0)
			if archetype == "jaipur_palace":
				bh = rng.randf_range(11.0, 22.0)

			var b_body := StaticBody3D.new()
			b_body.position = Vector3(x, bh * 0.5, z)

			var col := CollisionShape3D.new()
			var b_shape := BoxShape3D.new()
			b_shape.size = Vector3(bw, bh, bd)
			col.shape = b_shape
			b_body.add_child(col)

			var b_mesh := MeshInstance3D.new()
			var box := BoxMesh.new()
			box.size = Vector3(bw, bh, bd)
			b_mesh.mesh = box
			b_mesh.material_override = pink_sandstone if rng.randf() > 0.2 else cream_trim
			b_mesh.visibility_range_end = 360.0 # Mobile LOD cutoff
			b_body.add_child(b_mesh)

			# Roof parapet / chhatri accent
			var roof := MeshInstance3D.new()
			var r_box := BoxMesh.new()
			r_box.size = Vector3(bw + 0.6, 0.8, bd + 0.6)
			roof.mesh = r_box
			roof.position = Vector3(0.0, bh * 0.5 + 0.4, 0.0)
			roof.material_override = cream_trim if b_mesh.material_override == pink_sandstone else dark_shop
			roof.visibility_range_end = 260.0
			b_body.add_child(roof)

			root.add_child(b_body)
			z += step
		x += step

static func _add_highway_median_and_signs(root: Node3D, depth_m: float, sign_text: String) -> void:
	var median_body := StaticBody3D.new()
	median_body.name = "HighwayMedian"
	var col := CollisionShape3D.new()
	var cshape := BoxShape3D.new()
	cshape.size = Vector3(1.2, 0.75, depth_m)
	col.shape = cshape
	col.position = Vector3(0.0, 0.375, 0.0)
	median_body.add_child(col)

	var mesh := MeshInstance3D.new()
	var bmesh := BoxMesh.new()
	bmesh.size = Vector3(1.2, 0.75, depth_m)
	mesh.mesh = bmesh
	mesh.position = Vector3(0.0, 0.375, 0.0)
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.82, 0.82, 0.78)
	mesh.material_override = mat
	median_body.add_child(mesh)
	root.add_child(median_body)

	# Overhead green NH-48 gantry sign
	var gantry := MeshInstance3D.new()
	var gbox := BoxMesh.new()
	gbox.size = Vector3(16.0, 2.2, 0.4)
	gantry.mesh = gbox
	gantry.position = Vector3(0.0, 6.2, 0.0)
	var gmat := StandardMaterial3D.new()
	gmat.albedo_color = Color(0.05, 0.38, 0.18)
	gantry.material_override = gmat
	root.add_child(gantry)

	var label := Label3D.new()
	label.text = sign_text
	label.position = Vector3(0.0, 6.2, 0.25)
	label.font_size = 72
	label.modulate = Color(1.0, 1.0, 1.0)
	root.add_child(label)

static func _add_aravalli_ridges(root: Node3D, w: float, d: float, seed_val: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val
	var rock_mat := StandardMaterial3D.new()
	rock_mat.albedo_color = Color(0.55, 0.47, 0.36)
	rock_mat.roughness = 0.96

	for i in range(10):
		var side: float = -1.0 if i % 2 == 0 else 1.0
		var rx: float = side * rng.randf_range(55.0, w * 0.45)
		var rz: float = rng.randf_range(-d * 0.45, d * 0.45)
		var rw: float = rng.randf_range(35.0, 80.0)
		var rh: float = rng.randf_range(12.0, 38.0)
		var ridge := MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(rw, rh, rw * 0.85)
		ridge.mesh = box
		ridge.position = Vector3(rx, rh * 0.4, rz)
		ridge.rotation.y = rng.randf_range(0.0, PI)
		ridge.material_override = rock_mat
		ridge.visibility_range_end = 950.0
		root.add_child(ridge)

static func _add_streetlights_multimesh(root: Node3D, depth_m: float, spacing: float, road_edge_x: float) -> void:
	var count_per_side: int = maxi(1, int(depth_m / spacing))
	var total: int = count_per_side * 2
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var pole := CylinderMesh.new()
	pole.top_radius = 0.1
	pole.bottom_radius = 0.16
	pole.height = 6.5
	mm.mesh = pole
	mm.instance_count = total

	var idx: int = 0
	for i in range(count_per_side):
		var z: float = -depth_m * 0.5 + spacing * 0.5 + float(i) * spacing
		mm.set_instance_transform(idx, Transform3D(Basis.IDENTITY, Vector3(-road_edge_x, 3.25, z)))
		idx += 1
		mm.set_instance_transform(idx, Transform3D(Basis.IDENTITY, Vector3(road_edge_x, 3.25, z)))
		idx += 1

	var mmi := MultiMeshInstance3D.new()
	mmi.name = "StreetLightsMultiMesh"
	mmi.multimesh = mm
	mmi.visibility_range_end = 280.0
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.26, 0.28, 0.31)
	mmi.material_override = mat
	root.add_child(mmi)

static func _add_trees_multimesh(root: Node3D, w: float, d: float, count: int, seed_val: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val + 99
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var canopy := SphereMesh.new()
	canopy.radius = 2.4
	canopy.height = 4.2
	mm.mesh = canopy
	mm.instance_count = count

	for i in range(count):
		var side: float = -1.0 if i % 2 == 0 else 1.0
		var tx: float = side * rng.randf_range(16.0, w * 0.44)
		var tz: float = rng.randf_range(-d * 0.46, d * 0.46)
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(tx, 3.6, tz)))

	var mmi := MultiMeshInstance3D.new()
	mmi.name = "TreesMultiMesh"
	mmi.multimesh = mm
	mmi.visibility_range_end = 360.0
	var green := StandardMaterial3D.new()
	green.albedo_color = Color(0.24, 0.42, 0.20)
	green.roughness = 0.92
	mmi.material_override = green
	root.add_child(mmi)

static func _make_pbr_material(
	albedo_path: String,
	normal_path: String,
	roughness_path: String,
	ao_path: String,
	tint: Color,
	roughness_val: float,
	triplanar_scale: float
) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = tint
	mat.roughness = roughness_val
	mat.uv1_triplanar = true
	mat.uv1_world_triplanar = true
	mat.uv1_scale = Vector3(triplanar_scale, triplanar_scale, triplanar_scale)

	if ResourceLoader.exists(albedo_path):
		mat.albedo_texture = ResourceLoader.load(albedo_path) as Texture2D
	if normal_path != "" and ResourceLoader.exists(normal_path):
		mat.normal_enabled = true
		mat.normal_texture = ResourceLoader.load(normal_path) as Texture2D
		mat.normal_scale = 1.15
	if roughness_path != "" and ResourceLoader.exists(roughness_path):
		mat.roughness_texture = ResourceLoader.load(roughness_path) as Texture2D
	if ao_path != "" and ResourceLoader.exists(ao_path):
		mat.ao_enabled = true
		mat.ao_texture = ResourceLoader.load(ao_path) as Texture2D
	return mat
