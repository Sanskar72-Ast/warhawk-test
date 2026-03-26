extends Node

@export var event_type: String = ""
@export var event_data: Dictionary = {}
@export var one_shot: bool = true

var _fired := false


func _ready() -> void:
    var area = get_parent()
    if area is Area3D:
        area.body_entered.connect(_on_body_entered)


func _on_body_entered(body: Node) -> void:
    if _fired and one_shot:
        return
    if body.is_in_group("player"):
        EventBus.emit_signal("world_event", event_type, event_data)
        _fired = true
