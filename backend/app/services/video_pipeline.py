"""
Video Generation Pipeline - Orchestrates the end-to-end video generation process.

Split from the monolithic run_video_generation function for testability and maintainability.
Each step is an independent method that can be tested and retried separately.
"""
import asyncio
import os
import uuid
from typing import Optional, List

from app.services.story_planner import story_cache
from app.services.shot_generator import shot_generator
from app.services.video_composer import video_composer
from app.services.tts_service import tts_service, bgm_service
from app.services.subtitle_service import subtitle_service
from app.services.task_store import task_store
from app.core.video_factory import VideoProviderFactory
from app.core.config import get_settings

SETTINGS = get_settings()


def update_task(task_id: str, **kwargs):
    """Update task status in persistent store"""
    task_store.update(task_id, **kwargs)


class VideoPipeline:
    """Orchestrates the video generation pipeline."""

    def __init__(self):
        self.story = None
        self.shots = []
        self.characters = []
        self.scenes = []
        self.video_provider = None
        self.image_provider = None
        self.video_provider_name = ""
        self.character_ref_url = None
        self.video_paths = []
        self.audio_paths = []
        self.actual_bgm_path = None
        self.subtitle_path = None

    async def run(
        self,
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
        """Run the full video generation pipeline."""
        try:
            # Step 1: Validate and prepare
            self._validate_and_prepare(
                task_id, story_id, provider,
                video_api_key, video_base_url, video_model_id,
                image_api_key, image_base_url, image_model_id,
            )

            # Step 2: Character reference
            await self._generate_character_reference(task_id, character_ref_url)

            # Step 3: Generate shot videos
            await self._generate_shot_videos(
                task_id, refine_prompts,
                llm_provider, llm_api_key, llm_model, llm_base_url
            )

            # Step 4: TTS
            await self._generate_tts(
                task_id,
                tts_api_key=tts_api_key,
                tts_base_url=tts_base_url,
                tts_model_id=tts_model_id,
                tts_voice=tts_voice,
            )

            # Step 5: BGM
            await self._generate_bgm(task_id, bgm_path)

            # Step 6: Subtitles
            self._generate_subtitles(task_id)

            # Step 7: Compose
            await self._compose_final(task_id, story_id)

        except Exception as e:
            update_task(task_id, status="failed", error=str(e))
            try:
                if self.story:
                    story_cache.save(story_id, self.story)
                    print(f"[Pipeline] Saved partial state on failure")
            except Exception:
                pass

    def _validate_and_prepare(
        self,
        task_id: str,
        story_id: str,
        provider: Optional[str],
        video_api_key: Optional[str],
        video_base_url: Optional[str] = None,
        video_model_id: Optional[str] = None,
        image_api_key: Optional[str] = None,
        image_base_url: Optional[str] = None,
        image_model_id: Optional[str] = None,
    ):
        """Validate story data and initialize video/image providers."""
        self.story = story_cache.get(story_id)
        if not self.story:
            update_task(task_id, status="failed", error="Story not found")
            raise ValueError("Story not found")

        self.shots = self.story.get("shots", [])
        self.characters = self.story.get("characters", [])
        self.scenes = self.story.get("scenes", [])

        if not isinstance(self.shots, list):
            raise ValueError(f"shots is not a list: {type(self.shots)}")
        if not isinstance(self.characters, list):
            raise ValueError(f"characters is not a list: {type(self.characters)}")
        if not isinstance(self.scenes, list):
            raise ValueError(f"scenes is not a list: {type(self.scenes)}")

        self.video_provider_name = provider or SETTINGS.VIDEO_PROVIDER

        # --- Video provider ---
        v_api_key = video_api_key or SETTINGS.VOLCENGINE_VIDEO_API_KEY
        v_model = video_model_id or SETTINGS.VOLCENGINE_VIDEO_MODEL_ID
        v_base_url = video_base_url or "https://ark.cn-beijing.volces.com/api/plan/v3"

        if self.video_provider_name == "volcengine":
            video_config = {
                "api_key": v_api_key,
                "region": SETTINGS.VOLCENGINE_VIDEO_REGION,
                "model_id": v_model,
                "image_model_id": getattr(SETTINGS, 'VOLCENGINE_IMAGE_MODEL_ID', ''),
                "base_url": v_base_url,
            }
        elif self.video_provider_name == "jimeng":
            video_config = {"api_key": v_api_key, "api_secret": SETTINGS.JIMENG_API_SECRET}
        elif self.video_provider_name == "kling":
            video_config = {"api_key": v_api_key}
        else:
            video_config = {}

        self.video_provider = VideoProviderFactory.create(self.video_provider_name, video_config)

        # --- Image provider (independent from video) ---
        i_api_key = image_api_key or v_api_key
        i_base_url = image_base_url or v_base_url
        i_model = image_model_id or getattr(SETTINGS, 'VOLCENGINE_IMAGE_MODEL_ID', 'doubao-seedream-5-0-260128')

        if i_model and i_api_key:
            image_config = {
                "api_key": i_api_key,
                "region": SETTINGS.VOLCENGINE_VIDEO_REGION,
                "model_id": v_model,  # not used for image, but required by constructor
                "image_model_id": i_model,
                "base_url": i_base_url,
            }
            self.image_provider = VideoProviderFactory.create("volcengine", image_config)
            print(f"[Pipeline] Image provider: model={i_model}, base_url={i_base_url}")
        else:
            self.image_provider = self.video_provider

        print(f"[Pipeline] Video provider: {self.video_provider_name}, model={v_model}, base_url={v_base_url}")
        print(f"[Pipeline] Video API key: {'***' + v_api_key[-4:] if v_api_key and len(v_api_key) > 4 else '(empty)'}")
        print(f"[Pipeline] Image provider: model={i_model}, base_url={i_base_url}")
        update_task(task_id, current_step="shots", progress=10)

    async def _generate_character_reference(
        self,
        task_id: str,
        character_ref_url: Optional[str],
    ):
        """Generate or validate character reference image."""
        self.character_ref_url = None

        if character_ref_url:
            try:
                import urllib.request
                ref_path = os.path.join(SETTINGS.TEMP_DIR, "character_reference.png")
                urllib.request.urlretrieve(character_ref_url, ref_path)
                file_size = os.path.getsize(ref_path)
                if file_size > 1000:
                    self.character_ref_url = character_ref_url
                    print(f"[Pipeline] Using frontend reference image ({file_size} bytes)")
                    return
            except Exception as e:
                print(f"[Pipeline] Reference image validation failed: {e}")

        # Try to generate reference if provider supports it
        supports_i2v = self.video_provider_name == "volcengine"
        if not supports_i2v:
            return

        valid_characters = [c for c in self.characters if isinstance(c, dict)]
        if not valid_characters:
            return

        main_char = valid_characters[0]
        anchor = main_char.get("visual_anchor", {})
        if not isinstance(anchor, dict):
            anchor = {}

        char_prompt = f"""{main_char.get('name', '主角')}的角色形象设计
外貌特征: {anchor.get('facial_features', '标准面容')}
发型: {anchor.get('hair', '黑发')}
服装: {anchor.get('clothing', '休闲装')}
角色风格: 基于上述描述生成相应的角色形象
画面比例: 16:9横屏构图，主体居中
"""
        if anchor.get("color_palette"):
            char_prompt += f"主色调: {', '.join(anchor['color_palette'])}"

        try:
            ref_result = await self.image_provider.generate_image(prompt=char_prompt)
            self.character_ref_url = ref_result.get("image_url")

            ref_data = ref_result.get("image_data")
            if ref_data:
                ref_path = os.path.join(SETTINGS.TEMP_DIR, "character_reference.png")
                os.makedirs(SETTINGS.TEMP_DIR, exist_ok=True)
                with open(ref_path, "wb") as f:
                    f.write(ref_data)
                self.story["character_ref_local"] = ref_path

            self.story["character_ref_url"] = self.character_ref_url
            print(f"[Pipeline] Character reference generated: {self.character_ref_url is not None}")
        except Exception as e:
            print(f"[Pipeline] Character reference generation failed: {e}")

    async def _generate_shot_videos(
        self,
        task_id: str,
        refine_prompts: bool,
        llm_provider: Optional[str],
        llm_api_key: Optional[str],
        llm_model: Optional[str],
        llm_base_url: Optional[str],
    ):
        """Generate video for each shot with retry."""
        self.video_paths = []
        valid_characters = [c for c in self.characters if isinstance(c, dict)]

        for i, shot in enumerate(self.shots):
            if not isinstance(shot, dict):
                self.video_paths.append("")
                continue

            completed_count = len([p for p in self.video_paths if p])
            update_task(
                task_id,
                current_step="video",
                progress=10 + int(50 * i / len(self.shots)),
                shot_progress={"completed": completed_count, "total": len(self.shots)}
            )

            shot["status"] = "generating"

            # Find scene
            scene = None
            for s in self.scenes:
                if isinstance(s, dict) and s.get("id") == shot.get("scene_id"):
                    scene = s
                    break

            # Build prompts
            if scene:
                try:
                    visual_prompt, video_prompt = shot_generator.build_consistent_prompt(
                        shot, valid_characters, scene, self.character_ref_url
                    )
                    shot["visual_prompt"] = visual_prompt
                    shot["video_prompt"] = video_prompt

                    # Optional LLM refinement
                    if refine_prompts and llm_api_key:
                        try:
                            from app.core.llm import create_llm_client
                            _provider = llm_provider or SETTINGS.LLM_PROVIDER
                            _model = llm_model or SETTINGS.LLM_MODEL
                            _base = llm_base_url or SETTINGS.LLM_BASE_URL
                            llm_client = create_llm_client(_provider, llm_api_key, _model, _base)
                            refined_v, refined_vi = await shot_generator.refine_prompts_with_llm(
                                shot, valid_characters, scene, self.story, llm_client
                            )
                            if refined_v:
                                shot["visual_prompt"] = refined_v
                            if refined_vi:
                                shot["video_prompt"] = refined_vi
                            print(f"[Pipeline] Shot {shot.get('id')} prompts refined")
                        except Exception as e:
                            print(f"[Pipeline] LLM refinement failed: {e}")
                except Exception as e:
                    print(f"[Pipeline] Error building prompt for shot {shot.get('id')}: {e}")

            # Generate video (with retry on transient errors)
            success, quota_exceeded = await self._generate_single_shot(task_id, shot, i, valid_characters)
            if not success:
                self.video_paths.append("")
            if quota_exceeded:
                # Stop immediately — remaining shots will also fail
                print(f"[Pipeline] API quota exceeded, skipping remaining {len(self.shots) - i - 1} shots")
                for remaining_shot in self.shots[i + 1:]:
                    if isinstance(remaining_shot, dict):
                        remaining_shot["status"] = "failed"
                    self.video_paths.append("")
                break

        # Summary
        valid_videos = [p for p in self.video_paths if p and os.path.exists(p)]
        failed_ids = [s.get("id", "?") for s in self.shots
                      if isinstance(s, dict) and s.get("status") == "failed"]
        print(f"[Pipeline] Video generation summary: {len(valid_videos)}/{len(self.shots)} succeeded"
              + (f", failed shots: {failed_ids}" if failed_ids else ""))

        if not valid_videos:
            raise RuntimeError(
                "所有分镜视频生成失败。请检查：1) API Key 额度是否充足 2) API Key 是否正确 3) 模型ID是否有效"
            )

        if failed_ids:
            update_task(task_id, error=f"部分分镜生成失败 ({len(failed_ids)}个)，成功 {len(valid_videos)}/{len(self.shots)} 个。失败原因可能是API额度不足。")

        update_task(task_id, current_step="tts", progress=60, video_paths=self.video_paths)

    def _is_quota_error(self, exc: Exception) -> bool:
        """Check if error is a quota/rate-limit error (429)."""
        exc_name = type(exc).__name__.lower()
        exc_msg = str(exc).lower()
        return "429" in exc_msg or "quota" in exc_msg or "ratelimit" in exc_name or "too many" in exc_msg

    async def _generate_single_shot(
        self,
        task_id: str,
        shot: dict,
        shot_index: int,
        valid_characters: list,
    ) -> tuple:
        """Generate a single shot video. Returns (success, quota_exceeded)."""
        for attempt in range(3):
            try:
                await self._do_generate_shot(shot, shot_index)
                return True, False
            except Exception as e:
                if self._is_quota_error(e):
                    shot["status"] = "failed"
                    print(f"[Pipeline] Shot {shot.get('id')} FAILED (quota exceeded): {e}")
                    return False, True
                if attempt < 2:
                    wait = 30 * (attempt + 1)
                    print(f"[Pipeline] Shot {shot.get('id')} attempt {attempt+1} failed, retrying in {wait}s: {e}")
                    await asyncio.sleep(wait)
                else:
                    shot["status"] = "failed"
                    print(f"[Pipeline] Shot {shot.get('id')} FAILED after 3 attempts: {e}")
                    return False, False
        return False, False

    async def _do_generate_shot(self, shot: dict, shot_index: int) -> bool:
        """Actually generate a single shot. Raises on failure."""
        prompt = shot.get("video_prompt") or shot.get("visual_prompt") or f"Shot {shot.get('id', shot_index+1)}"
        if not isinstance(prompt, str):
            prompt = str(prompt)

        # Clip duration
        original_duration = shot.get("duration", 5)
        if not isinstance(original_duration, int):
            original_duration = int(original_duration) if original_duration else 5
        duration = max(5, min(10, original_duration))
        shot["duration"] = duration
        shot["original_duration"] = original_duration

        # Generate first frame if we have a reference
        first_frame_url = None
        if self.character_ref_url:
            try:
                first_frame_prompt = shot.get("visual_prompt", "")
                if not isinstance(first_frame_prompt, str):
                    first_frame_prompt = str(first_frame_prompt)
                first_frame_prompt += "\n【首帧图片生成约束】这是视频首帧，角色形象必须与参考图100%一致。"

                first_frame_result = await self.image_provider.generate_image(
                    prompt=first_frame_prompt,
                    reference_image_url=self.character_ref_url
                )
                first_frame_url = first_frame_result.get("image_url")
                first_frame_data = first_frame_result.get("image_data")

                shot["first_frame_url"] = first_frame_url
                if first_frame_data:
                    first_frame_path = os.path.join(
                        SETTINGS.TEMP_DIR,
                        f"firstframe_shot_{shot.get('id')}_{uuid.uuid4().hex[:8]}.png"
                    )
                    with open(first_frame_path, "wb") as f:
                        f.write(first_frame_data)
                    shot["first_frame_local"] = first_frame_path
            except Exception as e:
                print(f"[Pipeline] First frame failed for shot {shot.get('id')}: {e}")
                first_frame_url = self.character_ref_url

        # Generate video
        result = await self.video_provider.generate(
            prompt=prompt, duration=duration, first_frame_url=first_frame_url
        )

        # Handle result based on provider
        if self.video_provider_name == "mock" or SETTINGS.VIDEO_PROVIDER == "mock":
            output_path = os.path.join(
                SETTINGS.TEMP_DIR, f"shot_{shot['id']}_{uuid.uuid4().hex[:8]}.mp4"
            )
            os.makedirs(SETTINGS.TEMP_DIR, exist_ok=True)
            try:
                import imageio_ffmpeg
                ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
            except ImportError:
                ffmpeg_path = "ffmpeg"
            shot_duration = shot.get("duration", 5)
            proc = await asyncio.create_subprocess_exec(
                ffmpeg_path, "-f", "lavfi", "-i", f"color=c=blue:s=1280x720:d={shot_duration}",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-y", output_path,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await proc.communicate()
            if proc.returncode != 0:
                err = stderr.decode(errors="replace")[:500] if stderr else "unknown"
                raise RuntimeError(f"Mock ffmpeg failed (code {proc.returncode}): {err}")
            if not os.path.exists(output_path):
                raise RuntimeError(f"Mock ffmpeg produced no output file: {output_path}")
            self.video_paths.append(output_path)
            shot["video_path"] = output_path
            print(f"[Pipeline] Shot {shot.get('id')}: mock video generated ({shot_duration}s)")
        else:
            # Submit once, poll persistently (no re-submit on transient errors)
            print(f"[Pipeline] Shot {shot.get('id')}: submitting to model={self.video_provider.model_id}, task_id={result.task_id}")
            video_url = None
            poll_failures = 0
            for poll in range(180):  # 180 × 5s = 15 minutes max
                try:
                    status_result = await self.video_provider.get_status(result.task_id)
                    poll_failures = 0
                    if status_result.status == "succeeded":
                        video_url = status_result.video_url
                        print(f"[Pipeline] Shot {shot.get('id')}: succeeded after {poll*5}s")
                        break
                    elif status_result.status == "failed":
                        raise RuntimeError(f"VolcEngine task {result.task_id} failed for shot {shot['id']}")
                    await asyncio.sleep(5)
                except RuntimeError:
                    raise
                except Exception as e:
                    poll_failures += 1
                    if poll_failures >= 20:
                        raise RuntimeError(f"Shot {shot['id']}: status check failed 20 times in a row: {e}")
                    print(f"[Pipeline] Shot {shot.get('id')} poll {poll}: transient error ({poll_failures}/20): {e}")
                    await asyncio.sleep(5)

            if not video_url:
                raise RuntimeError(f"Shot {shot['id']} video not ready after 15 minutes (task_id={result.task_id})")

            video_data = await self.video_provider.download(result.task_id)
            output_path = os.path.join(
                SETTINGS.TEMP_DIR, f"shot_{shot['id']}_{uuid.uuid4().hex[:8]}.mp4"
            )
            os.makedirs(SETTINGS.TEMP_DIR, exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(video_data)
            self.video_paths.append(output_path)
            shot["video_path"] = output_path
            print(f"[Pipeline] Shot {shot.get('id')}: video downloaded ({len(video_data)} bytes)")

        # Get actual video duration — critical for subtitle sync
        actual_dur = await video_composer._get_duration(output_path)
        if actual_dur > 0:
            shot["duration"] = actual_dur
            print(f"[Pipeline] Shot {shot.get('id')}: actual duration={actual_dur:.2f}s (planned={duration}s)")
        else:
            print(f"[Pipeline] Shot {shot.get('id')}: could not probe duration, using planned={duration}s")

        shot["status"] = "completed"
        return True

    async def _generate_tts(
        self,
        task_id: str,
        tts_api_key: Optional[str] = None,
        tts_base_url: Optional[str] = None,
        tts_model_id: Optional[str] = None,
        tts_voice: Optional[str] = None,
    ):
        """Generate TTS audio for all shots."""
        from app.services.tts_service import TTSService

        # Use frontend overrides or fall back to global settings
        _api_key = tts_api_key or SETTINGS.ALIYUN_TTS_API_KEY
        _model = tts_model_id or SETTINGS.ALIYUN_TTS_MODEL
        _base_url = tts_base_url or SETTINGS.ALIYUN_TTS_URL
        _voice = tts_voice or SETTINGS.ALIYUN_TTS_VOICE or "Cherry"

        # Create a TTS instance with per-request config
        tts = TTSService(provider="aliyun", config={
            "api_key": _api_key,
            "model": _model,
            "base_url": _base_url,
            "voice": _voice,
        })

        print(f"[Pipeline] TTS: model={_model}, voice={_voice}, base_url={_base_url}")

        self.audio_paths = []
        for i, shot in enumerate(self.shots):
            if not isinstance(shot, dict):
                self.audio_paths.append("")
                continue

            text = shot.get("dialogue") or shot.get("narration")
            if text:
                try:
                    result = await tts.synthesize(
                        text=text,
                        voice_id=_voice
                    )
                    if isinstance(result, dict):
                        audio_path = result.get("audio_path", "")
                        audio_dur = result.get("duration", 0)
                        shot["audio_path"] = audio_path
                        shot["audio_duration"] = audio_dur
                        self.audio_paths.append(audio_path)
                        print(f"[Pipeline] TTS shot {shot.get('id')}: {len(text)} chars → {audio_dur:.2f}s (video={shot.get('duration', '?')}s)")
                    else:
                        self.audio_paths.append("")
                except Exception as e:
                    print(f"[Pipeline] TTS failed for shot {shot.get('id')}: {e}")
                    self.audio_paths.append("")
            else:
                self.audio_paths.append("")

        # Save intermediate state
        story_id = self.story.get("id", "")
        if story_id:
            story_cache.save(story_id, self.story)

    async def _generate_bgm(self, task_id: str, bgm_path: Optional[str] = None):
        """Get BGM audio file."""
        update_task(task_id, current_step="bgm", progress=70)

        bgm_result = await bgm_service.generate_bgm(
            mood=self.story.get("tone", "轻松"),
            duration=self.story.get("duration", 180),
            bgm_path=bgm_path
        )
        self.actual_bgm_path = bgm_result.get("audio_path")
        self.story["bgm_path"] = self.actual_bgm_path
        self.story["bgm_mood"] = self.story.get("tone", "轻松")

    def _generate_subtitles(self, task_id: str):
        """Generate SRT subtitles for successful shots only."""
        update_task(task_id, current_step="subtitles", progress=80)
        # Only include shots with valid video to keep subtitle timing in sync
        successful_shots = [
            s for s in self.shots
            if isinstance(s, dict) and s.get("video_path") and os.path.exists(s.get("video_path", ""))
        ]
        skipped = len(self.shots) - len(successful_shots)
        if skipped:
            print(f"[Pipeline] Subtitles: {len(successful_shots)} shots (skipped {skipped} failed)")
        self.subtitle_path = subtitle_service.generate_srt(successful_shots)

    async def _compose_final(self, task_id: str, story_id: str):
        """Compose the final video."""
        from datetime import datetime

        update_task(task_id, current_step="composing", progress=85)

        # Only include shots with valid video files
        video_paths = []
        audio_paths = []
        transitions = []
        for shot in self.shots:
            if not isinstance(shot, dict):
                continue
            vp = shot.get("video_path", "") or ""
            if vp and os.path.exists(vp):
                video_paths.append(vp)
                audio_paths.append(shot.get("audio_path", "") or "")
                transitions.append(shot.get("transition", "淡入淡出"))

        print(f"[Pipeline] Composing: {len(video_paths)} valid videos, BGM: {self.actual_bgm_path}")

        compose_result = await video_composer.compose(
            video_paths=video_paths,
            audio_paths=audio_paths,
            subtitle_path=self.subtitle_path,
            transitions=transitions,
            bgm_path=self.actual_bgm_path
        )

        final_path = compose_result.get("output_path")
        print(f"[Pipeline] Composition complete: {final_path}")

        update_task(
            task_id,
            status="completed",
            progress=100,
            current_step="completed",
            final_video_path=final_path,
            completed_at=datetime.now().isoformat()
        )

        self.story["final_video_path"] = final_path
        story_cache.save(story_id, self.story)
