extends CharacterBody3D

@export var npc_id: String = ""
@export var npc_name: String = ""
@export var personality: String = ""
@export var faction: String = ""
@export var behavior_type: String = "idle"
@export var detection_radius: float = 10.0

@onready var detection_area = $DetectionArea
@onready var nav_agent = $NavigationAgent3D
@onready var dialogue_label = $DialogueLabel

const INWORLD_BASE = "https://api.inworld.ai/v1"
var inworld_session_id: String = ""
var player_in_range: bool = false
var player_ref: Node = null
var http_request: HTTPRequest
var is_talking: bool = false


func _ready() -> void:
    http_request = HTTPRequest.new()
    add_child(http_request)
    http_request.request_completed.connect(_on_inworld_response)

    detection_area.body_entered.connect(_on_player_entered)
    detection_area.body_exited.connect(_on_player_exited)
    _set_detection_radius(detection_radius)
    _start_behavior()


func _on_player_entered(body: Node) -> void:
    if body.is_in_group("player"):
        player_in_range = true
        player_ref = body
        _greet_player()


func _on_player_exited(body: Node) -> void:
    if body.is_in_group("player"):
        player_in_range = false
        player_ref = null
        is_talking = false


func interact(player: Node) -> void:
    if not is_talking:
        is_talking = true
        EventBus.emit_signal("open_dialogue", npc_name)
        _send_to_inworld("Hello", player)


func _greet_player() -> void:
    _send_to_inworld("[player approached]", null)


func _send_to_inworld(message: String, _player: Node) -> void:
    var api_key = OS.get_environment("INWORLD_API_KEY")
    if api_key.is_empty():
        var fallback = "I have no Inworld key yet, but I still remember your mission."
        EventBus.emit_signal("npc_spoke", npc_name, fallback)
        dialogue_label.text = fallback
        return

    var headers = [
        "Authorization: Basic " + api_key,
        "Content-Type: application/json",
    ]
    var body = JSON.stringify({
        "text": message,
        "character": npc_id,
        "session_id": inworld_session_id,
    })
    http_request.request(
        INWORLD_BASE + "/characters/" + npc_id + ":sendText",
        headers,
        HTTPClient.METHOD_POST,
        body
    )


func _on_inworld_response(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
    if response_code != 200:
        var error_text = "..."
        EventBus.emit_signal("npc_spoke", npc_name, error_text)
        dialogue_label.text = error_text
        return

    var json = JSON.parse_string(body.get_string_from_utf8())
    var text_response = "..."
    if typeof(json) == TYPE_DICTIONARY and json.has("textList"):
        var text_list = json.get("textList", [])
        if text_list.size() > 0:
            text_response = str(text_list[0])

    EventBus.emit_signal("npc_spoke", npc_name, text_response)
    dialogue_label.text = text_response


func _start_behavior() -> void:
    match behavior_type:
        "patrol":
            _begin_patrol()
        "idle":
            _begin_idle()
        "guard":
            _begin_guard()
        "wander":
            _begin_wander()
        _:
            _begin_idle()


func _begin_idle() -> void:
    velocity = Vector3.ZERO


func _begin_patrol() -> void:
    velocity = Vector3.ZERO


func _begin_wander() -> void:
    velocity = Vector3.ZERO


func _begin_guard() -> void:
    velocity = Vector3.ZERO


func _set_detection_radius(radius: float) -> void:
    var shape_node = detection_area.get_node_or_null("CollisionShape3D")
    if shape_node and shape_node.shape is SphereShape3D:
        shape_node.shape.radius = radius
