extends Node
## AudioManager: Ambient soundscape & procedural audio hooks (offline-first).

signal ambient_profile_changed(profile_id: String)

var current_ambient_profile: String = "jaipur_city"

func set_ambient_profile(profile_id: String) -> void:
	if current_ambient_profile == profile_id:
		return
	current_ambient_profile = profile_id
	ambient_profile_changed.emit(profile_id)

func play_ui_click() -> void:
	# Hook for lightweight compressed OGG SFX assets placed in res://assets/audio/
	pass

func play_horn() -> void:
	pass
