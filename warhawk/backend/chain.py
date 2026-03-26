from __future__ import annotations

import json
import os
import time
from copy import deepcopy
from typing import Any, Dict, List

import requests

GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GROQ_HTTP_RETRIES = int(os.getenv("WARHAWK_GROQ_HTTP_RETRIES", "4"))
MAX_CHAIN_ITERATIONS = int(os.getenv("WARHAWK_CHAIN_MAX_ITERATIONS", "4"))
MAX_CHAIN_FIX_RETRIES = int(os.getenv("WARHAWK_CHAIN_MAX_FIX_RETRIES", "2"))
MAX_CHAIN_TOKENS = int(os.getenv("WARHAWK_CHAIN_MAX_TOKENS", "1800"))

TOOLS = [
    {
        "name": "place_npc",
        "description": "Place an NPC in the world with personality and behavior",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string", "description": "unique snake_case id"},
                "name": {"type": "string"},
                "position": {
                    "type": "object",
                    "properties": {
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "z": {"type": "number"},
                    },
                    "required": ["x", "y", "z"],
                },
                "personality": {"type": "string", "description": "2-5 adjectives describing personality"},
                "faction": {"type": "string"},
                "goals": {"type": "array", "items": {"type": "string"}},
                "knowledge": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "what this NPC knows about the world",
                },
                "dialogue_style": {"type": "string", "description": "how they speak"},
                "behavior": {
                    "type": "string",
                    "enum": ["patrol", "idle", "guard", "wander", "aggressive"],
                },
                "detection_radius": {"type": "number", "default": 10.0},
                "mesh_prompt": {"type": "string", "description": "text prompt for mesh generation"},
            },
            "required": ["id", "name", "position", "personality", "faction"],
        },
    },
    {
        "name": "place_enemy",
        "description": "Place a hostile enemy in the world",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "type": {"type": "string", "description": "e.g. guard, bandit, beast, boss"},
                "position": {
                    "type": "object",
                    "properties": {
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "z": {"type": "number"},
                    },
                    "required": ["x", "y", "z"],
                },
                "aggression": {"type": "number", "minimum": 0, "maximum": 1},
                "health": {"type": "integer", "default": 100},
                "damage": {"type": "integer", "default": 10},
                "patrol_path": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "x": {"type": "number"},
                            "y": {"type": "number"},
                            "z": {"type": "number"},
                        },
                    },
                },
                "mesh_prompt": {"type": "string"},
            },
            "required": ["id", "type", "position"],
        },
    },
    {
        "name": "place_item",
        "description": "Place an item or pickup in the world",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "type": {
                    "type": "string",
                    "description": "e.g. weapon, health_potion, key, ammunition, treasure",
                },
                "position": {
                    "type": "object",
                    "properties": {
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "z": {"type": "number"},
                    },
                    "required": ["x", "y", "z"],
                },
                "properties": {
                    "type": "object",
                    "description": "item-specific properties like damage, heal_amount, etc",
                },
                "mesh_prompt": {"type": "string"},
            },
            "required": ["id", "type", "position"],
        },
    },
    {
        "name": "place_trigger",
        "description": "Place an invisible trigger zone that fires game events",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "position": {
                    "type": "object",
                    "properties": {
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "z": {"type": "number"},
                    },
                    "required": ["x", "y", "z"],
                },
                "radius": {"type": "number", "default": 5.0},
                "event_type": {
                    "type": "string",
                    "description": "e.g. start_quest, trigger_cutscene, spawn_enemies, play_audio, update_faction",
                },
                "event_data": {"type": "object"},
                "one_shot": {"type": "boolean", "default": True},
            },
            "required": ["id", "position", "event_type"],
        },
    },
    {
        "name": "set_player_spawn",
        "description": "Set where the player spawns",
        "input_schema": {
            "type": "object",
            "properties": {
                "position": {
                    "type": "object",
                    "properties": {
                        "x": {"type": "number"},
                        "y": {"type": "number"},
                        "z": {"type": "number"},
                    },
                    "required": ["x", "y", "z"],
                }
            },
            "required": ["position"],
        },
    },
    {
        "name": "set_world_config",
        "description": "Configure world atmosphere and physics",
        "input_schema": {
            "type": "object",
            "properties": {
                "time_of_day": {"type": "string", "enum": ["dawn", "day", "dusk", "night"]},
                "fog_density": {"type": "number", "minimum": 0, "maximum": 1},
                "fog_color": {"type": "string", "description": "hex color"},
                "ambient_mood": {"type": "string"},
                "gravity": {"type": "number", "default": -9.8},
                "sun_energy": {"type": "number", "default": 1.0},
                "sun_color": {"type": "string"},
            },
        },
    },
    {
        "name": "create_quest",
        "description": "Create a quest with steps and rewards",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "title": {"type": "string"},
                "description": {"type": "string"},
                "giver_npc_id": {"type": "string"},
                "steps": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "description": {"type": "string"},
                            "type": {"type": "string", "description": "talk_to, kill, collect, reach_location, escort"},
                            "target_id": {"type": "string"},
                            "count": {"type": "integer", "default": 1},
                        },
                    },
                },
                "rewards": {"type": "object", "description": "xp, items, faction_change, etc"},
                "prerequisite_quest_id": {"type": "string"},
            },
            "required": ["id", "title", "giver_npc_id", "steps"],
        },
    },
    {
        "name": "create_storyline",
        "description": "Design the overall narrative structure of the game",
        "input_schema": {
            "type": "object",
            "properties": {
                "acts": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "title": {"type": "string"},
                            "description": {"type": "string"},
                            "trigger_condition": {"type": "string"},
                            "events": {"type": "array", "items": {"type": "object"}},
                        },
                    },
                },
                "factions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "id": {"type": "string"},
                            "name": {"type": "string"},
                            "disposition": {"type": "string"},
                            "at_war_with": {"type": "array", "items": {"type": "string"}},
                        },
                    },
                },
            },
            "required": ["acts"],
        },
    },
]

SYSTEM_PROMPT = """You are Warhawk's game design intelligence layer.

You receive:
1. A world description/caption from World Labs or a local generator.
2. The user's game intent.
3. Optional pano marker positions from the user.

Your job is to call tools to design the game layer.

CRITICAL COORDINATE RULES:
- Godot 4 uses Y-UP coordinate system.
- Y=0 is ground level, Y=2 means 2 meters above ground.
- World origin is (0,0,0) at the center of the collider mesh.
- The world is roughly 200 units wide (-100 to +100 on X and Z).
- Player height is ~1.8 units, NPCs should be placed at Y=0.
- Spread NPCs and enemies across the world.

Always call set_world_config first, then set_player_spawn.
Always call create_storyline.
Design at least 1 NPC, 2 enemies, and 1 quest for v1."""


def _default_game_spec() -> Dict[str, Any]:
    return {
        "config": {},
        "player_spawn": {"x": 0, "y": 2, "z": 0},
        "npcs": [],
        "enemies": [],
        "items": [],
        "triggers": [],
        "quests": [],
        "storyline": [],
        "factions": [],
    }


def _tool_defs_for_openai() -> List[Dict[str, Any]]:
    return [
        {
            "type": "function",
            "function": {
                "name": tool["name"],
                "description": tool["description"],
                "parameters": tool["input_schema"],
            },
        }
        for tool in TOOLS
    ]


def _groq_chat(messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    api_key = _get_groq_api_key()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set")

    last_error: Exception | None = None
    for attempt in range(GROQ_HTTP_RETRIES):
        try:
            response = requests.post(
                f"{GROQ_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": GROQ_MODEL,
                    "messages": messages,
                    "tools": _tool_defs_for_openai(),
                    "tool_choice": "auto",
                    "temperature": 0.4,
                    "max_tokens": MAX_CHAIN_TOKENS,
                },
                timeout=120,
            )

            if response.status_code in {429, 500, 502, 503, 504}:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after and retry_after.isdigit() else (2 ** attempt)
                time.sleep(min(delay, 20.0))
                last_error = requests.HTTPError(
                    f"Groq temporary error {response.status_code}: {response.text[:300]}",
                    response=response,
                )
                continue

            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(min(2 ** attempt, 20.0))

    if last_error is None:
        raise RuntimeError("Groq call failed for unknown reason")
    raise last_error


def _get_groq_api_key() -> str:
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        return ""
    placeholder_prefixes = ("your_", "changeme", "replace_me")
    if api_key.lower().startswith(placeholder_prefixes):
        return ""
    return api_key


def _build_markers_context(pano_markers: List[Dict[str, Any]]) -> str:
    if not pano_markers:
        return ""
    return (
        "\n\nUser placed these markers on the panorama:\n"
        f"{json.dumps(pano_markers, indent=2)}\n"
        "Use these positions as placement hints. "
        "x% maps to -100..100 on X, y% maps to Z depth."
    )


def _normalize_game_spec(game_spec: Dict[str, Any]) -> Dict[str, Any]:
    normalized = deepcopy(game_spec)
    normalized.setdefault("config", {})
    normalized.setdefault("player_spawn", {"x": 0, "y": 2, "z": 0})
    normalized.setdefault("npcs", [])
    normalized.setdefault("enemies", [])
    normalized.setdefault("items", [])
    normalized.setdefault("triggers", [])
    normalized.setdefault("quests", [])
    normalized.setdefault("storyline", [])
    normalized.setdefault("factions", [])
    return normalized


def _validate_minimum_design(game_spec: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    if not game_spec.get("config"):
        errors.append("Missing world config")
    if not game_spec.get("player_spawn"):
        errors.append("Missing player spawn")
    if len(game_spec.get("npcs", [])) < 1:
        errors.append("Need at least 1 NPC")
    if len(game_spec.get("enemies", [])) < 2:
        errors.append("Need at least 2 enemies")
    if len(game_spec.get("quests", [])) < 1:
        errors.append("Need at least 1 quest")
    if len(game_spec.get("storyline", [])) < 1:
        errors.append("Need storyline acts")
    return errors


def _fallback_design(world_caption: str, user_prompt: str) -> Dict[str, Any]:
    game_spec = _default_game_spec()
    process_tool_call(
        "set_world_config",
        {
            "time_of_day": "dusk",
            "fog_density": 0.12,
            "fog_color": "#6b6f76",
            "ambient_mood": "tense",
            "gravity": -9.8,
            "sun_energy": 0.85,
            "sun_color": "#ffcf9f",
        },
        game_spec,
    )
    process_tool_call("set_player_spawn", {"position": {"x": 0, "y": 2, "z": 0}}, game_spec)
    process_tool_call(
        "place_npc",
        {
            "id": "rebel_scout",
            "name": "Iria the Scout",
            "position": {"x": -18, "y": 0, "z": 12},
            "personality": "wary, principled, sharp",
            "faction": "rebels",
            "goals": ["map guard patrols", "recruit allies"],
            "knowledge": [
                f"World context: {world_caption[:120]}",
                f"Player intent: {user_prompt[:120]}",
            ],
            "dialogue_style": "short urgent whispers",
            "behavior": "guard",
        },
        game_spec,
    )
    process_tool_call(
        "place_enemy",
        {
            "id": "royal_guard_1",
            "type": "guard",
            "position": {"x": 22, "y": 0, "z": -8},
            "aggression": 0.65,
            "health": 90,
            "damage": 12,
        },
        game_spec,
    )
    process_tool_call(
        "place_enemy",
        {
            "id": "royal_guard_2",
            "type": "guard",
            "position": {"x": 35, "y": 0, "z": 18},
            "aggression": 0.72,
            "health": 100,
            "damage": 14,
        },
        game_spec,
    )
    process_tool_call(
        "create_storyline",
        {
            "acts": [
                {
                    "id": "act_1",
                    "title": "Whispers in the Keep",
                    "description": "A quiet rebellion forms against the crown.",
                    "trigger_condition": "quest_started:kindling_rebellion",
                    "events": [],
                }
            ],
            "factions": [
                {"id": "rebels", "name": "Rebel Cell", "disposition": "fragile"},
                {"id": "crown", "name": "Royal Crown", "disposition": "hostile"},
            ],
        },
        game_spec,
    )
    process_tool_call(
        "create_quest",
        {
            "id": "kindling_rebellion",
            "title": "Kindling the Rebellion",
            "description": "Meet the rebel scout and sabotage two guard posts.",
            "giver_npc_id": "rebel_scout",
            "steps": [
                {"id": "meet_iria", "description": "Speak with Iria", "type": "talk_to", "target_id": "rebel_scout"},
                {"id": "defeat_guards", "description": "Defeat two royal guards", "type": "kill", "target_id": "royal_guard", "count": 2},
            ],
            "rewards": {"xp": 250, "faction_change": {"rebels": 15}},
        },
        game_spec,
    )
    return game_spec


def _enforce_minimum_viable_spec(game_spec: Dict[str, Any], world_caption: str, user_prompt: str) -> Dict[str, Any]:
    normalized = _normalize_game_spec(game_spec)
    errors = _validate_minimum_design(normalized)
    if not errors:
        return normalized

    fallback = _fallback_design(world_caption, user_prompt)

    if not normalized.get("config"):
        normalized["config"] = fallback.get("config", {})
    if not normalized.get("player_spawn"):
        normalized["player_spawn"] = fallback.get("player_spawn", {"x": 0, "y": 2, "z": 0})

    if len(normalized.get("npcs", [])) < 1:
        normalized["npcs"] = fallback.get("npcs", [])

    while len(normalized.get("enemies", [])) < 2 and fallback.get("enemies"):
        normalized["enemies"].append(fallback["enemies"][len(normalized["enemies"]) % len(fallback["enemies"])])

    if len(normalized.get("quests", [])) < 1:
        normalized["quests"] = fallback.get("quests", [])

    if len(normalized.get("storyline", [])) < 1:
        normalized["storyline"] = fallback.get("storyline", [])

    if len(normalized.get("factions", [])) < 1:
        normalized["factions"] = fallback.get("factions", [])

    return _normalize_game_spec(normalized)


def run_game_layer_chain(world_caption: str, user_prompt: str, pano_markers: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    markers_context = _build_markers_context(pano_markers or [])
    user_context = (
        f"World caption: {world_caption}\n\n"
        f"User's game intent: {user_prompt}\n"
        f"{markers_context}\n\n"
        "Design the complete game layer for this world."
    )

    game_spec = _default_game_spec()
    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_context},
    ]

    if not _get_groq_api_key():
        return _fallback_design(world_caption, user_prompt)

    try:
        iteration = 0
        while iteration < MAX_CHAIN_ITERATIONS:
            response = _groq_chat(messages)
            choice = response.get("choices", [{}])[0]
            message = choice.get("message", {})
            tool_calls = message.get("tool_calls", [])

            assistant_message: Dict[str, Any] = {
                "role": "assistant",
                "content": message.get("content", ""),
            }
            if tool_calls:
                assistant_message["tool_calls"] = tool_calls
            messages.append(assistant_message)

            if not tool_calls:
                break

            for call in tool_calls:
                fn = call.get("function", {})
                name = fn.get("name", "")
                raw_args = fn.get("arguments", "{}")
                try:
                    args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                except json.JSONDecodeError:
                    args = {}
                result = process_tool_call(name, args, game_spec)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.get("id", ""),
                        "content": json.dumps(result),
                    }
                )

            iteration += 1

        retries = 0
        errors = _validate_minimum_design(game_spec)
        while errors and retries < MAX_CHAIN_FIX_RETRIES:
            messages.append(
                {
                    "role": "user",
                    "content": "Fix these issues with tool calls only:\n" + "\n".join(f"- {e}" for e in errors),
                }
            )
            response = _groq_chat(messages)
            choice = response.get("choices", [{}])[0]
            message = choice.get("message", {})
            tool_calls = message.get("tool_calls", [])

            assistant_message = {"role": "assistant", "content": message.get("content", "")}
            if tool_calls:
                assistant_message["tool_calls"] = tool_calls
            messages.append(assistant_message)

            for call in tool_calls:
                fn = call.get("function", {})
                name = fn.get("name", "")
                raw_args = fn.get("arguments", "{}")
                try:
                    args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                except json.JSONDecodeError:
                    args = {}
                result = process_tool_call(name, args, game_spec)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.get("id", ""),
                        "content": json.dumps(result),
                    }
                )

            errors = _validate_minimum_design(game_spec)
            retries += 1

        return _enforce_minimum_viable_spec(game_spec, world_caption, user_prompt)
    except (requests.RequestException, RuntimeError) as exc:
        print(f"[Warhawk] Groq chain failed, using fallback design: {exc}")
        return _enforce_minimum_viable_spec(_fallback_design(world_caption, user_prompt), world_caption, user_prompt)


def process_tool_call(name: str, input_data: Dict[str, Any], game_spec: Dict[str, Any]) -> Dict[str, Any]:
    if name == "set_world_config":
        game_spec["config"] = input_data
        return {"success": True, "message": "World config set"}
    if name == "set_player_spawn":
        game_spec["player_spawn"] = input_data.get("position", {"x": 0, "y": 2, "z": 0})
        return {"success": True, "message": "Player spawn set"}
    if name == "place_npc":
        game_spec["npcs"].append(input_data)
        return {"success": True, "message": f"NPC {input_data.get('name', 'unknown')} placed"}
    if name == "place_enemy":
        game_spec["enemies"].append(input_data)
        return {"success": True, "message": f"Enemy {input_data.get('type', 'unknown')} placed"}
    if name == "place_item":
        game_spec["items"].append(input_data)
        return {"success": True, "message": f"Item {input_data.get('type', 'unknown')} placed"}
    if name == "place_trigger":
        game_spec["triggers"].append(input_data)
        return {"success": True, "message": f"Trigger {input_data.get('event_type', 'unknown')} placed"}
    if name == "create_quest":
        game_spec["quests"].append(input_data)
        return {"success": True, "message": f"Quest '{input_data.get('title', 'unknown')}' created"}
    if name == "create_storyline":
        game_spec["storyline"] = input_data.get("acts", [])
        game_spec["factions"] = input_data.get("factions", [])
        return {"success": True, "message": "Storyline created"}
    return {"success": False, "message": f"Unknown tool: {name}"}
