"""
Settings API Routes - Provider info and key validation
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.core.config import get_settings

router = APIRouter(prefix="/settings", tags=["settings"])
SETTINGS = get_settings()


class ValidateKeyRequest(BaseModel):
    provider_type: str  # "llm" or "video" or "tts"
    provider: str
    api_key: str
    model: Optional[str] = None
    base_url: Optional[str] = None


@router.get("/providers")
async def get_providers():
    """Return available LLM, video, image, TTS providers and voices, with current .env defaults"""
    return {
        "success": True,
        "data": {
            "llm": [
                {
                    "id": "openai-compatible",
                    "name": "OpenAI 兼容接口",
                    "fields": ["api_key", "model", "base_url"],
                    "default_base_urls": [
                        "https://api.openai.com/v1",
                        "https://open.bigmodel.cn/api/paas/v4",
                        "https://dashscope.aliyuncs.com/compatible-mode/v1",
                    ],
                    "defaults": {
                        "api_key": SETTINGS.LLM_API_KEY,
                        "base_url": SETTINGS.LLM_BASE_URL,
                        "model": SETTINGS.LLM_MODEL,
                        "provider": SETTINGS.LLM_PROVIDER,
                    }
                },
                {
                    "id": "anthropic",
                    "name": "Anthropic Claude",
                    "fields": ["api_key", "model"],
                    "default_base_urls": ["https://api.anthropic.com"]
                }
            ],
            "video": [
                {
                    "id": "volcengine",
                    "name": "火山引擎 (Seedance)",
                    "default_base_url": "https://ark.cn-beijing.volces.com/api/plan/v3",
                    "default_model_id": "doubao-seedance-1-5-pro-251215",
                    "models": [
                        "doubao-seedance-1-5-pro-251215",
                        "doubao-seedance-1-0-lite-250428",
                    ],
                    "defaults": {
                        "api_key": SETTINGS.VOLCENGINE_VIDEO_API_KEY,
                        "base_url": "https://ark.cn-beijing.volces.com/api/plan/v3",
                        "model_id": SETTINGS.VOLCENGINE_VIDEO_MODEL_ID,
                    }
                },
            ],
            "image": [
                {
                    "id": "volcengine",
                    "name": "火山引擎 (Seedream)",
                    "default_base_url": "https://ark.cn-beijing.volces.com/api/plan/v3",
                    "default_model_id": "doubao-seedream-5-0-260128",
                    "models": [
                        "doubao-seedream-5-0-260128",
                    ],
                    "defaults": {
                        "api_key": SETTINGS.VOLCENGINE_VIDEO_API_KEY,
                        "base_url": "https://ark.cn-beijing.volces.com/api/plan/v3",
                        "model_id": SETTINGS.VOLCENGINE_IMAGE_MODEL_ID,
                    }
                },
            ],
            "tts": {
                "id": "aliyun",
                "name": "阿里云百炼 TTS",
                "default_base_url": "https://dashscope.aliyuncs.com/api/v1",
                "models": [
                    {"id": "qwen3-tts-flash", "name": "千问3-TTS-Flash"},
                    {"id": "cosyvoice-v2", "name": "CosyVoice-v2"},
                    {"id": "cosyvoice-v3-flash", "name": "CosyVoice-v3-Flash"},
                ],
                "default_model_id": "qwen3-tts-flash",
                "voices": [
                    {"id": "Cherry", "name": "芊悦", "desc": "阳光积极、亲切自然小姐姐", "gender": "女", "lang": "中英多语种"},
                    {"id": "Ethan", "name": "晨煦", "desc": "阳光温暖、朝气活力男", "gender": "男", "lang": "中英多语种"},
                    {"id": "Nofish", "name": "不吃鱼", "desc": "不会翘舌音的设计师", "gender": "男", "lang": "中英多语种"},
                    {"id": "Jennifer", "name": "詹妮弗", "desc": "品牌级电影质感美语女声", "gender": "女", "lang": "中英多语种"},
                    {"id": "Ryan", "name": "甜茶", "desc": "节奏拉满、戏感炸裂", "gender": "男", "lang": "中英多语种"},
                    {"id": "Katerina", "name": "卡捷琳娜", "desc": "御姐音色、韵律回味", "gender": "女", "lang": "中英多语种"},
                    {"id": "Elias", "name": "墨讲师", "desc": "学科严谨、叙事生动", "gender": "女", "lang": "中英多语种"},
                    {"id": "Jada", "name": "上海-阿珍", "desc": "风风火火的沪上阿姐", "gender": "女", "lang": "上海话"},
                    {"id": "Dylan", "name": "北京-晓东", "desc": "北京胡同里长大的少年", "gender": "男", "lang": "中英多语种"},
                    {"id": "Sunny", "name": "四川-晴儿", "desc": "甜到你心里的川妹子", "gender": "女", "lang": "中英多语种"},
                    {"id": "li", "name": "南京-老李", "desc": "耐心的瑜伽老师", "gender": "男", "lang": "中英多语种"},
                    {"id": "Marcus", "name": "陕西-秦川", "desc": "面宽话短、心实声沉", "gender": "男", "lang": "中英多语种"},
                    {"id": "Roy", "name": "闽南-阿杰", "desc": "诙谐直爽、市井活泼", "gender": "男", "lang": "中英多语种"},
                    {"id": "Peter", "name": "天津-李彼得", "desc": "天津相声、专业捧人", "gender": "男", "lang": "中英多语种"},
                    {"id": "Rocky", "name": "粤语-阿强", "desc": "幽默风趣、在线陪聊", "gender": "男", "lang": "粤语"},
                    {"id": "Kiki", "name": "粤语-阿清", "desc": "甜美的港妹闺蜜", "gender": "女", "lang": "粤语"},
                    {"id": "Eric", "name": "四川-程川", "desc": "跳脱市井的四川成都男子", "gender": "男", "lang": "中英多语种"},
                ],
                "defaults": {
                    "api_key": SETTINGS.ALIYUN_TTS_API_KEY,
                    "base_url": SETTINGS.ALIYUN_TTS_URL,
                    "model_id": SETTINGS.ALIYUN_TTS_MODEL,
                    "voice": SETTINGS.ALIYUN_TTS_VOICE,
                }
            },
        }
    }


@router.post("/validate-key")
async def validate_key(request: ValidateKeyRequest):
    """Validate an API key by making a test call"""
    try:
        if request.provider_type == "llm":
            return await _validate_llm_key(request)
        elif request.provider_type == "video":
            return await _validate_video_key(request)
        elif request.provider_type == "tts":
            return await _validate_tts_key(request)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown provider_type: {request.provider_type}")
    except Exception as e:
        return {
            "success": False,
            "data": {"valid": False, "error": str(e)}
        }


async def _validate_llm_key(request: ValidateKeyRequest) -> dict:
    """Validate LLM API key"""
    from app.core.llm import create_llm_client

    client = create_llm_client(
        provider=request.provider,
        api_key=request.api_key,
        model=request.model or "gpt-4o",
        base_url=request.base_url
    )

    try:
        response = await client.chat(
            system="You are a test assistant.",
            user="Say 'OK' in one word."
        )
        return {"success": True, "data": {"valid": True, "response_preview": response[:50]}}
    except Exception as e:
        return {"success": True, "data": {"valid": False, "error": str(e)}}


async def _validate_video_key(request: ValidateKeyRequest) -> dict:
    """Validate video provider API key (basic check)"""
    if request.provider == "mock":
        return {"success": True, "data": {"valid": True}}

    if not request.api_key:
        return {"success": True, "data": {"valid": False, "error": "API key is required"}}

    # Basic format check - full validation would require an actual API call
    if len(request.api_key) < 10:
        return {"success": True, "data": {"valid": False, "error": "API key appears too short"}}

    return {"success": True, "data": {"valid": True, "note": "Format check passed (full validation requires an API call)"}}


async def _validate_tts_key(request: ValidateKeyRequest) -> dict:
    """Validate TTS provider API key"""
    if request.provider == "mock":
        return {"success": True, "data": {"valid": True}}

    if not request.api_key:
        return {"success": True, "data": {"valid": False, "error": "API key is required"}}

    return {"success": True, "data": {"valid": True, "note": "Format check passed"}}
