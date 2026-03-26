extends Node3D

const WORLD_CONFIG_PATH = "res://world/world_config.gd"


func _ready() -> void:
    _apply_generated_world_config()
    call_deferred("_prepare_world_geometry")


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


func _prepare_world_geometry() -> void:
    var collider_root = get_node_or_null("ColliderMesh")
    if collider_root == null:
        return
    _ensure_mesh_colliders(collider_root)


func _ensure_mesh_colliders(node: Node) -> void:
    if node is MeshInstance3D:
        var mesh_node := node as MeshInstance3D
        if mesh_node.mesh:
            var has_static_body := false
            for child in mesh_node.get_children():
                if child is StaticBody3D:
                    has_static_body = true
                    break
            if not has_static_body:
                mesh_node.create_trimesh_collision()

    for child in node.get_children():
        _ensure_mesh_colliders(child)
