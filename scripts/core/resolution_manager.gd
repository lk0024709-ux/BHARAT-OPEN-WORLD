extends Node
## Controls internal render resolution cleanly (540p initial, adjustable up to 720p, or scaled down under pressure).

signal resolution_changed(internal_size: Vector2i, height_p: int)

const MIN_HEIGHT_P := 432
const INITIAL_HEIGHT_P := 540
const MAX_HEIGHT_P := 720

var current_height_p: int = INITIAL_HEIGHT_P
var current_internal_size: Vector2i = Vector2i(960, 540)


func _ready() -> void:
	apply_target_height(INITIAL_HEIGHT_P)


func compute_internal_size(target_height_p: int, viewport_size: Vector2i) -> Vector2i:
	var clamped_h: int = clampi(target_height_p, MIN_HEIGHT_P, MAX_HEIGHT_P)
	var aspect: float = 16.0 / 9.0
	if viewport_size.x > 0 and viewport_size.y > 0:
		aspect = clampf(float(viewport_size.x) / float(viewport_size.y), 1.33, 2.4)
	var width_px: int = int(round(float(clamped_h) * aspect))
	# Align to even dimensions for GLES3 framebuffers.
	width_px += width_px % 2
	clamped_h += clamped_h % 2
	return Vector2i(width_px, clamped_h)


func apply_target_height(target_height_p: int) -> Vector2i:
	var clamped_h: int = clampi(target_height_p, MIN_HEIGHT_P, MAX_HEIGHT_P)
	var win_size := Vector2i(1280, 720)
	if DisplayServer.get_name() != "headless":
		win_size = DisplayServer.window_get_size()
	var next_size: Vector2i = compute_internal_size(clamped_h, win_size)

	current_height_p = clamped_h
	current_internal_size = next_size

	var root := get_tree().root if get_tree() != null else null
	if root != null:
		root.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
		root.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
		root.content_scale_size = next_size

	resolution_changed.emit(current_internal_size, current_height_p)
	return current_internal_size


func step_down_resolution(step_p: int = 54) -> Vector2i:
	return apply_target_height(current_height_p - step_p)


func step_up_resolution(step_p: int = 54, cap_p: int = MAX_HEIGHT_P) -> Vector2i:
	return apply_target_height(mini(cap_p, current_height_p + step_p))


func get_report() -> Dictionary:
	return {
		"height_p": current_height_p,
		"internal_width": current_internal_size.x,
		"internal_height": current_internal_size.y,
	}
