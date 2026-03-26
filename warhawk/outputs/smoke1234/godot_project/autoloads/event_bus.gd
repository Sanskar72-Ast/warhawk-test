extends Node

signal open_dialogue(npc_name: String)
signal close_dialogue()
signal npc_spoke(npc_name: String, text: String)
signal quest_started(quest_id: String)
signal quest_step_completed(quest_id: String, step_id: String)
signal quest_completed(quest_id: String)
signal faction_changed(faction_id: String, delta: float)
signal enemy_died(enemy_id: String, position: Vector3)
signal player_died()
signal world_event(event_type: String, data: Dictionary)
