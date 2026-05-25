"""
AI Manga Drama Backend - Main Application
"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import story, video, tts, compose, settings
from app.core.config import get_settings
from app.services.task_store import task_store

SETTINGS = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    os.makedirs(SETTINGS.VIDEO_OUTPUT_DIR, exist_ok=True)
    os.makedirs(SETTINGS.TEMP_DIR, exist_ok=True)
    removed = task_store.cleanup()
    if removed > 0:
        print(f"[Startup] Cleaned up {removed} expired task(s)")
    yield
    # Shutdown
    pass


app = FastAPI(
    title="AI Manga Drama API",
    description="AI-powered manga drama video generation",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for video serving
os.makedirs(SETTINGS.VIDEO_OUTPUT_DIR, exist_ok=True)
app.mount("/videos", StaticFiles(directory=SETTINGS.VIDEO_OUTPUT_DIR), name="videos")

# Include routers
app.include_router(story.router, prefix="/api")
app.include_router(video.router, prefix="/api")
app.include_router(tts.router, prefix="/api")
app.include_router(compose.router, prefix="/api")
app.include_router(settings.router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "AI Manga Drama API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "video_provider": SETTINGS.VIDEO_PROVIDER,
        "tts_provider": SETTINGS.TTS_PROVIDER,
        "llm_provider": SETTINGS.LLM_PROVIDER
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,  # 开发时禁用热重载，避免卡住
        access_log=False,
        timeout_keep_alive=5
    )
