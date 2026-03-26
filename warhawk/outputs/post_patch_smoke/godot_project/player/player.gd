extends CharacterBody3D

const SPEED = 6.0
const SPRINT_SPEED = 10.0
const JUMP_VELOCITY = 5.0
const MOUSE_SENSITIVITY = 0.003

@onready var camera_pivot = $CameraPivot
@onready var camera = $CameraPivot/SpringArm3D/Camera3D
@onready var spring_arm = $CameraPivot/SpringArm3D
@onready var animation_player = $AnimationPlayer
@onready var interaction_ray = $CameraPivot/SpringArm3D/Camera3D/InteractionRay

var gravity = ProjectSettings.get_setting("physics/3d/default_gravity")
var is_sprinting = false


func _ready() -> void:
    _ensure_input_map()
    Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventMouseMotion:
        rotate_y(-event.relative.x * MOUSE_SENSITIVITY)
        camera_pivot.rotate_x(-event.relative.y * MOUSE_SENSITIVITY)
        camera_pivot.rotation.x = clamp(camera_pivot.rotation.x, -PI / 3.0, PI / 3.0)
    if event.is_action_pressed("ui_cancel"):
        Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
    if event.is_action_pressed("interact"):
        _try_interact()


func _physics_process(delta: float) -> void:
    if not is_on_floor():
        velocity.y -= gravity * delta

    if Input.is_action_just_pressed("jump") and is_on_floor():
        velocity.y = JUMP_VELOCITY

    is_sprinting = Input.is_action_pressed("sprint")
    var speed = SPRINT_SPEED if is_sprinting else SPEED

    var input_dir = Input.get_vector("move_left", "move_right", "move_forward", "move_back")
    var direction = (transform.basis * Vector3(input_dir.x, 0, input_dir.y)).normalized()

    if direction:
        velocity.x = direction.x * speed
        velocity.z = direction.z * speed
    else:
        velocity.x = move_toward(velocity.x, 0, speed)
        velocity.z = move_toward(velocity.z, 0, speed)

    move_and_slide()


func _try_interact() -> void:
    if interaction_ray.is_colliding():
        var collider = interaction_ray.get_collider()
        if collider and collider.has_method("interact"):
            collider.interact(self)


func _ensure_input_map() -> void:
    _ensure_action_key("move_forward", KEY_W)
    _ensure_action_key("move_back", KEY_S)
    _ensure_action_key("move_left", KEY_A)
    _ensure_action_key("move_right", KEY_D)
    _ensure_action_key("jump", KEY_SPACE)
    _ensure_action_key("sprint", KEY_SHIFT)
    _ensure_action_key("interact", KEY_E)


func _ensure_action_key(action: String, keycode: int) -> void:
    if not InputMap.has_action(action):
        InputMap.add_action(action)
    var event := InputEventKey.new()
    event.keycode = keycode as Key
    if not InputMap.action_has_event(action, event):
        InputMap.action_add_event(action, event)
