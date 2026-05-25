"""
Subtitle Service - Generate SRT subtitles from shots
"""
import os
import uuid
from typing import List, Dict, Any

from app.core.config import get_settings

SETTINGS = get_settings()


class SubtitleService:
    """Service to generate and burn subtitles"""

    def __init__(self):
        self.output_dir = SETTINGS.TEMP_DIR
        os.makedirs(self.output_dir, exist_ok=True)

    def generate_srt(
        self,
        shots: List[Dict[str, Any]],
        start_time: float = 0.0
    ) -> str:
        """
        Generate SRT subtitle file from shots

        Args:
            shots: List of shot dicts with dialogue/narration and duration
            start_time: Start time offset in seconds

        Returns:
            Path to generated SRT file
        """
        srt_content = []
        current_time = start_time
        subtitle_index = 1

        for shot in shots:
            # Get dialogue or narration
            text = shot.get("dialogue") or shot.get("narration")
            if not text:
                current_time += shot.get("duration", 5)
                continue

            # Format time codes
            start = self._format_time(current_time)
            end_time = current_time + shot.get("duration", 5)
            end = self._format_time(end_time)

            # Add subtitle entry
            srt_content.append(f"{subtitle_index}")
            srt_content.append(f"{start} --> {end}")
            srt_content.append(text)
            srt_content.append("")  # Empty line between entries

            subtitle_index += 1
            current_time = end_time

        # Write to file
        output_path = os.path.join(
            self.output_dir,
            f"subtitles_{uuid.uuid4().hex[:8]}.srt"
        )

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(srt_content))

        return output_path

    def _format_time(self, seconds: float) -> str:
        """Format seconds as SRT time code (HH:MM:SS,mmm)"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)

        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    async def burn_subtitles(
        self,
        video_path: str,
        subtitle_path: str,
        output_path: str = None
    ) -> str:
        """
        Burn subtitles into video using FFmpeg

        Args:
            video_path: Path to input video
            subtitle_path: Path to SRT subtitle file
            output_path: Path to output video

        Returns:
            Path to output video with burned subtitles
        """
        if not output_path:
            output_path = video_path.replace(".mp4", "_subtitled.mp4")

        import asyncio

        cmd = [
            SETTINGS.FFMPEG_PATH,
            "-i", video_path,
            "-vf", f"subtitles={subtitle_path}",
            "-c:a", "copy",
            "-y",
            output_path
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        _, stderr = await process.communicate()

        if process.returncode != 0:
            raise RuntimeError(f"FFmpeg subtitle burn failed: {stderr.decode()}")

        return output_path


# Global instance
subtitle_service = SubtitleService()
