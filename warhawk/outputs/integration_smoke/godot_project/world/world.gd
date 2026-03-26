extends Node3D

const WORLD_CONFIG_PATH = "res://world/world_config.gd"


func _ready() -> void:
    _apply_generated_world_config()


func _apply_generated_world_config() -> void:
    if not ResourceLoader.exists(WORLD_CONFIG_PATH):
        return

    var cfg = load(WORLD_CONFIG_PATH)
    if cfg == null:
        return

    var constants = cfg.get_script_constant_map()
    if constants.has("GRAVITY"):
        var raw_gravity = float(constants["GRAVITY"])
        ProjectSettings.set_setting("physics/3d/default_gravity", abs(raw_gravity))
