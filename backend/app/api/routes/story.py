"""
Story API Routes
"""
import traceback
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List

from app.services.story_planner import StoryPlanner, story_cache
from app.services.shot_generator import shot_generator
from app.core.llm import create_llm_client
from app.core.config import get_settings

router = APIRouter(prefix="/story", tags=["story"])

SETTINGS = get_settings()


class StoryPlanRequest(BaseModel):
    theme: str
    style: str = "二次元动漫"
    duration: int = 180
    genre_preference: Optional[str] = None
    # LLM config overrides from frontend
    llm_provider: Optional[str] = None
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None
    llm_base_url: Optional[str] = None


class ShotUpdateRequest(BaseModel):
    dialogue: Optional[str] = None
    narration: Optional[str] = None
    visual_prompt: Optional[str] = None
    video_prompt: Optional[str] = None
    duration: Optional[int] = None


@router.post("/plan")
async def plan_story(request: StoryPlanRequest):
    """
    Plan a new story from theme.

    Accepts optional LLM config overrides from frontend.
    """
    try:
        print(f"[StoryPlan] theme: {request.theme[:30]}...")

        # Use frontend overrides or fall back to server config
        provider = request.llm_provider or SETTINGS.LLM_PROVIDER
        api_key = request.llm_api_key or (
            SETTINGS.ANTHROPIC_API_KEY if provider == "anthropic" else SETTINGS.LLM_API_KEY
        )
        model = request.llm_model or (
            SETTINGS.ANTHROPIC_MODEL if provider == "anthropic" else SETTINGS.LLM_MODEL
        )
        base_url = request.llm_base_url or (
            None if provider == "anthropic" else (SETTINGS.LLM_BASE_URL if SETTINGS.LLM_BASE_URL else None)
        )

        print(f"[StoryPlan] LLM: provider={provider}, model={model}, base_url={base_url}")
        print(f"[StoryPlan] Frontend overrides: llm_provider={request.llm_provider}, "
              f"has_api_key={bool(request.llm_api_key)}, llm_model={request.llm_model}, "
              f"llm_base_url={request.llm_base_url}")

        llm_client = create_llm_client(provider, api_key, model, base_url)

        # Plan story
        planner = StoryPlanner(llm_client)
        story = await planner.plan(
            theme=request.theme,
            style=request.style,
            duration=request.duration
        )

        # Apply smooth transitions
        if "shots" in story:
            story["shots"] = shot_generator.ensure_smooth_transitions(
                story["shots"],
                story.get("characters", [])
            )

        # Cache the story
        story_cache.save(story["id"], story)

        return {
            "success": True,
            "data": story,
            "message": "Story planned successfully"
        }

    except Exception as e:
        print(f"[ERROR] plan_story failed: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {str(e)}")


@router.get("/{story_id}")
async def get_story(story_id: str):
    """Get story by ID"""
    story = story_cache.get(story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    return {
        "success": True,
        "data": story
    }


@router.get("/")
async def list_stories():
    """List all stories"""
    stories = story_cache.list_all()
    return {
        "success": True,
        "data": stories
    }


@router.delete("/{story_id}")
async def delete_story(story_id: str):
    """Delete a story"""
    story_cache.delete(story_id)
    return {
        "success": True,
        "message": "Story deleted"
    }


@router.post("/{story_id}/shots/{shot_id}/regenerate")
async def regenerate_shot_prompts(story_id: str, shot_id: int):
    """Regenerate prompts for a specific shot"""
    result = shot_generator.regenerate_shot_prompts(story_id, shot_id)

    if not result:
        raise HTTPException(status_code=404, detail="Story or shot not found")

    return {
        "success": True,
        "data": {
            "visual_prompt": result[0],
            "video_prompt": result[1]
        }
    }


@router.put("/{story_id}/shots/{shot_id}")
async def update_shot(story_id: str, shot_id: int, update: ShotUpdateRequest):
    """Update shot fields: dialogue, narration, visual_prompt, video_prompt, duration"""
    story = story_cache.get(story_id)
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")

    shots = story.get("shots", [])
    shot = next((s for s in shots if isinstance(s, dict) and s.get("id") == shot_id), None)
    if not shot:
        raise HTTPException(status_code=404, detail="Shot not found")

    # Update only provided fields
    if update.dialogue is not None:
        shot["dialogue"] = update.dialogue
    if update.narration is not None:
        shot["narration"] = update.narration
    if update.visual_prompt is not None:
        shot["visual_prompt"] = update.visual_prompt
    if update.video_prompt is not None:
        shot["video_prompt"] = update.video_prompt
    if update.duration is not None:
        shot["duration"] = update.duration

    story_cache.save(story_id, story)

    return {
        "success": True,
        "data": shot
    }
