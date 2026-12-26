extends Node
## PoliceManager: Heat level & Arvind Rathore betrayal-era corruption response.

signal wanted_level_changed(stars: int)

var wanted_stars: int = 0
var _decay_timer: float = 0.0

func _process(delta: float) -> void:
	if wanted_stars > 0:
		_decay_timer += delta
		if _decay_timer >= 25.0:
			_decay_timer = 0.0
			set_wanted_stars(wanted_stars - 1)

func report_offense(severity: int = 1) -> void:
	_decay_timer = 0.0
	set_wanted_stars(wanted_stars + severity)
	PlayerManager.add_alpha_exposure(float(severity) * 4.5)

func set_wanted_stars(stars: int) -> void:
	var clamped: int = clampi(stars, 0, 5)
	if clamped == wanted_stars:
		return
	wanted_stars = clamped
	wanted_level_changed.emit(wanted_stars)
