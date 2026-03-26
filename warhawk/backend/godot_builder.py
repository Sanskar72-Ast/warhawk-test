from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Dict

from schema import WorldSpec

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = PROJECT_ROOT / "godot_template"


def build_godot_project(world_spec: WorldSpec, output_dir: str, assets: Dict[str, str]) -> str:
    output_path = Path(output_dir) / "godot_project"

    if output_path.exists():
        shutil.rmtree(output_path)
    shutil.copytree(TEMPLATE_DIR, output_path)

    assets_dir = output_path / "assets" / "world"
    assets_dir.mkdir(parents=True, exist_ok=True)

    if assets.get("collider"):
        shutil.copy(assets["collider"], assets_dir / "collider.glb")
    if assets.get("splat"):
        shutil.copy(assets["splat"], assets_dir / "world.spz")
    if assets.get("splat_ply"):
        shutil.copy(assets["splat_ply"], assets_dir / "world.ply")
    if assets.get("pano"):
        shutil.copy(assets["pano"], assets_dir / "pano.jpg")

    world_tscn = generate_world_tscn(world_spec, assets)
    (output_path / "world" / "world.tscn").write_text(world_tscn, encoding="utf-8")

    world_config_gd = generate_world_config_gd(world_spec)
    (output_path / "world" / "world_config.gd").write_text(world_config_gd, encoding="utf-8")

    npc_instances_dir = output_path / "npc" / "instances"
    npc_instances_dir.mkdir(parents=True, exist_ok=True)
    for npc in world_spec.npcs:
        npc_gd = generate_npc_config_gd(npc.model_dump())
        (npc_instances_dir / f"{npc.id}.gd").write_text(npc_gd, encoding="utf-8")

    quest_data = {
        "quests": [q.model_dump() for q in world_spec.quests],
        "storyline": [a.model_dump() for a in world_spec.storyline],
        "factions": world_spec.factions,
    }
    (output_path / "systems" / "quest_data.json").write_text(json.dumps(quest_data, indent=2), encoding="utf-8")

    world_spec_json = (
        world_spec.model_dump_json(indent=2) if hasattr(world_spec, "model_dump_json") else world_spec.json(indent=2)
    )
    (output_path / "world_spec.json").write_text(world_spec_json, encoding="utf-8")

    return str(output_path)


def generate_world_tscn(world_spec: WorldSpec, assets: Dict[str, str]) -> str:
    config = world_spec.config
    spawn = world_spec.player_spawn

    sun_angles = {"dawn": -80, "day": -45, "dusk": -10, "night": 30}
    sun_angle = sun_angles.get(str(config.time_of_day), -45)

    npc_nodes = ""
    for npc in world_spec.npcs:
        behavior_value = npc.behavior.value if hasattr(npc.behavior, "value") else str(npc.behavior)
        npc_nodes += f"""
[node name="{npc.name.replace(' ', '_')}" parent="NPCs" instance=ExtResource("npc_tscn")]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {npc.position.x}, {npc.position.y}, {npc.position.z})
npc_id = "{npc.id}"
npc_name = "{npc.name}"
personality = "{npc.personality}"
faction = "{npc.faction}"
behavior_type = "{behavior_value}"
detection_radius = {npc.detection_radius}
"""

    enemy_nodes = ""
    for enemy in world_spec.enemies:
        enemy_nodes += f"""
[node name="Enemy_{enemy.id}" parent="Enemies" instance=ExtResource("enemy_tscn")]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {enemy.position.x}, {enemy.position.y}, {enemy.position.z})
enemy_type = "{enemy.type}"
max_health = {enemy.health}
damage = {enemy.damage}
aggression = {enemy.aggression}
detection_radius = {enemy.detection_radius}
attack_radius = {enemy.attack_radius}
"""

    trigger_nodes = ""
    for trigger in world_spec.triggers:
        trigger_nodes += f"""
[node name="Trigger_{trigger.id}" type="Area3D" parent="Triggers"]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {trigger.position.x}, {trigger.position.y}, {trigger.position.z})

[node name="CollisionShape3D" type="CollisionShape3D" parent="Triggers/Trigger_{trigger.id}"]
shape = SubResource("trigger_sphere_{trigger.id}")

[node name="TriggerScript" type="Node" parent="Triggers/Trigger_{trigger.id}"]
script = ExtResource("trigger_gd")
event_type = "{trigger.event_type}"
event_data = {json.dumps(trigger.event_data)}
one_shot = {str(trigger.one_shot).lower()}
"""

    trigger_shapes = ""
    for trigger in world_spec.triggers:
        trigger_shapes += f"""
[sub_resource type="SphereShape3D" id="trigger_sphere_{trigger.id}"]
radius = {trigger.radius}
"""

    has_world_collider = bool(assets.get("collider"))
    collider_scene_line = ""
    if has_world_collider:
        collider_scene_line = """
[ext_resource type="PackedScene" path="res://assets/world/collider.glb" id="collider_mesh"]
"""

    collider_instance_block = ""
    if has_world_collider:
        collider_instance_block = """
[node name="ColliderMesh" parent="." instance=ExtResource("collider_mesh")]
"""
    else:
        collider_instance_block = """
[node name="Ground" type="StaticBody3D" parent="."]
[node name="CollisionShape3D" type="CollisionShape3D" parent="Ground"]
shape = SubResource("fallback_ground")
[node name="MeshInstance3D" type="MeshInstance3D" parent="Ground"]
mesh = SubResource("fallback_ground_mesh")
"""

    fallback_geometry = ""
    if not has_world_collider:
        fallback_geometry = """
[sub_resource type="BoxShape3D" id="fallback_ground"]
size = Vector3(200, 1, 200)
[sub_resource type="BoxMesh" id="fallback_ground_mesh"]
size = Vector3(200, 1, 200)
"""

    return f"""[gd_scene load_steps=20 format=3 uid="uid://warhawk_world"]

[ext_resource type="PackedScene" path="res://player/player.tscn" id="player_tscn"]
[ext_resource type="PackedScene" path="res://npc/npc.tscn" id="npc_tscn"]
[ext_resource type="PackedScene" path="res://enemy/enemy.tscn" id="enemy_tscn"]
[ext_resource type="PackedScene" path="res://ui/hud.tscn" id="hud_tscn"]
[ext_resource type="Script" path="res://world/world.gd" id="world_gd"]
[ext_resource type="Script" path="res://systems/trigger.gd" id="trigger_gd"]
[ext_resource type="Script" path="res://systems/quest_system.gd" id="quest_gd"]
[ext_resource type="Script" path="res://systems/faction_system.gd" id="faction_gd"]
[ext_resource type="Script" path="res://systems/time_system.gd" id="time_gd"]
{collider_scene_line}

[sub_resource type="Environment" id="world_env"]
background_mode = 2
ambient_light_color = Color(0.3, 0.3, 0.4, 1)
ambient_light_energy = 0.5
fog_enabled = {"true" if config.fog_density > 0 else "false"}
fog_density = {config.fog_density}
fog_light_color = Color(0.67, 0.67, 0.67, 1)

{fallback_geometry}
{trigger_shapes}

[node name="World" type="Node3D"]
script = ExtResource("world_gd")

[node name="WorldEnvironment" type="WorldEnvironment" parent="."]
environment = SubResource("world_env")

[node name="DirectionalLight3D" type="DirectionalLight3D" parent="."]
rotation_degrees = Vector3({sun_angle}, 30, 0)
light_energy = {config.sun_energy}
light_color = Color(1, 1, 1, 1)
shadow_enabled = true

{collider_instance_block}

[node name="Player" parent="." instance=ExtResource("player_tscn")]
transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {spawn.x}, {spawn.y}, {spawn.z})

[node name="NPCs" type="Node3D" parent="."]
{npc_nodes}

[node name="Enemies" type="Node3D" parent="."]
{enemy_nodes}

[node name="Triggers" type="Node3D" parent="."]
{trigger_nodes}

[node name="Systems" type="Node" parent="."]
[node name="QuestSystem" type="Node" parent="Systems"]
script = ExtResource("quest_gd")
[node name="FactionSystem" type="Node" parent="Systems"]
script = ExtResource("faction_gd")
[node name="TimeSystem" type="Node" parent="Systems"]
script = ExtResource("time_gd")

[node name="HUD" parent="." instance=ExtResource("hud_tscn")]
"""


def generate_world_config_gd(world_spec: WorldSpec) -> str:
    return f"""# Auto-generated by Warhawk Engine
extends Node

const WORLD_ID = "{world_spec.meta.world_id}"
const WORLD_TITLE = "{world_spec.meta.title}"
const WORLD_GENRE = "{world_spec.meta.genre}"
const TIME_OF_DAY = "{world_spec.config.time_of_day}"
const GRAVITY = {world_spec.config.gravity}
const AMBIENT_MOOD = "{world_spec.config.ambient_mood}"
"""


def generate_npc_config_gd(npc: Dict[str, Any]) -> str:
    return f"""# Auto-generated NPC config
extends Node

const NPC_ID = "{npc.get('id', '')}"
const NPC_NAME = "{npc.get('name', '')}"
const PERSONALITY = "{npc.get('personality', '')}"
const FACTION = "{npc.get('faction', '')}"
const GOALS = {json.dumps(npc.get('goals', []))}
const KNOWLEDGE = {json.dumps(npc.get('knowledge', []))}
const DIALOGUE_STYLE = "{npc.get('dialogue_style', '')}"
const BEHAVIOR = "{npc.get('behavior', 'idle')}"
const INWORLD_ID = "{npc.get('inworld_character_id', '')}"
"""
