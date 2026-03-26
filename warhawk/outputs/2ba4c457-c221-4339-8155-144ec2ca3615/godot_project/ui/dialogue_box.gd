extends Control

@onready var npc_name_label = $Panel/Margin/VBox/NPCName
@onready var dialogue_text = $Panel/Margin/VBox/DialogueText


func _ready() -> void:
    visible = false


func show_dialogue(npc_name: String, text: String) -> void:
    npc_name_label.text = npc_name
    dialogue_text.text = text
    visible = true


func hide_dialogue() -> void:
    visible = false
