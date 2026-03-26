from __future__ import annotations

import os
from typing import Dict

import requests

INWORLD_BASE_URL = "https://api.inworld.ai/v1"


def _headers() -> Dict[str, str]:
    api_key = os.getenv("INWORLD_API_KEY", "")
    if not api_key:
        raise RuntimeError("INWORLD_API_KEY is not set")
    return {"Authorization": f"Basic {api_key}", "Content-Type": "application/json"}


def _create_inworld_character_stub(npc: Dict) -> str:
    # Inworld provisioning APIs vary across account tiers/workspaces.
    # We keep the engine deterministic by using a stable fallback id when direct creation is unavailable.
    return npc.get("id", "npc")


def sync_npcs_with_inworld(game_spec: Dict) -> Dict:
    if not os.getenv("INWORLD_API_KEY"):
        return game_spec

    for npc in game_spec.get("npcs", []):
        if npc.get("inworld_character_id"):
            continue
        npc["inworld_character_id"] = _create_inworld_character_stub(npc)
    return game_spec


def proxy_inworld_chat(character_id: str, text: str, session_id: str = "") -> Dict:
    payload = {"text": text, "character": character_id, "session_id": session_id}
    response = requests.post(
        f"{INWORLD_BASE_URL}/characters/{character_id}:sendText",
        headers=_headers(),
        json=payload,
        timeout=60,
    )
    response.raise_for_status()
    return response.json()
