from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Dict, Optional

import requests

MESHY_BASE_URL = "https://api.meshy.ai/openapi/v2"
POLL_INTERVAL_SECONDS = 8
MAX_POLLS = 60


def _headers() -> Dict[str, str]:
    api_key = os.getenv("MESHY_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("MESHY_API_KEY is not set")
    return {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}


def request_mesh_generation(prompt: str, name_hint: str = "asset") -> str:
    response = requests.post(
        f"{MESHY_BASE_URL}/text-to-3d",
        headers=_headers(),
        json={
            "prompt": prompt,
            "art_style": "realistic",
            "negative_prompt": "low poly, cartoon, blurry",
            "name": name_hint,
        },
        timeout=60,
    )
    response.raise_for_status()
    payload = response.json()
    task_id = payload.get("result") or payload.get("id") or payload.get("task_id")
    if not task_id:
        raise RuntimeError(f"Unexpected Meshy response payload: {payload}")
    return str(task_id)


def poll_mesh_generation(task_id: str) -> Dict:
    for _ in range(MAX_POLLS):
        response = requests.get(f"{MESHY_BASE_URL}/text-to-3d/{task_id}", headers=_headers(), timeout=60)
        response.raise_for_status()
        payload = response.json()
        status = str(payload.get("status", "")).lower()
        if status in {"succeeded", "success", "completed"}:
            return payload
        if status in {"failed", "error", "canceled"}:
            raise RuntimeError(f"Meshy task failed: {payload}")
        time.sleep(POLL_INTERVAL_SECONDS)
    raise TimeoutError(f"Meshy task timed out: {task_id}")


def extract_glb_url(payload: Dict) -> Optional[str]:
    # Meshy payload shape can vary by model version.
    candidates = [
        payload.get("model_urls", {}).get("glb"),
        payload.get("result", {}).get("model_urls", {}).get("glb") if isinstance(payload.get("result"), dict) else None,
        payload.get("outputs", {}).get("glb"),
    ]
    for candidate in candidates:
        if candidate:
            return str(candidate)
    return None


def download_mesh(url: str, output_path: Path) -> str:
    response = requests.get(url, timeout=180)
    response.raise_for_status()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(response.content)
    return str(output_path)


def attach_mesh_assets(game_spec: Dict, output_dir: str) -> Dict:
    api_key = os.getenv("MESHY_API_KEY", "").strip()
    if api_key.lower().startswith(("your_", "changeme", "replace_me")):
        return game_spec
    if not api_key:
        return game_spec

    asset_dir = Path(output_dir) / "generated_assets"
    asset_dir.mkdir(parents=True, exist_ok=True)

    def _hydrate(collection_key: str, prompt_key: str = "mesh_prompt") -> None:
        collection = game_spec.get(collection_key, [])
        for entry in collection:
            if entry.get("mesh_url"):
                continue
            prompt = entry.get(prompt_key)
            if not prompt:
                continue
            entry_id = entry.get("id", f"{collection_key}_asset")
            try:
                task_id = request_mesh_generation(prompt, name_hint=str(entry_id))
                payload = poll_mesh_generation(task_id)
                glb_url = extract_glb_url(payload)
                if not glb_url:
                    continue
                local_path = download_mesh(glb_url, asset_dir / f"{entry_id}.glb")
                entry["mesh_url"] = local_path
            except Exception:
                # Skip asset failures for V1; game-layer build should still complete.
                continue

    _hydrate("npcs")
    _hydrate("enemies")
    _hydrate("items")
    return game_spec
