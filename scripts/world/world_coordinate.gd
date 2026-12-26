class_name WorldCoordinate
extends RefCounted
## WorldCoordinate: Near-realistic floating-origin coordinate helper.
## Stores global metre coordinates in double precision (float64) via sector + offset
## so travelling 1000+ km across India never suffers 32-bit float jitter.

const SECTOR_SIZE_M: float = 2048.0

var sector_x: int = 0
var sector_z: int = 0
var offset: Vector3 = Vector3.ZERO

static func from_global_meters(x_m: float, y_m: float, z_m: float) -> WorldCoordinate:
	var wc := WorldCoordinate.new()
	wc.sector_x = int(floor(x_m / SECTOR_SIZE_M))
	wc.sector_z = int(floor(z_m / SECTOR_SIZE_M))
	wc.offset = Vector3(
		x_m - float(wc.sector_x) * SECTOR_SIZE_M,
		y_m,
		z_m - float(wc.sector_z) * SECTOR_SIZE_M
	)
	return wc

func to_local_vector3(origin_sector_x: int, origin_sector_z: int) -> Vector3:
	var dx: float = float(sector_x - origin_sector_x) * SECTOR_SIZE_M + offset.x
	var dz: float = float(sector_z - origin_sector_z) * SECTOR_SIZE_M + offset.z
	return Vector3(dx, offset.y, dz)

func global_x_m() -> float:
	return float(sector_x) * SECTOR_SIZE_M + offset.x

func global_z_m() -> float:
	return float(sector_z) * SECTOR_SIZE_M + offset.z
