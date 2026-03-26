extends Node

var active_quests: Dictionary = {}
var completed_quests: Array = []
var faction_reputation: Dictionary = {}
var discovered_locations: Array = []
var inventory: Array = []
var player_health: float = 100.0
var current_act: String = "act_1"
var world_flags: Dictionary = {}


func _ready() -> void:
    EventBus.quest_started.connect(_on_quest_started)
    EventBus.quest_completed.connect(_on_quest_completed)
    EventBus.faction_changed.connect(_on_faction_changed)


func set_flag(key: String, value) -> void:
    world_flags[key] = value
    _check_story_triggers()


func get_flag(key: String, default = null):
    return world_flags.get(key, default)


func _on_quest_started(quest_id: String) -> void:
    active_quests[quest_id] = {"started_at": Time.get_ticks_msec(), "steps_completed": []}


func _on_quest_completed(quest_id: String) -> void:
    completed_quests.append(quest_id)
    active_quests.erase(quest_id)


func _on_faction_changed(faction_id: String, delta: float) -> void:
    faction_reputation[faction_id] = faction_reputation.get(faction_id, 0.0) + delta


func _check_story_triggers() -> void:
    pass
