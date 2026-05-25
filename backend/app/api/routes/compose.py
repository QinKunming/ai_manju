"""
Video Compose API Routes
"""
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.video_composer import video_composer
from app.services.subtitle_service import subtitle_service
from app.services.story_planner import story_cache

router = APIRouter(prefix="/compose", tags=["compose"])


class ComposeRequest(BaseModel):
    story_id: str
    subtitle_enabled: bool = True
    bgm_enabled: bool = True


@router.post("/video")
async def compose_video(request: ComposeRequest):
    """
    Compose final video from generated shots

    This is typically called automatically after video generation,
    but can also be triggered manually.
    """
    story = story_cache.get(request.story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    # Collect video paths from completed shots
    video_paths = []
    audio_paths = []
    transitions = []

    for shot in story.get("shots", []):
        if shot.get("video_path"):
            video_paths.append(shot["video_path"])
        if shot.get("audio_path"):
            audio_paths.append(shot["audio_path"])
        transitions.append(shot.get("transition", "淡入淡出"))

    if not video_paths:
        raise HTTPException(status_code=400, detail="No completed shots to compose")

    # Generate subtitles if enabled
    subtitle_path = None
    if request.subtitle_enabled:
        subtitle_path = subtitle_service.generate_srt(story.get("shots", []))

    # Compose video
    try:
        result = await video_composer.compose(
            video_paths=video_paths,
            audio_paths=audio_paths,
            subtitle_path=subtitle_path,
            transitions=transitions,
            bgm_path=None  # BGM would be added here if generated
        )

        # Update story with final video path
        story["final_video_path"] = result.get("output_path")
        story_cache.save(request.story_id, story)

        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/subtitles")
async def generate_subtitles(story_id: str):
    """Generate subtitles for a story"""
    story = story_cache.get(story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    subtitle_path = subtitle_service.generate_srt(story.get("shots", []))

    return {
        "success": True,
        "data": {
            "subtitle_path": subtitle_path
        }
    }
