extends Node

var quests: Dictionary = {}
var active_quest_ids: Array[String] = []


func _ready() -> void:
    _load_quest_data()
    EventBus.quest_step_completed.connect(_on_quest_step_completed)
    EventBus.enemy_died.connect(_on_enemy_died)


func _load_quest_data() -> void:
    var path = "res://systems/quest_data.json"
    if not FileAccess.file_exists(path):
        return
    var file = FileAccess.open(path, FileAccess.READ)
    if file == null:
        return
    var payload = JSON.parse_string(file.get_as_text())
    if typeof(payload) != TYPE_DICTIONARY:
        return
    for quest in payload.get("quests", []):
        quests[quest.get("id", "")] = quest


func start_quest(quest_id: String) -> void:
    if not quests.has(quest_id):
        return
    if active_quest_ids.has(quest_id):
        return
    active_quest_ids.append(quest_id)
    EventBus.emit_signal("quest_started", quest_id)


func complete_quest(quest_id: String) -> void:
    if active_quest_ids.has(quest_id):
        active_quest_ids.erase(quest_id)
    EventBus.emit_signal("quest_completed", quest_id)


func _on_quest_step_completed(quest_id: String, _step_id: String) -> void:
    if active_quest_ids.has(quest_id):
        complete_quest(quest_id)


func _on_enemy_died(_enemy_id: String, _position: Vector3) -> void:
    pass
