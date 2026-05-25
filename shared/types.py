"""
Shared type definitions for AI Manga Drama
"""
from typing import Literal, Optional
from pydantic import BaseModel


class VisualAnchor(BaseModel):
    facial_features: str
    hair: str
    clothing: str
    body_type: str
    accessories: Optional[str] = None
    color_palette: list[str]


class Character(BaseModel):
    id: str
    name: str
    role: Literal["主角", "配角", "反派", "路人"]
    visual_anchor: VisualAnchor
    personality: str
    backstory: Optional[str] = None
    voice_id: str
    emotion_expressions: dict[str, str] = {}


class SceneAnchor(BaseModel):
    architecture: str
    environment: str
    color_palette: list[str]
    props: list[str]


class LightingConfig(BaseModel):
    type: Literal["日光", "月光", "烛光", "灯光"]
    direction: str
    color: str


class Scene(BaseModel):
    id: str
    name: str
    location: str
    visual_anchor: SceneAnchor
    lighting: LightingConfig
    mood: str
    camera_angles: list[str]


class Shot(BaseModel):
    id: int
    shot_type: Literal["远景", "全景", "中景", "近景", "特写", "空镜"]
    scene_id: str
    character_ids: list[str]
    visual_prompt: str
    video_prompt: str
    dialogue: Optional[str] = None
    narration: Optional[str] = None
    sound_effects: list[str] = []
    duration: int
    transition: Literal["切入", "淡入淡出", "叠化", "推镜头", "拉镜头", "旋转"]
    status: Literal["pending", "generating", "completed", "failed"] = "pending"
    video_path: Optional[str] = None
    audio_path: Optional[str] = None


class BGMConfig(BaseModel):
    mood: str
    bpm: Optional[int] = None
    loop: bool = True
    fade_in: int = 2
    fade_out: int = 2


class StoryConfig(BaseModel):
    id: str
    title: str
    theme: str
    genre: str
    tone: str
    style: str
    duration: int
    created_at: str
    characters: list[Character]
    scenes: list[Scene]
    shots: list[Shot]
    bgm: Optional[BGMConfig] = None


class GenerationTask(BaseModel):
    id: str
    story_id: str
    status: Literal["pending", "running", "completed", "failed"]
    progress: int
    current_step: Literal[
        "planning", "shots", "video", "tts", "bgm", "composing", "subtitles"
    ]
    shot_progress: dict[str, int]
    video_paths: list[str] = []
    final_video_path: Optional[str] = None
    error: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None
