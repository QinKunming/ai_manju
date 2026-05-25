"""
TTS API Routes
"""
import os
import uuid
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel
from typing import Optional, List

from app.services.tts_service import tts_service, bgm_service
from app.core.config import get_settings

router = APIRouter(prefix="/tts", tags=["tts"])

SETTINGS = get_settings()


class TTSRequest(BaseModel):
    text: str
    voice_id: str = "female_youth_01"
    speed: float = 1.0
    pitch: float = 0.0


class TTSResponse(BaseModel):
    success: bool
    audio_path: Optional[str] = None
    duration: float = 0.0
    text: str


class BatchTTSRequest(BaseModel):
    texts: List[str]
    voice_id: str = "female_youth_01"


class BGMRequest(BaseModel):
    mood: str = "轻松"
    duration: int = 180
    bpm: Optional[int] = None


# BGM preset data
BGM_PRESETS = [
    {"id": "relaxed", "name": "轻松舒缓", "mood": "温馨", "path": ""},
    {"id": "tense", "name": "紧张悬疑", "mood": "紧张", "path": ""},
    {"id": "romantic", "name": "浪漫温馨", "mood": "浪漫", "path": ""},
    {"id": "epic", "name": "史诗壮阔", "mood": "热血", "path": ""},
]


@router.post("/synthesize")
async def synthesize_speech(request: TTSRequest):
    """Synthesize speech from text"""
    try:
        result = await tts_service.synthesize(
            text=request.text,
            voice_id=request.voice_id,
            speed=request.speed,
            pitch=request.pitch
        )

        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch")
async def batch_synthesize(request: BatchTTSRequest):
    """Batch synthesize multiple texts"""
    try:
        results = await tts_service.batch_synthesize(
            texts=request.texts,
            voice_id=request.voice_id
        )

        return {
            "success": True,
            "data": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bgm/generate")
async def generate_bgm(request: BGMRequest):
    """Generate background music"""
    try:
        result = await bgm_service.generate_bgm(
            mood=request.mood,
            duration=request.duration,
            bpm=request.bpm
        )

        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bgm/upload")
async def upload_bgm(file: UploadFile = File(...)):
    """Upload a BGM file"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    # Validate file type
    allowed_types = {"audio/mpeg", "audio/wav", "audio/ogg", "audio/mp3", "audio/x-wav"}
    content_type = file.content_type or ""
    if content_type not in allowed_types and not file.filename.lower().endswith(('.mp3', '.wav', '.ogg')):
        raise HTTPException(status_code=400, detail="Only audio files (mp3, wav, ogg) are accepted")

    # Save to temp/bgm/uploads/
    upload_dir = os.path.join(SETTINGS.TEMP_DIR, "bgm", "uploads")
    os.makedirs(upload_dir, exist_ok=True)

    ext = os.path.splitext(file.filename)[1] or ".mp3"
    filename = f"bgm_upload_{uuid.uuid4().hex[:8]}{ext}"
    filepath = os.path.join(upload_dir, filename)

    content = await file.read()
    with open(filepath, "wb") as f:
        f.write(content)

    return {
        "success": True,
        "data": {
            "path": filepath,
            "filename": filename,
            "size": len(content)
        }
    }


@router.get("/bgm/presets")
async def get_bgm_presets():
    """List available BGM presets"""
    presets_dir = os.path.join(SETTINGS.TEMP_DIR, "bgm", "presets")
    os.makedirs(presets_dir, exist_ok=True)

    available = []
    for preset in BGM_PRESETS:
        # Check if preset file exists
        preset_file = os.path.join(presets_dir, f"{preset['id']}.mp3")
        available.append({
            **preset,
            "path": preset_file if os.path.exists(preset_file) else ""
        })

    return {
        "success": True,
        "data": available
    }
