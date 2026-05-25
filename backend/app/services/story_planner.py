"""
Story Planning Service - Generates story config from theme
"""
import json
import os
import uuid
from datetime import datetime
from typing import Optional

from app.core.llm import LLMClient
from app.core.config import get_settings

SETTINGS = get_settings()

SYSTEM_PROMPT = """你是一个专业的漫剧编剧和视觉导演，擅长创作高质量的视觉化剧本。

请根据用户输入的主题和目标时长，生成一个漫剧脚本。

【核心要求】
1. 每个分镜都必须有独特的视觉亮点，画面要有电影级质感
2. 避免重复：同一个场景/角度/动作不要连续出现
3. 分镜数量根据目标时长灵活调整（建议每个分镜5-10秒），可以少于12个
4. 所有分镜视频必须保持一致的尺寸和画幅比例（16:9横屏）
5. 画面风格：如果用户提供了参考图风格应一致，否则根据主题自由创作
6. 相邻分镜之间必须有明确的视觉连续性：上一镜头的结束画面和下一镜头的开始画面要有逻辑过渡

【visual_prompt质量标准 — 用于生成首帧图片】
必须是完整的、可以直接用于AI图片生成的提示词。包含：
- 角色外貌：表情、肤色、发型发色、服装材质和颜色、配饰细节
- 场景环境：建筑/自然环境的材质纹理、天气、时间、季节
- 光影：光源类型（日光/月光/灯光）、方向、色温、阴影形态
- 构图：镜头类型、主体位置、前景/背景层次、景深
- 色彩：主色调、配色方案、饱和度、对比度
- 画面质量关键词：高清细腻、光影层次丰富、电影级质感、16:9横屏构图

每个visual_prompt不少于100个汉字，要像专业摄影师的布光描述一样详细。

【video_prompt质量标准 — 用于生成视频】
必须在visual_prompt基础上增加动态元素。按以下结构组织（每个部分都必须包含）：

1.[镜头运动] 明确指定一种：缓慢推进/中速拉远/匀速平移左/匀速平移右/缓慢环绕/固定机位微摇
2.[主体动作] 角色的具体动作轨迹和幅度（如：缓缓转身、低头沉思后抬头、伸手触碰）
3.[环境动态] 粒子飘动/风吹草动/水波荡漾/光影明暗变化/烟雾缭绕/雨雪飘落
4.[时间变化] 日出日落光线渐变/云朵流动/影子移动/季节过渡
5.[转场提示] 画面如何自然过渡到下一分镜

每个video_prompt不少于80个汉字。

【重要禁止】
- 视频画面中不要出现任何文字、字幕、台词卡、水印
- 不要生成角色对话的文字气泡或书写内容
- 不要出现纯色背景或静态无变化的画面
- 不要出现模糊、低质量、畸变的画面元素
- 解说词/旁白通过TTS单独生成，不需在画面中显示

【角色一致性要求】
每个角色的visual_anchor必须包含：
- facial_features: 面部特征（眼型、眉形、鼻型、嘴唇形状、脸型、标志性表情）
- hair: 发型完整描述（长度、造型、发色、质感、是否扎起、刘海样式）
- clothing: 服装详细描述（颜色、款式、材质、图案、层次搭配、配饰）
- body_type: 身材体型（身高、胖瘦、体态特征）
- accessories: 配饰（发饰、耳饰、项链、手饰、武器、道具等）
- color_palette: 代表色系（2-4种颜色）

【场景一致性要求】
每个场景的visual_anchor必须包含：
- architecture: 建筑特色（风格、材质、色彩、年代感）
- environment: 环境元素（植物种类、道具物品、地面材质、天空状态）
- color_palette: 色彩基调（3-5种颜色）

【输出格式】
严格的JSON格式，包含：
- title: 故事标题
- genre: 故事类型
- tone: 情感基调
- duration: 目标时长（秒）
- characters: 角色列表
- scenes: 场景列表
- shots: 分镜列表

【分镜格式】
- id: 分镜序号（整数）
- shot_type: 镜头类型（远景/全景/中景/近景/特写/空镜）
- scene_id: 关联场景ID
- character_ids: 出场角色ID列表
- visual_prompt: 画面静态描述（不少于100汉字）
- video_prompt: 视频动态描述（不少于80汉字）
- dialogue: 对话（可选，口语化简短）
- narration: 旁白（可选，字数上限=分镜时长(秒)×2.5，最多20字）
- duration: 时长（5-10秒整数）
- transition: 转场（淡入/淡出/切入/叠化/推拉/旋转）

请确保生成的JSON格式正确，可以被Python json.loads()解析。不要在JSON外添加任何额外文字。
"""


class StoryPlanner:
    """Service to plan and generate story configuration from theme"""

    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client

    async def plan(
        self,
        theme: str,
        style: str = "二次元动漫",
        duration: int = 180
    ) -> dict:
        """
        Generate a complete story configuration from theme

        Args:
            theme: User input theme
            style: Visual style (二次元动漫/写实/水墨/油画)
            duration: Target duration in seconds

        Returns:
            Story configuration dict
        """
        user_prompt = f"""主题：{theme}
风格：{style}
时长：{duration}秒（约{duration // 60}分{duration % 60}秒）

请生成一个精彩的漫剧故事脚本。
"""

        print(f"[StoryPlanner] Calling LLM with theme: {theme[:20]}...")
        # Call LLM
        response = await self.llm.chat(
            system=SYSTEM_PROMPT,
            user=user_prompt
        )
        print(f"[StoryPlanner] LLM response received, length: {len(response)}")

        # Parse JSON from response
        story_data = None
        last_error = None

        # Method 1: Try to extract JSON from markdown code blocks
        try:
            if "```json" in response:
                start = response.find("```json") + 7
                end = response.find("```", start)
                response = response[start:end]
            elif "```" in response:
                start = response.find("```") + 3
                end = response.find("```", start)
                response = response[start:end]

            print(f"[StoryPlanner] Attempting JSON parse...")
            story_data = json.loads(response.strip())
            print(f"[StoryPlanner] JSON parsed successfully, shots count: {len(story_data.get('shots', []))}")
        except json.JSONDecodeError as e:
            last_error = e
            print(f"[StoryPlanner] First parse attempt failed: {e}")

        # Method 2: Try to find JSON object bounds
        if story_data is None:
            try:
                # Find the first { and last }
                start_idx = response.find('{')
                end_idx = response.rfind('}') + 1
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = response[start_idx:end_idx]
                    print(f"[StoryPlanner] Attempting JSON parse with bounds: {len(json_str)} chars")
                    story_data = json.loads(json_str)
                    print(f"[StoryPlanner] JSON parsed with bounds, shots count: {len(story_data.get('shots', []))}")
            except json.JSONDecodeError as e:
                last_error = e
                print(f"[StoryPlanner] Second parse attempt failed: {e}")

        # Method 3: Try to fix common JSON issues (trailing commas)
        if story_data is None:
            try:
                # Remove trailing commas before closing brackets
                json_str = response.strip()
                # Remove trailing commas before } or ]
                import re
                json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
                print(f"[StoryPlanner] Attempting JSON parse after fixing trailing commas")
                story_data = json.loads(json_str)
                print(f"[StoryPlanner] JSON parsed after fix, shots count: {len(story_data.get('shots', []))}")
            except json.JSONDecodeError as e:
                last_error = e
                print(f"[StoryPlanner] Third parse attempt failed: {e}")

        if story_data is None:
            print(f"[StoryPlanner] All JSON parse attempts failed")
            print(f"[StoryPlanner] Raw response (first 1000 chars): {response[:1000]}")
            raise ValueError(f"Failed to parse LLM response as JSON after multiple attempts. Last error: {last_error}\nResponse preview: {response[:500]}")

        # Enrich with metadata
        story_data["id"] = str(uuid.uuid4())
        story_data["theme"] = theme
        story_data["style"] = style
        story_data["duration"] = duration
        story_data["created_at"] = datetime.now().isoformat()

        # Ensure all shots have proper status
        for shot in story_data.get("shots", []):
            if "status" not in shot:
                shot["status"] = "pending"
            if "video_path" not in shot:
                shot["video_path"] = None
            if "audio_path" not in shot:
                shot["audio_path"] = None

        print(f"[StoryPlanner] Story planned successfully: {story_data.get('title', 'No title')}")
        return story_data


class StoryConfigCache:
    """File-based cache for story configurations - persists across restarts"""

    def __init__(self, cache_dir: str = "./temp/stories"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _get_path(self, story_id: str) -> str:
        return os.path.join(self.cache_dir, f"{story_id}.json")

    def save(self, story_id: str, story: dict) -> None:
        path = self._get_path(story_id)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(story, f, ensure_ascii=False, indent=2)

    def get(self, story_id: str) -> Optional[dict]:
        path = self._get_path(story_id)
        if not os.path.exists(path):
            return None
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

    def delete(self, story_id: str) -> None:
        path = self._get_path(story_id)
        if os.path.exists(path):
            os.remove(path)

    def list_all(self) -> list[dict]:
        stories = []
        for filename in os.listdir(self.cache_dir):
            if filename.endswith('.json'):
                path = os.path.join(self.cache_dir, filename)
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        stories.append(json.load(f))
                except (json.JSONDecodeError, OSError):
                    pass
        return stories


# Global cache instance
story_cache = StoryConfigCache()
