extends Node3D

const WORLD_CONFIG_PATH = "res://world/world_config.gd"
var _default_terrain_material: StandardMaterial3D


func _ready() -> void:
    _apply_generated_world_config()
    _default_terrain_material = _make_default_terrain_material()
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
    if FileAccess.file_exists("res://assets/world/world.spz") and not FileAccess.file_exists("res://assets/world/world.ply"):
        push_warning("Found world.spz but no world.ply. Open res://world/splat_preview.tscn when a PLY is available, otherwise collider/pano fallback will be used.")
    var collider_root = get_node_or_null("ColliderMesh")
    if collider_root == null:
        return
    _ensure_mesh_colliders(collider_root)


func _ensure_mesh_colliders(node: Node) -> void:
    if node is MeshInstance3D:
        var mesh_node := node as MeshInstance3D
        if mesh_node.mesh:
            if mesh_node.material_override == null:
                mesh_node.material_override = _default_terrain_material
            var has_static_body := false
            for child in mesh_node.get_children():
                if child is StaticBody3D:
                    has_static_body = true
                    break
            if not has_static_body:
                mesh_node.create_trimesh_collision()

    for child in node.get_children():
        _ensure_mesh_colliders(child)


func _make_default_terrain_material() -> StandardMaterial3D:
    var mat := StandardMaterial3D.new()
    mat.albedo_color = Color(0.43, 0.43, 0.41, 1.0)
    mat.roughness = 0.95
    mat.metallic = 0.0
    return mat
