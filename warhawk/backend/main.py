from __future__ import annotations

import json
import uuid
import zipfile
from pathlib import Path
from typing import Dict, List, Optional

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from asset_pipeline import attach_mesh_assets
from chain import run_game_layer_chain
from godot_builder import build_godot_project
from npc import proxy_inworld_chat, sync_npcs_with_inworld
from schema import TerrainData, WorldMeta, WorldSpec
from world_gen import download_assets, generate_world, iterate_world, poll_operation

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent

app = FastAPI(title="Warhawk Engine API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

OUTPUTS_DIR = PROJECT_ROOT / "outputs"
OUTPUTS_DIR.mkdir(exist_ok=True)

# In-memory job store for V1.
jobs: Dict[str, Dict] = {}


def _as_str(value, default: str = "") -> str:
    if value is None:
        return default
    return str(value)


def _pano_percent_to_world(marker: Dict) -> Dict[str, float]:
    x_percent = float(marker.get("x_percent", 50.0))
    y_percent = float(marker.get("y_percent", 50.0))
    world_x = ((x_percent / 100.0) * 200.0) - 100.0
    world_z = ((y_percent / 100.0) * 200.0) - 100.0
    return {"x": round(world_x, 2), "y": 0.0, "z": round(world_z, 2)}


def _apply_marker_overrides(game_spec: Dict, markers: List[Dict]) -> Dict:
    game_spec.setdefault("npcs", [])
    game_spec.setdefault("enemies", [])
    game_spec.setdefault("items", [])
    game_spec.setdefault("player_spawn", {"x": 0, "y": 2, "z": 0})

    existing_enemy_ids = {e.get("id") for e in game_spec.get("enemies", [])}
    existing_npc_ids = {n.get("id") for n in game_spec.get("npcs", [])}
    existing_item_ids = {i.get("id") for i in game_spec.get("items", [])}

    for idx, marker in enumerate(markers):
        marker_type = _as_str(marker.get("marker_type", ""))
        marker_id = _as_str(marker.get("id", f"marker_{idx + 1}"), f"marker_{idx + 1}")
        pos = _pano_percent_to_world(marker)

        if marker_type == "player_spawn":
            game_spec["player_spawn"] = {"x": pos["x"], "y": 2.0, "z": pos["z"]}
            continue

        if marker_type == "boss":
            enemy_id = f"boss_{marker_id}"
            if enemy_id not in existing_enemy_ids:
                game_spec["enemies"].append(
                    {
                        "id": enemy_id,
                        "type": "boss",
                        "position": pos,
                        "aggression": 0.9,
                        "health": 350,
                        "damage": 28,
                        "detection_radius": 20.0,
                        "attack_radius": 3.0,
                        "mesh_prompt": "intimidating fantasy boss, high detail armor and silhouette",
                    }
                )
                existing_enemy_ids.add(enemy_id)
            continue

        if marker_type == "npc":
            npc_id = f"npc_{marker_id}"
            if npc_id not in existing_npc_ids:
                game_spec["npcs"].append(
                    {
                        "id": npc_id,
                        "name": f"NPC {idx + 1}",
                        "position": pos,
                        "personality": "grounded, alert, adaptive",
                        "faction": "neutral",
                        "goals": ["survive the conflict", "help the player"],
                        "knowledge": ["Knows local rumors and nearby threats."],
                        "dialogue_style": "clear and direct",
                        "behavior": "idle",
                        "detection_radius": 10.0,
                    }
                )
                existing_npc_ids.add(npc_id)
            continue

        if marker_type == "item":
            item_id = f"item_{marker_id}"
            if item_id not in existing_item_ids:
                game_spec["items"].append(
                    {
                        "id": item_id,
                        "type": "treasure",
                        "position": pos,
                        "properties": {"value": 100},
                    }
                )
                existing_item_ids.add(item_id)

    return game_spec


class GenerateWorldRequest(BaseModel):
    prompt: str
    world_name: str
    model: str = "Marble 0.1-plus"


class BuildGameLayerRequest(BaseModel):
    world_id: str
    user_prompt: str
    pano_markers: List[dict] = []
    generate_meshes: bool = True


class IterateWorldRequest(BaseModel):
    world_id: str
    iteration_prompt: str


class BuildProjectRequest(BaseModel):
    world_id: str


class InworldChatRequest(BaseModel):
    character_id: str
    text: str
    session_id: str = ""


@app.post("/generate-world")
async def generate_world_endpoint(request: GenerateWorldRequest, background_tasks: BackgroundTasks):
    world_id = str(uuid.uuid4())
    jobs[world_id] = {
        "status": "generating",
        "progress": 0,
        "message": "starting generation...",
        "prompt": request.prompt,
        "world_name": request.world_name,
        "model": request.model,
    }

    output_dir = OUTPUTS_DIR / world_id
    output_dir.mkdir(exist_ok=True)

    background_tasks.add_task(
        run_world_generation,
        world_id,
        request.prompt,
        request.world_name,
        request.model,
        str(output_dir),
    )
    return {"world_id": world_id, "status": "generating"}


def run_world_generation(world_id: str, prompt: str, world_name: str, model: str, output_dir: str) -> None:
    try:
        def progress_callback(progress_data: Dict) -> None:
            message = progress_data.get("description", "generating...")
            jobs[world_id]["message"] = message

        operation = generate_world(prompt, world_name, model)
        operation_id = operation.get("operation_id") or operation.get("id")
        if not operation_id:
            raise RuntimeError(f"World Labs did not return an operation id: {operation}")
        jobs[world_id]["operation_id"] = operation_id

        world = poll_operation(operation_id, progress_callback)
        assets = download_assets(world, output_dir)

        jobs[world_id].update(
            {
                "status": "ready",
                "progress": 100,
                "assets": assets,
                "world_labs_id": _as_str(world.get("id")),
                "caption": _as_str(assets.get("caption", "")),
                "pano_url": f"/outputs/{world_id}/pano.jpg",
            }
        )
    except Exception as exc:
        jobs[world_id] = {"status": "error", "message": str(exc)}


@app.get("/world-status/{world_id}")
async def get_world_status(world_id: str):
    if world_id not in jobs:
        raise HTTPException(status_code=404, detail="World not found")
    return jobs[world_id]


@app.post("/iterate-world")
async def iterate_world_endpoint(request: IterateWorldRequest, background_tasks: BackgroundTasks):
    if request.world_id not in jobs:
        raise HTTPException(status_code=404, detail="World not found")

    parent = jobs[request.world_id]
    prompt = parent.get("prompt", "")
    world_name = parent.get("world_name", "warhawk_world")
    model = parent.get("model", "Marble 0.1-plus")

    new_world_id = str(uuid.uuid4())
    jobs[new_world_id] = {
        "status": "generating",
        "progress": 0,
        "message": "starting iteration...",
        "prompt": prompt + "\n" + request.iteration_prompt,
        "world_name": world_name + "_iterated",
        "model": model,
        "parent_world_id": request.world_id,
    }

    output_dir = OUTPUTS_DIR / new_world_id
    output_dir.mkdir(exist_ok=True)

    background_tasks.add_task(
        run_world_iteration,
        new_world_id,
        _as_str(parent.get("world_labs_id", "")),
        request.iteration_prompt,
        model,
        str(output_dir),
    )

    return {"world_id": new_world_id, "status": "generating"}


def run_world_iteration(world_id: str, base_world_labs_id: str, iteration_prompt: str, model: str, output_dir: str) -> None:
    try:
        def progress_callback(progress_data: Dict) -> None:
            message = progress_data.get("description", "iterating...")
            jobs[world_id]["message"] = message

        operation = iterate_world(base_world_labs_id, iteration_prompt, model)
        operation_id = operation.get("operation_id") or operation.get("id")
        if not operation_id:
            raise RuntimeError(f"World Labs did not return an operation id for iteration: {operation}")
        jobs[world_id]["operation_id"] = operation_id

        world = poll_operation(operation_id, progress_callback)
        assets = download_assets(world, output_dir)

        jobs[world_id].update(
            {
                "status": "ready",
                "progress": 100,
                "assets": assets,
                "world_labs_id": _as_str(world.get("id")),
                "caption": _as_str(assets.get("caption", "")),
                "pano_url": f"/outputs/{world_id}/pano.jpg",
            }
        )
    except Exception as exc:
        jobs[world_id] = {"status": "error", "message": str(exc)}


@app.post("/build-game-layer")
async def build_game_layer(request: BuildGameLayerRequest):
    if request.world_id not in jobs:
        raise HTTPException(status_code=404, detail="World not found")

    try:
        job = jobs[request.world_id]
        caption = job.get("caption", "a 3D world")

        game_spec = run_game_layer_chain(caption, request.user_prompt, request.pano_markers)
        game_spec = _apply_marker_overrides(game_spec, request.pano_markers)
        game_spec = sync_npcs_with_inworld(game_spec)
        if request.generate_meshes:
            game_spec = attach_mesh_assets(game_spec, str(OUTPUTS_DIR / request.world_id))

        jobs[request.world_id]["game_spec"] = game_spec
        return {"world_id": request.world_id, "game_spec": game_spec}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"build-game-layer failed: {exc}")


@app.post("/build-godot-project")
async def build_godot_project_endpoint(request: BuildProjectRequest):
    world_id = request.world_id
    if world_id not in jobs:
        raise HTTPException(status_code=404, detail="World not found")

    try:
        job = jobs[world_id]
        game_spec = job.get("game_spec", {})
        assets = job.get("assets", {}) or {}
        caption = _as_str(job.get("caption", ""))

        world_spec = WorldSpec(
            meta=WorldMeta(
                title=_as_str(job.get("world_name", "Warhawk World"), "Warhawk World"),
                genre="action_rpg",
                tone=caption[:100],
                prompt=_as_str(job.get("prompt", "")),
                world_id=world_id,
            ),
            terrain=TerrainData(
                collider_mesh_url=_as_str(assets.get("collider", "")),
                splat_url=_as_str(assets.get("splat", "")),
                pano_url=_as_str(assets.get("pano", "")),
                caption=caption,
                world_labs_id=_as_str(job.get("world_labs_id", "")),
            ),
            **game_spec,
        )

        output_world_dir = OUTPUTS_DIR / world_id
        output_world_dir.mkdir(parents=True, exist_ok=True)
        output_dir = str(output_world_dir)
        (output_world_dir / "world_spec.json").write_text(
            world_spec.model_dump_json(indent=2) if hasattr(world_spec, "model_dump_json") else world_spec.json(indent=2),
            encoding="utf-8",
        )

        godot_project_path = build_godot_project(world_spec, output_dir, assets)
        jobs[world_id]["godot_project_path"] = godot_project_path

        return {"world_id": world_id, "godot_project_path": godot_project_path}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"build-godot-project failed: {exc}")


@app.post("/npc/inworld/chat")
async def inworld_chat_proxy(request: InworldChatRequest):
    try:
        payload = proxy_inworld_chat(request.character_id, request.text, request.session_id)
        return payload
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/download/{world_id}")
async def download_project(world_id: str):
    project_path = OUTPUTS_DIR / world_id / "godot_project"
    if not project_path.exists():
        raise HTTPException(status_code=404, detail="Project not built yet")

    zip_path = OUTPUTS_DIR / world_id / "warhawk_project.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in project_path.rglob("*"):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(project_path))

    return FileResponse(zip_path, filename=f"warhawk_{world_id[:8]}.zip")


app.mount("/outputs", StaticFiles(directory=str(OUTPUTS_DIR)), name="outputs")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
