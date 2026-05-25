"""
Shot Generator Service - Generates detailed prompts for each shot
"""
from typing import List, Optional

from app.services.story_planner import story_cache


SHOT_TYPE_CONFIGS = {
    "远景": {"duration": (10, 15), "camera": "远景视角、广阔视野、展现全貌、天地辽阔"},
    "全景": {"duration": (8, 12), "camera": "全景、人物整体和环境、展现空间关系"},
    "中景": {"duration": (5, 8), "camera": "中景、人物上半身、展现动作和表情"},
    "近景": {"duration": (3, 5), "camera": "近景、人物脸部或上半身、展现情感细节"},
    "特写": {"duration": (2, 4), "camera": "特写、细节展示、面部表情微变化、材质纹理"},
    "空镜": {"duration": (3, 6), "camera": "空镜、环境渲染、氛围营造、无人物"},
}

TRANSITION_TEMPLATES = {
    "淡入淡出": "画面渐渐模糊过渡",
    "叠化": "与下一个画面缓慢叠加",
    "推镜头": "镜头逐渐向前推进",
    "拉镜头": "镜头逐渐向后拉远",
    "旋转": "镜头旋转过渡",
    "切入": "直接切换到下一镜头",
}

# Lighting description mapping
LIGHTING_MAP = {
    "日光": "温暖自然日光",
    "月光": "清冷柔和月光",
    "烛光": "温暖摇曳烛光",
    "灯光": "人造灯光",
}

MOOD_ATMOSPHERE_MAP = {
    "温馨": "暖色调，柔和光线，温暖舒适氛围",
    "紧张": "冷色调，高对比度，阴影浓重，压迫感",
    "浪漫": "柔焦，粉金色调，梦幻光晕",
    "悲伤": "蓝灰色调，暗淡光线，朦胧氛围",
    "欢乐": "明亮色彩，饱和度高，活泼灵动",
    "神秘": "深色调，局部光源，雾气缭绕",
    "热血": "高饱和暖色，强烈光影对比，力量感",
    "恐怖": "暗绿色调，诡异光影，不安氛围",
}


class ShotGenerator:
    """Service to generate detailed prompts for each shot"""

    def __init__(self):
        self.shot_type_configs = SHOT_TYPE_CONFIGS
        self.transition_templates = TRANSITION_TEMPLATES

    def build_consistent_prompt(
        self,
        shot: dict,
        characters: List[dict],
        scene: dict,
        character_ref_url: Optional[str] = None
    ) -> tuple[str, str]:
        """
        Build rich, detailed prompts with full character/scene/lighting details.
        Returns (visual_prompt, video_prompt) optimized for video generation quality.
        """
        # === Build character descriptions ===
        char_descriptions = []
        character_ids = shot.get("character_ids", [])
        if not isinstance(character_ids, list):
            character_ids = []

        for char_id in character_ids:
            if not isinstance(char_id, str):
                continue
            char = None
            for c in characters:
                if isinstance(c, dict) and c.get("id") == char_id:
                    char = c
                    break
            if not char:
                continue

            anchor = char.get("visual_anchor", {})
            if not isinstance(anchor, dict):
                anchor = {}

            desc = (
                f"[{char.get('name', '角色')}] "
                f"面容{anchor.get('facial_features', '清秀面容')}，"
                f"发型{anchor.get('hair', '黑发')}，"
                f"身穿{anchor.get('clothing', '休闲装')}，"
                f"体型{anchor.get('body_type', '标准身材')}"
            )
            if anchor.get("accessories"):
                desc += f"，佩戴{anchor['accessories']}"
            if anchor.get("color_palette"):
                colors = "、".join(anchor["color_palette"][:3])
                desc += f"，代表色{colors}"

            char_descriptions.append(desc)

        # === Build scene description ===
        scene_anchor = scene.get("visual_anchor", {}) if isinstance(scene, dict) else {}
        if not isinstance(scene_anchor, dict):
            scene_anchor = {}

        scene_desc = (
            f"[{scene.get('name', '场景') if isinstance(scene, dict) else '场景'}] "
            f"建筑风格{scene_anchor.get('architecture', '未指定')}，"
            f"环境{scene_anchor.get('environment', '未指定')}"
        )
        if scene_anchor.get("color_palette"):
            scene_desc += f"，色调{'、'.join(scene_anchor['color_palette'][:3])}"

        # === Build lighting description ===
        lighting = scene.get("lighting", {}) if isinstance(scene, dict) else {}
        if not isinstance(lighting, dict):
            lighting = {}
        light_type = lighting.get("type", "日光")
        light_dir = lighting.get("direction", "正面")
        light_color = lighting.get("color", "暖白色")
        lighting_desc = f"{LIGHTING_MAP.get(light_type, light_type)}，从{light_dir}照射，{light_color}调"

        # === Get mood/atmosphere ===
        mood = scene.get("mood", "") if isinstance(scene, dict) else ""
        atmosphere = MOOD_ATMOSPHERE_MAP.get(mood, "")

        # === Build shot type info ===
        shot_type = shot.get("shot_type", "中景")
        type_config = self.shot_type_configs.get(shot_type, self.shot_type_configs["中景"])

        # === Assemble visual prompt ===
        char_section = "；".join(char_descriptions) if char_descriptions else "无人物"
        visual_parts = [
            f"{char_section}",
            f"{scene_desc}",
            f"光影：{lighting_desc}",
            f"镜头：{type_config['camera']}",
            f"画面质量：高清细腻、光影层次丰富、电影级质感、色彩饱满、构图精美、16:9横屏构图",
        ]

        if atmosphere:
            visual_parts.append(f"氛围：{atmosphere}")

        if character_ref_url:
            visual_parts.append("【必须严格遵守】角色形象与参考图100%一致，面部五官、发型、服装颜色款式完全相同")

        visual_prompt = "。".join(visual_parts)

        # Append dialogue/narration context for visual emotion matching
        if shot.get("dialogue"):
            visual_prompt += f"\n角色正在说：\"{shot['dialogue']}\"（注意匹配说话时的表情和口型）"
        if shot.get("narration"):
            visual_prompt += f"\n旁白情境：{shot['narration']}"

        # === Assemble video prompt ===
        original_video = shot.get("video_prompt", "")
        if not isinstance(original_video, str):
            original_video = str(original_video) if original_video else ""

        transition = shot.get("transition", "切入")
        transition_desc = self.transition_templates.get(transition, "")

        video_parts = []
        if char_descriptions:
            video_parts.append(f"角色：{'；'.join(char_descriptions[:2])}，严格保持与前一镜头相同的角色形象和服装")
        video_parts.append(f"场景：{scene_desc}")
        video_parts.append(f"光影：{lighting_desc}")
        if atmosphere:
            video_parts.append(f"氛围基调：{atmosphere}")
        if original_video:
            video_parts.append(f"动态描述：{original_video}")
        else:
            video_parts.append(f"镜头运动：{type_config['camera']}，缓慢推进")
        video_parts.append(f"转场：{transition_desc}")
        video_parts.append("禁止出现任何文字、字幕、水印、对话气泡、logo")

        video_prompt = "。".join(video_parts)

        return visual_prompt.strip(), video_prompt.strip()

    def ensure_smooth_transitions(self, shots: List[dict], characters: List[dict] = None) -> List[dict]:
        """
        Ensure smooth transitions between adjacent shots.
        Uses the provided characters list to add continuity context.
        """
        if not characters:
            characters = []

        for i in range(len(shots) - 1):
            current = shots[i]
            next_shot = shots[i + 1]

            current_chars = set(current.get("character_ids", []))
            next_chars = set(next_shot.get("character_ids", []))
            shared_chars = current_chars & next_chars

            same_scene = current.get("scene_id") == next_shot.get("scene_id")

            if shared_chars and not same_scene:
                current["transition"] = "叠化"
            elif same_scene:
                current_shot_type = current.get("shot_type", "中景")
                if current_shot_type in ["远景", "全景"]:
                    next_shot["transition"] = "推镜头"
                else:
                    next_shot["transition"] = "淡入淡出"
            else:
                current["transition"] = "淡入淡出"

            # Enrich video prompts with continuity context
            if shared_chars and characters:
                char_names = []
                for char_id in shared_chars:
                    char = next(
                        (c for c in characters if isinstance(c, dict) and c.get("id") == char_id),
                        None
                    )
                    if char:
                        char_names.append(char.get("name", "角色"))

                if char_names:
                    current["video_prompt"] = (
                        f"{current.get('video_prompt', '')} "
                        f"镜头聚焦于{'、'.join(char_names)}的表情变化"
                    )

        return shots

    async def refine_prompts_with_llm(
        self,
        shot: dict,
        characters: List[dict],
        scene: dict,
        story_context: dict,
        llm_client
    ) -> tuple[str, str]:
        """
        Use LLM to refine shot prompts for cinematic quality.
        Optional enhancement - controlled by refine_prompts toggle.
        """
        tone = story_context.get("tone", "")
        style = story_context.get("style", "二次元动漫")
        title = story_context.get("title", "")

        char_names = []
        for cid in shot.get("character_ids", []):
            for c in characters:
                if isinstance(c, dict) and c.get("id") == cid:
                    char_names.append(c.get("name", ""))

        system = f"""你是一个专业的AI视频提示词工程师。你的任务是将分镜描述优化为高质量的AI视频生成提示词。

要求：
1. visual_prompt: 详细的画面描述，用于生成首帧图片。必须包含角色外貌细节、服装材质、场景纹理、光影效果、色彩方案、构图。不少于100汉字。
2. video_prompt: 视频动态描述，用于生成视频。必须包含镜头运动、角色动作、环境动态、光影变化。不少于80汉字。
3. 保持角色形象一致性（使用角色名称锚定）
4. 风格：{style}，情感基调：{tone}
5. 画面比例：16:9横屏
6. 禁止出现文字、字幕、水印

输出严格的JSON格式：
{{"visual_prompt": "...", "video_prompt": "..."}}"""

        user_msg = f"""故事：{title}
出场角色：{'、'.join(char_names) if char_names else '无'}
场景：{scene.get('name', '') if isinstance(scene, dict) else ''}
原始visual_prompt：{shot.get('visual_prompt', '')}
原始video_prompt：{shot.get('video_prompt', '')}
镜头类型：{shot.get('shot_type', '中景')}
对话：{shot.get('dialogue', '')}
旁白：{shot.get('narration', '')}
时长：{shot.get('duration', 5)}秒

请优化这两个提示词，使其更加详细、具有电影级视觉品质。输出JSON。"""

        import json
        try:
            response = await llm_client.chat(system=system, user=user_msg)

            # Parse JSON from response
            if "```json" in response:
                start = response.find("```json") + 7
                end = response.find("```", start)
                response = response[start:end]
            elif "```" in response:
                start = response.find("```") + 3
                end = response.find("```", start)
                response = response[start:end]

            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            if start_idx >= 0 and end_idx > start_idx:
                data = json.loads(response[start_idx:end_idx])
                return (
                    data.get("visual_prompt", shot.get("visual_prompt", "")),
                    data.get("video_prompt", shot.get("video_prompt", ""))
                )
        except Exception as e:
            print(f"[ShotGen] LLM refinement failed: {e}")

        # Fallback to original prompts
        return shot.get("visual_prompt", ""), shot.get("video_prompt", "")

    def regenerate_shot_prompts(
        self,
        story_id: str,
        shot_id: int
    ) -> Optional[tuple[str, str]]:
        """Regenerate prompts for a specific shot"""
        story = story_cache.get(story_id)
        if not story:
            return None

        shot = next(
            (s for s in story.get("shots", []) if s.get("id") == shot_id),
            None
        )
        if not shot:
            return None

        scene = next(
            (s for s in story.get("scenes", []) if s.get("id") == shot.get("scene_id")),
            None
        )
        if not scene:
            return None

        return self.build_consistent_prompt(
            shot,
            story.get("characters", []),
            scene
        )


# Global instance
shot_generator = ShotGenerator()
