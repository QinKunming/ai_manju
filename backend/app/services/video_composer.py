"""
Video Composer Service - Concatenate shots and add audio/subtitles using FFmpeg

Audio mixing strategy: per-shot mixing to eliminate timing drift.
Instead of using adelay to position TTS audio on the concatenated video,
we mix each shot's TTS with its own video first, then concatenate.
This guarantees perfect audio-video sync with zero overlap.
"""
import asyncio
import os
import subprocess
import uuid
from typing import List, Optional

from app.core.config import get_settings

SETTINGS = get_settings()


def _get_ffmpeg_path() -> str:
    """Get FFmpeg path, trying imageio_ffmpeg as fallback"""
    # 1. If user specified a real path in .env, use it
    if SETTINGS.FFMPEG_PATH and SETTINGS.FFMPEG_PATH != "ffmpeg" and os.path.isfile(SETTINGS.FFMPEG_PATH):
        return SETTINGS.FFMPEG_PATH
    # 2. Try imageio_ffmpeg bundled binary
    try:
        import imageio_ffmpeg
        path = imageio_ffmpeg.get_ffmpeg_exe()
        if os.path.isfile(path):
            return path
    except (ImportError, Exception):
        pass
    # 3. Fallback to system PATH
    return "ffmpeg"


def _get_ffprobe_path(ffmpeg_path: str) -> Optional[str]:
    """Get ffprobe path from ffmpeg path. Returns None if not available."""
    candidates = [
        ffmpeg_path.replace("ffmpeg.exe", "ffprobe.exe"),
        ffmpeg_path.replace("ffmpeg", "ffprobe"),
    ]
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return None


class VideoComposer:
    """Service to compose final video from shots using FFmpeg"""

    def __init__(self, ffmpeg_path: str = None):
        self.ffmpeg_path = ffmpeg_path or _get_ffmpeg_path()
        self.ffprobe_path = _get_ffprobe_path(self.ffmpeg_path)
        self.output_dir = SETTINGS.VIDEO_OUTPUT_DIR
        self.temp_dir = SETTINGS.TEMP_DIR

        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.temp_dir, exist_ok=True)

    async def compose(
        self,
        video_paths: List[str],
        audio_paths: List[str],
        subtitle_path: Optional[str],
        transitions: List[str],
        bgm_path: Optional[str] = None,
        output_filename: Optional[str] = None,
        video_durations: List[float] = None
    ) -> dict:
        """
        Compose final video using per-shot audio mixing strategy.

        Steps:
        1. Sort shots by number
        2. For each shot: mix video + TTS audio (if exists) → shot_with_audio.mp4
        3. Concatenate all shot clips
        4. Overlay BGM (if exists) at 30% volume
        5. Burn subtitles (if exists)
        """
        if not video_paths:
            raise ValueError("No video paths provided")

        # Filter out empty/invalid paths
        valid_entries = []
        for i, vp in enumerate(video_paths):
            if vp and os.path.exists(vp):
                ap = audio_paths[i] if i < len(audio_paths) else None
                valid_entries.append((vp, ap))

        if not valid_entries:
            raise ValueError("No valid video files found")

        # Sort by shot number in filename
        def get_shot_number(path):
            try:
                basename = os.path.basename(path)
                parts = basename.split("_")
                if len(parts) >= 2:
                    return int(parts[1])
            except (ValueError, IndexError):
                pass
            return 0

        valid_entries.sort(key=lambda x: get_shot_number(x[0]))
        video_paths = [e[0] for e in valid_entries]
        audio_paths = [e[1] for e in valid_entries]

        print(f"[Compose] Processing {len(video_paths)} shots (per-shot audio mixing)")

        # Generate output path
        if not output_filename:
            output_filename = f"manga_drama_{uuid.uuid4().hex[:8]}.mp4"
        output_path = os.path.abspath(os.path.join(self.output_dir, output_filename))

        # Step 1: Mix each shot's video with its TTS audio
        mixed_clips = []
        actual_durations = []
        for i, (vp, ap) in enumerate(zip(video_paths, audio_paths)):
            mixed_clip = os.path.abspath(os.path.join(
                self.temp_dir, f"shot_mixed_{i}_{uuid.uuid4().hex[:6]}.mp4"
            ))

            # Get actual video duration — video is the duration master
            video_dur = await self._get_duration(vp)
            actual_durations.append(video_dur)

            if ap and os.path.exists(ap):
                audio_dur = await self._get_duration(ap)
                print(f"[Compose] Shot {i}: video={video_dur:.2f}s, audio={audio_dur:.2f}s")

                # Trim audio to video length if needed, then pad silence to exact video duration
                filter_str = f"[1:a]atrim=end={video_dur:.3f},apad=whole_dur={video_dur:.3f}[aout]"
                await self._run_ffmpeg([
                    self.ffmpeg_path,
                    "-i", vp,
                    "-i", ap,
                    "-filter_complex", filter_str,
                    "-map", "0:v",
                    "-map", "[aout]",
                    "-c:v", "libx264",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-y",
                    mixed_clip
                ])
            else:
                # No audio for this shot - add silent audio track for concat compatibility
                print(f"[Compose] Shot {i}: video only ({video_dur:.2f}s), adding silent track")
                if self._has_audio_stream(vp):
                    await self._run_ffmpeg([
                        self.ffmpeg_path,
                        "-i", vp,
                        "-c:v", "libx264",
                        "-c:a", "aac",
                        "-b:a", "192k",
                        "-y",
                        mixed_clip
                    ])
                else:
                    await self._run_ffmpeg([
                        self.ffmpeg_path,
                        "-i", vp,
                        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                        "-c:v", "libx264",
                        "-c:a", "aac",
                        "-b:a", "192k",
                        "-map", "0:v",
                        "-map", "1:a",
                        "-t", f"{video_dur:.3f}",
                        "-y",
                        mixed_clip
                    ])

            mixed_clips.append(mixed_clip)

        total_planned = sum(actual_durations)
        print(f"[Compose] Total planned duration: {total_planned:.2f}s ({len(mixed_clips)} clips)")

        # Step 2: Concatenate all mixed clips
        concat_list_path = os.path.abspath(os.path.join(self.temp_dir, "concat_list.txt"))
        with open(concat_list_path, "w", encoding="utf-8") as f:
            for clip in mixed_clips:
                abs_path = clip.replace("\\", "/")
                f.write(f"file '{abs_path}'\n")

        concat_output = os.path.abspath(os.path.join(self.temp_dir, "concat_video.mp4"))
        await self._run_ffmpeg([
            self.ffmpeg_path,
            "-f", "concat",
            "-safe", "0",
            "-i", concat_list_path,
            "-c:v", "libx264",
            "-c:a", "aac",
            "-y",
            concat_output
        ])

        # Step 3: Overlay BGM if provided
        has_bgm = bgm_path and os.path.exists(bgm_path)
        after_bgm = concat_output

        if has_bgm:
            print("[Compose] Overlaying BGM at 30% volume")
            bgm_output = os.path.abspath(os.path.join(self.temp_dir, "with_bgm.mp4"))
            await self._run_ffmpeg([
                self.ffmpeg_path,
                "-i", concat_output,
                "-i", bgm_path,
                "-filter_complex", "[1:a]volume=0.3[BGM];[0:a][BGM]amix=inputs=2:duration=first:dropout_transition=0[aout]",
                "-map", "0:v",
                "-map", "[aout]",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-y",
                bgm_output
            ])
            after_bgm = bgm_output

        # Step 4: Burn subtitles if provided
        final_output = output_path
        if subtitle_path and os.path.exists(subtitle_path):
            print("[Compose] Burning subtitles")
            try:
                rel_after = os.path.relpath(after_bgm)
                rel_sub = os.path.relpath(subtitle_path).replace("\\", "/")
                rel_final = os.path.relpath(output_path)
            except ValueError:
                rel_after = after_bgm
                rel_sub = subtitle_path.replace("\\", "/")
                rel_final = output_path

            result = await asyncio.to_thread(
                lambda: subprocess.run([
                    self.ffmpeg_path,
                    "-i", rel_after,
                    "-vf", f"subtitles={rel_sub}",
                    "-c:a", "copy",
                    "-y", rel_final
                ], capture_output=True)
            )

            if result.returncode != 0:
                print(f"[Compose] Subtitle burn failed, using video without subtitles: {result.stderr.decode()[:500]}")
                # Fall back to copying the video without subtitles
                import shutil
                shutil.copy2(after_bgm, final_output)
        else:
            # Just copy/rename the bgm output to final output
            if after_bgm != final_output:
                import shutil
                shutil.copy2(after_bgm, final_output)

        # Get final duration
        duration = await self._get_duration(final_output)

        # Cleanup temp mixed clips
        for clip in mixed_clips:
            try:
                if os.path.exists(clip):
                    os.remove(clip)
            except OSError:
                pass

        return {
            "success": True,
            "output_path": final_output,
            "duration": duration,
            "filename": os.path.basename(final_output)
        }

    def _has_audio_stream(self, video_path: str) -> bool:
        """Check if a video file has an audio stream"""
        if not self.ffprobe_path:
            return False
        try:
            result = subprocess.run(
                [self.ffprobe_path, "-v", "error", "-select_streams", "a",
                 "-show_entries", "stream=codec_type", "-of", "csv=p=0", video_path],
                capture_output=True, text=True, timeout=10
            )
            return bool(result.stdout.strip())
        except Exception:
            return False

    async def _run_ffmpeg(self, cmd: List[str]) -> None:
        """Execute FFmpeg command"""
        import sys
        cmd_str = " ".join(str(c) for c in cmd)
        print(f"[FFmpeg] CMD: {cmd_str[:300]}...")
        sys.stdout.flush()

        try:
            process = await asyncio.to_thread(
                lambda: subprocess.run(cmd, capture_output=True)
            )
        except Exception as e:
            raise RuntimeError(f"FFmpeg subprocess error: {e}")

        if process.returncode != 0:
            error_msg = process.stderr.decode("utf-8", errors="replace") if process.stderr else "Unknown FFmpeg error"
            print(f"[FFmpeg] ERROR returncode={process.returncode}:")
            print(error_msg[:1000])
            sys.stdout.flush()
            raise RuntimeError(f"FFmpeg error (code {process.returncode}): {error_msg[:500]}")

    async def _get_duration(self, video_path: str) -> float:
        """Get video duration. Uses ffprobe if available, otherwise ffmpeg."""
        if self.ffprobe_path:
            try:
                result = await asyncio.to_thread(
                    lambda: subprocess.run(
                        [self.ffprobe_path, "-v", "error",
                         "-show_entries", "format=duration",
                         "-of", "default=noprint_wrappers=1:nokey=1",
                         video_path],
                        capture_output=True, text=True, timeout=10
                    )
                )
                return float(result.stdout.strip())
            except (ValueError, subprocess.TimeoutExpired, Exception):
                pass

        # Fallback: use ffmpeg to get duration
        try:
            result = await asyncio.to_thread(
                lambda: subprocess.run(
                    [self.ffmpeg_path, "-i", video_path, "-f", "null", "-"],
                    capture_output=True, text=True, timeout=30
                )
            )
            # Parse "  Duration: HH:MM:SS.mm, " from stderr
            import re
            match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", result.stderr)
            if match:
                h, m, s = int(match.group(1)), int(match.group(2)), float(match.group(3))
                return h * 3600 + m * 60 + s
        except Exception:
            pass

        return 0.0

    async def add_subtitles(
        self,
        video_path: str,
        subtitle_path: str,
        output_path: Optional[str] = None
    ) -> str:
        """Add subtitles to a video"""
        if not output_path:
            output_path = video_path.replace(".mp4", "_subtitled.mp4")

        await self._run_ffmpeg([
            self.ffmpeg_path,
            "-i", video_path,
            "-vf", f"subtitles={subtitle_path}",
            "-c:a", "copy",
            "-y",
            output_path
        ])

        return output_path


# Global instance
video_composer = VideoComposer()
