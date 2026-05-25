"""
Configuration management for AI Manga Drama Backend
"""
import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Environment
    DEBUG: bool = False
    ENV: str = "production"

    # LLM (支持 openai | anthropic | openai-compatible)
    LLM_PROVIDER: str = "openai-compatible"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "glm-4"
    LLM_BASE_URL: str = "https://open.bigmodel.cn/api/paas/v4"  # 用户自定义填写
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-5-sonnet-20241022"

    # Video Provider (volcengine | jimeng | kling | mock)
    VIDEO_PROVIDER: str = "volcengine"
    VOLCENGINE_VIDEO_API_KEY: str = ""  # 火山引擎 API Key
    VOLCENGINE_VIDEO_REGION: str = "cn-beijing"  # 区域
    VOLCENGINE_VIDEO_MODEL_ID: str = "doubao-seedance-1-5-pro-251215"  # 视频模型ID
    VOLCENGINE_IMAGE_MODEL_ID: str = "doubao-seedream-5-0-260128"  # 图片模型ID
    JIMENG_API_KEY: str = ""
    JIMENG_API_SECRET: str = ""
    KLING_API_KEY: str = ""
    PIKA_API_KEY: str = ""
    SORA_API_KEY: str = ""

    # TTS Provider (aliyun | mock)
    TTS_PROVIDER: str = "aliyun"
    # 阿里云百炼 TTS
    ALIYUN_TTS_API_KEY: str = ""
    ALIYUN_TTS_URL: str = "https://dashscope.aliyuncs.com/api/v1"
    ALIYUN_TTS_MODEL: str = "qwen3-tts-flash"
    ALIYUN_TTS_VOICE: str = "Cherry"
    ALIYUN_TTS_LANGUAGE: str = "Chinese"

    # Storage
    VIDEO_OUTPUT_DIR: str = "/data/videos"
    TEMP_DIR: str = "/tmp/manga_drama"

    # FFmpeg
    FFMPEG_PATH: str = "ffmpeg"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
