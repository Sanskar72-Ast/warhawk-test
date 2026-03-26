extends CanvasLayer

@onready var health_bar = $Root/TopBar/HealthBar
@onready var quest_label = $Root/TopBar/QuestLabel
@onready var dialogue_box = $DialogueBox


func _ready() -> void:
    EventBus.npc_spoke.connect(_on_npc_spoke)
    EventBus.open_dialogue.connect(_on_dialogue_opened)
    EventBus.close_dialogue.connect(_on_dialogue_closed)
    EventBus.quest_started.connect(_on_quest_started)
    EventBus.quest_completed.connect(_on_quest_completed)


func set_health(value: float) -> void:
    health_bar.value = clamp(value, 0.0, 100.0)


func _on_npc_spoke(npc_name: String, text: String) -> void:
    dialogue_box.show_dialogue(npc_name, text)


func _on_dialogue_opened(_npc_name: String) -> void:
    dialogue_box.visible = true


func _on_dialogue_closed() -> void:
    dialogue_box.visible = false


func _on_quest_started(quest_id: String) -> void:
    quest_label.text = "Quest: " + quest_id


func _on_quest_completed(quest_id: String) -> void:
    quest_label.text = "Completed: " + quest_id
