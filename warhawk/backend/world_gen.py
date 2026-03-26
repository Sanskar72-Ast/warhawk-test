from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Callable, Dict, Optional

import requests

BASE_URL = "https://api.worldlabs.ai/marble/v1"
DEFAULT_MODEL = "Marble 0.1-plus"
POLL_INTERVAL_SECONDS = 15


def _headers() -> Dict[str, str]:
    api_key = os.getenv("WORLDLABS_API_KEY", "")
    if not api_key:
        raise RuntimeError("WORLDLABS_API_KEY is not set")
    return {"WLT-Api-Key": api_key, "Content-Type": "application/json"}


def generate_world(prompt: str, world_name: str, model: str = DEFAULT_MODEL) -> Dict:
    response = requests.post(
        f"{BASE_URL}/worlds:generate",
        headers=_headers(),
        json={
            "display_name": world_name,
            "world_prompt": {"type": "text", "text_prompt": prompt},
            "model": model,
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


def poll_operation(operation_id: str, callback: Optional[Callable[[Dict], None]] = None) -> Dict:
    while True:
        response = requests.get(
            f"{BASE_URL}/operations/{operation_id}",
            headers=_headers(),
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()

        if callback:
            callback(data.get("metadata", {}).get("progress", {}))

        if data.get("done"):
            if data.get("error"):
                raise RuntimeError(f"World generation failed: {data['error']}")
            if "response" not in data:
                raise RuntimeError("World generation operation completed without response payload")
            return data["response"]

        time.sleep(POLL_INTERVAL_SECONDS)


def iterate_world(world_id: str, iteration_prompt: str, model: str = DEFAULT_MODEL) -> Dict:
    response = requests.post(
        f"{BASE_URL}/worlds:generate",
        headers=_headers(),
        json={
            "display_name": f"iteration_{world_id[:8]}",
            "world_prompt": {"type": "text", "text_prompt": iteration_prompt},
            "model": model,
            "base_world_id": world_id,
        },
        timeout=60,
    )
    response.raise_for_status()
    return response.json()


def _download_file(url: str, path: Path) -> None:
    response = requests.get(url, timeout=180)
    response.raise_for_status()
    path.write_bytes(response.content)


def _find_first_url_with_extension(payload, extension: str) -> Optional[str]:
    if isinstance(payload, str):
        if payload.lower().startswith("http") and payload.lower().split("?")[0].endswith(extension.lower()):
            return payload
        return None
    if isinstance(payload, dict):
        for value in payload.values():
            found = _find_first_url_with_extension(value, extension)
            if found:
                return found
    if isinstance(payload, list):
        for value in payload:
            found = _find_first_url_with_extension(value, extension)
            if found:
                return found
    return None


def download_assets(world: Dict, output_dir: str) -> Dict[str, str]:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    assets = world.get("assets", {})
    downloaded: Dict[str, str] = {}

    collider_url = assets.get("mesh", {}).get("collider_mesh_url")
    if collider_url:
        collider_path = output_path / "collider.glb"
        _download_file(collider_url, collider_path)
        downloaded["collider"] = str(collider_path)

    pano_url = assets.get("imagery", {}).get("pano_url")
    if pano_url:
        pano_path = output_path / "pano.jpg"
        _download_file(pano_url, pano_path)
        downloaded["pano"] = str(pano_path)

    splat_urls = assets.get("splats", {}).get("spz_urls", {})
    splat_url = splat_urls.get("500k") or splat_urls.get("full_res")
    if splat_url:
        splat_path = output_path / "world.spz"
        _download_file(splat_url, splat_path)
        downloaded["splat"] = str(splat_path)

    ply_url = _find_first_url_with_extension(assets.get("splats", {}), ".ply")
    if ply_url:
        ply_path = output_path / "world.ply"
        _download_file(ply_url, ply_path)
        downloaded["splat_ply"] = str(ply_path)

    downloaded["caption"] = assets.get("caption", "")
    downloaded["world_id"] = world.get("id", "")
    return downloaded
