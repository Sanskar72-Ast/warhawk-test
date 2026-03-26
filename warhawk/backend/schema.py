from __future__ import annotations

from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class Position(BaseModel):
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0


class TimeOfDay(str, Enum):
    dawn = "dawn"
    day = "day"
    dusk = "dusk"
    night = "night"


class Behavior(str, Enum):
    patrol = "patrol"
    idle = "idle"
    guard = "guard"
    wander = "wander"
    aggressive = "aggressive"


class NPCSpec(BaseModel):
    id: str
    name: str
    position: Position
    personality: str
    faction: str = "neutral"
    goals: List[str] = Field(default_factory=list)
    knowledge: List[str] = Field(default_factory=list)
    schedule: Dict = Field(default_factory=dict)
    dialogue_style: str = ""
    behavior: Behavior = Behavior.idle
    patrol_points: List[Position] = Field(default_factory=list)
    detection_radius: float = 10.0
    inworld_character_id: Optional[str] = None
    mesh_prompt: Optional[str] = None
    mesh_url: Optional[str] = None


class EnemySpec(BaseModel):
    id: str
    type: str
    position: Position
    aggression: float = 0.7
    health: int = 100
    damage: int = 10
    patrol_path: List[Position] = Field(default_factory=list)
    detection_radius: float = 15.0
    attack_radius: float = 2.0
    faction: str = "hostile"
    mesh_prompt: Optional[str] = None
    mesh_url: Optional[str] = None


class ItemSpec(BaseModel):
    id: str
    type: str
    position: Position
    properties: Dict = Field(default_factory=dict)
    mesh_prompt: Optional[str] = None
    mesh_url: Optional[str] = None


class TriggerSpec(BaseModel):
    id: str
    position: Position
    radius: float = 5.0
    event_type: str
    event_data: Dict = Field(default_factory=dict)
    one_shot: bool = True


class QuestStep(BaseModel):
    id: str
    description: str
    type: str
    target_id: Optional[str] = None
    position: Optional[Position] = None
    count: int = 1


class QuestSpec(BaseModel):
    id: str
    title: str
    description: str
    giver_npc_id: str
    steps: List[QuestStep] = Field(default_factory=list)
    rewards: Dict = Field(default_factory=dict)
    prerequisite_quest_id: Optional[str] = None


class StoryAct(BaseModel):
    id: str
    title: str
    description: str
    trigger_condition: str
    events: List[Dict] = Field(default_factory=list)


class WorldConfig(BaseModel):
    time_of_day: TimeOfDay = TimeOfDay.day
    fog_density: float = 0.1
    fog_color: str = "#aaaaaa"
    ambient_mood: str = "neutral"
    gravity: float = -9.8
    sun_energy: float = 1.0
    sun_color: str = "#ffffff"


class TerrainData(BaseModel):
    collider_mesh_url: str
    splat_url: str
    pano_url: str
    caption: str
    world_labs_id: str


class WorldMeta(BaseModel):
    title: str
    genre: str
    tone: str
    prompt: str
    world_id: str


class WorldSpec(BaseModel):
    schema_version: str = "1.0"
    meta: WorldMeta
    terrain: TerrainData
    config: WorldConfig = Field(default_factory=WorldConfig)
    player_spawn: Position = Field(default_factory=lambda: Position(x=0, y=2, z=0))
    npcs: List[NPCSpec] = Field(default_factory=list)
    enemies: List[EnemySpec] = Field(default_factory=list)
    items: List[ItemSpec] = Field(default_factory=list)
    triggers: List[TriggerSpec] = Field(default_factory=list)
    quests: List[QuestSpec] = Field(default_factory=list)
    storyline: List[StoryAct] = Field(default_factory=list)
    factions: List[Dict] = Field(default_factory=list)
