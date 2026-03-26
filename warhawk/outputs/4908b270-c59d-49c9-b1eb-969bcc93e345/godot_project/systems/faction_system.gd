extends Node

var faction_disposition: Dictionary = {}


func _ready() -> void:
    EventBus.faction_changed.connect(_on_faction_changed)


func _on_faction_changed(faction_id: String, delta: float) -> void:
    faction_disposition[faction_id] = faction_disposition.get(faction_id, 0.0) + delta
