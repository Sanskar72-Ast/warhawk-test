extends Node3D

@export var weapon_name: String = "Rifle"
@export var damage: int = 20
@export var range: float = 100.0
@export var fire_rate: float = 0.2

@onready var raycast = $Muzzle/RayCast3D

var _cooldown := 0.0


func _process(delta: float) -> void:
    _cooldown = max(0.0, _cooldown - delta)


func try_fire() -> bool:
    if _cooldown > 0.0:
        return false
    _cooldown = fire_rate
    if raycast and raycast.is_colliding():
        var collider = raycast.get_collider()
        if collider and collider.has_method("apply_damage"):
            collider.apply_damage(damage)
    return true
