extends CharacterBody3D

@export var enemy_type: String = "guard"
@export var max_health: int = 100
@export var damage: int = 10
@export var aggression: float = 0.7
@export var patrol_speed: float = 3.0
@export var chase_speed: float = 5.0
@export var detection_radius: float = 15.0
@export var attack_radius: float = 2.0

@onready var nav_agent = $NavigationAgent3D
@onready var detection_area = $DetectionArea

var current_health: int = 100
var player_ref: Node3D = null
var patrol_points: Array[Vector3] = []
var patrol_index: int = 0
var gravity = ProjectSettings.get_setting("physics/3d/default_gravity")


func _ready() -> void:
    current_health = max_health
    detection_area.body_entered.connect(_on_body_entered)
    detection_area.body_exited.connect(_on_body_exited)
    _set_detection_radius(detection_radius)


func _physics_process(delta: float) -> void:
    if not is_on_floor():
        velocity.y -= gravity * delta

    if player_ref:
        var distance = global_position.distance_to(player_ref.global_position)
        if distance <= attack_radius:
            _attack()
            velocity.x = 0
            velocity.z = 0
        else:
            _move_to(player_ref.global_position, chase_speed)
    elif patrol_points.size() > 0:
        var target = patrol_points[patrol_index]
        if global_position.distance_to(target) < 1.0:
            patrol_index = (patrol_index + 1) % patrol_points.size()
            target = patrol_points[patrol_index]
        _move_to(target, patrol_speed)
    else:
        velocity.x = move_toward(velocity.x, 0.0, patrol_speed)
        velocity.z = move_toward(velocity.z, 0.0, patrol_speed)

    move_and_slide()


func apply_damage(amount: int) -> void:
    current_health -= amount
    if current_health <= 0:
        EventBus.emit_signal("enemy_died", name, global_position)
        queue_free()


func set_patrol_points(points: Array) -> void:
    patrol_points.clear()
    for p in points:
        if p is Vector3:
            patrol_points.append(p)


func _on_body_entered(body: Node) -> void:
    if body.is_in_group("player"):
        player_ref = body


func _on_body_exited(body: Node) -> void:
    if body == player_ref:
        player_ref = null


func _move_to(target_position: Vector3, speed: float) -> void:
    var dir = (target_position - global_position)
    dir.y = 0
    dir = dir.normalized()
    velocity.x = dir.x * speed
    velocity.z = dir.z * speed


func _attack() -> void:
    EventBus.emit_signal("world_event", "enemy_attack", {"enemy": name, "damage": damage})


func _set_detection_radius(radius: float) -> void:
    var shape_node = detection_area.get_node_or_null("CollisionShape3D")
    if shape_node and shape_node.shape is SphereShape3D:
        shape_node.shape.radius = radius
