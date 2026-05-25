"""
Video Generation API Routes
"""
import os
import uuid
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from app.services.story_planner import story_cache
from app.services.task_store import task_store
from app.services.video_pipeline import VideoPipeline
from app.core.config import get_settings

router = APIRouter(prefix="/video", tags=["video"])

SETTINGS = get_settings()


class VideoGenerateRequest(BaseModel):
    story_id: str
    provider: Optional[str] = None
    character_ref_url: Optional[str] = None
    # Video model
    video_api_key: Optional[str] = None
    video_base_url: Optional[str] = None
    video_model_id: Optional[str] = None
    # Image model (independent)
    image_api_key: Optional[str] = None
    image_base_url: Optional[str] = None
    image_model_id: Optional[str] = None
    # TTS model
    tts_api_key: Optional[str] = None
    tts_base_url: Optional[str] = None
    tts_model_id: Optional[str] = None
    tts_voice: Optional[str] = None
    # LLM
    llm_provider: Optional[str] = None
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None
    llm_base_url: Optional[str] = None
    refine_prompts: bool = False
    bgm_path: Optional[str] = None


class TaskStatus(BaseModel):
    id: str
    story_id: str
    status: str
    progress: int
    current_step: str
    shot_progress: dict
    video_paths: List[str]
    final_video_path: Optional[str] = None
    error: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None


@router.post("/generate")
async def generate_video(
    request: VideoGenerateRequest,
    background_tasks: BackgroundTasks
):
    """Start video generation task"""
    story = story_cache.get(request.story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    task_id = str(uuid.uuid4())
    task = TaskStatus(
        id=task_id,
        story_id=request.story_id,
        status="running",
        progress=0,
        current_step="planning",
        shot_progress={"completed": 0, "total": len(story.get("shots", []))},
        video_paths=[],
        created_at=datetime.now().isoformat()
    )
    task_store.create(task_id, task.dict())

    background_tasks.add_task(
        _run_pipeline,
        task_id,
        request.story_id,
        request.provider,
        request.character_ref_url,
        request.video_api_key,
        request.video_base_url,
        request.video_model_id,
        request.image_api_key,
        request.image_base_url,
        request.image_model_id,
        request.tts_api_key,
        request.tts_base_url,
        request.tts_model_id,
        request.tts_voice,
        request.llm_provider,
        request.llm_api_key,
        request.llm_model,
        request.llm_base_url,
        request.refine_prompts,
        request.bgm_path,
    )

    return {
        "success": True,
        "data": task.dict()
    }


async def _run_pipeline(
    task_id: str,
    story_id: str,
    provider: Optional[str],
    character_ref_url: Optional[str] = None,
    video_api_key: Optional[str] = None,
    video_base_url: Optional[str] = None,
    video_model_id: Optional[str] = None,
    image_api_key: Optional[str] = None,
    image_base_url: Optional[str] = None,
    image_model_id: Optional[str] = None,
    tts_api_key: Optional[str] = None,
    tts_base_url: Optional[str] = None,
    tts_model_id: Optional[str] = None,
    tts_voice: Optional[str] = None,
    llm_provider: Optional[str] = None,
    llm_api_key: Optional[str] = None,
    llm_model: Optional[str] = None,
    llm_base_url: Optional[str] = None,
    refine_prompts: bool = False,
    bgm_path: Optional[str] = None,
):
    """Entry point for background video generation — delegates to VideoPipeline."""
    pipeline = VideoPipeline()
    await pipeline.run(
        task_id=task_id,
        story_id=story_id,
        provider=provider,
        character_ref_url=character_ref_url,
        video_api_key=video_api_key,
        video_base_url=video_base_url,
        video_model_id=video_model_id,
        image_api_key=image_api_key,
        image_base_url=image_base_url,
        image_model_id=image_model_id,
        tts_api_key=tts_api_key,
        tts_base_url=tts_base_url,
        tts_model_id=tts_model_id,
        tts_voice=tts_voice,
        llm_provider=llm_provider,
        llm_api_key=llm_api_key,
        llm_model=llm_model,
        llm_base_url=llm_base_url,
        refine_prompts=refine_prompts,
        bgm_path=bgm_path,
    )


@router.get("/task/{task_id}")
async def get_task_status(task_id: str):
    """Get video generation task status"""
    task_data = task_store.get(task_id)
    if not task_data:
        raise HTTPException(status_code=404, detail="Task not found")

    return {
        "success": True,
        "data": task_data
    }


@router.get("/download/{story_id}")
async def download_video(story_id: str):
    """Download the final generated video"""
    story = story_cache.get(story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    video_path = story.get("final_video_path")
    if not video_path or not os.path.exists(video_path):
        raise HTTPException(status_code=404, detail="Video not found")

    from fastapi.responses import FileResponse
    return FileResponse(
        video_path,
        media_type="video/mp4",
        filename=os.path.basename(video_path)
    )
