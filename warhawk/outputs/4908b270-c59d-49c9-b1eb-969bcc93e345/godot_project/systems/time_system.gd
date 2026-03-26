extends Node

@export var day_length_seconds: float = 1200.0
var time_normalized: float = 0.5


func _process(delta: float) -> void:
    if day_length_seconds <= 0.0:
        return
    time_normalized = fmod(time_normalized + (delta / day_length_seconds), 1.0)
