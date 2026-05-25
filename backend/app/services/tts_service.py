"""
TTS Service - Text-to-Speech synthesis
"""
import asyncio
import os
import uuid
from typing import Optional, Dict, Any

from app.core.config import get_settings

SETTINGS = get_settings()


class TTSService:
    """Text-to-Speech synthesis service"""

    def __init__(self, provider: str = None, config: dict = None):
        self.provider = provider or SETTINGS.TTS_PROVIDER
        self.config = config or {}
        self.output_dir = SETTINGS.TEMP_DIR
        os.makedirs(self.output_dir, exist_ok=True)

    def _get(self, key: str, default: str = "") -> str:
        """Get config value: per-request override > .env default"""
        return self.config.get(key) or default

    async def synthesize(
        self,
        text: str,
        voice_id: str = "Cherry",
        speed: float = 1.0,
        pitch: float = 0.0
    ) -> Dict[str, Any]:
        output_path = os.path.join(
            self.output_dir,
            f"tts_{uuid.uuid4().hex[:8]}.mp3"
        )

        if self.provider == "aliyun":
            return await self._aliyun_tts(text, voice_id, speed, pitch, output_path)
        elif self.provider == "volcengine":
            return await self._volcengine_tts(text, voice_id, speed, pitch, output_path)
        else:
            return await self._mock_tts(text, output_path)

    async def batch_synthesize(
        self,
        texts: list[str],
        voice_id: str = "Cherry"
    ) -> list[Dict[str, Any]]:
        """Batch synthesize multiple texts"""
        tasks = [
            self.synthesize(text, voice_id)
            for text in texts
        ]
        return await asyncio.gather(*tasks)

    async def _aliyun_tts(
        self,
        text: str,
        voice_id: str,
        speed: float,
        pitch: float,
        output_path: str
    ) -> Dict[str, Any]:
        """Aliyun DashScope TTS implementation"""
        import dashscope
        import base64

        api_key = self._get("api_key", SETTINGS.ALIYUN_TTS_API_KEY)
        model = self._get("model", SETTINGS.ALIYUN_TTS_MODEL)
        base_url = self._get("base_url", SETTINGS.ALIYUN_TTS_URL)
        voice = voice_id or self._get("voice", SETTINGS.ALIYUN_TTS_VOICE)
        language = SETTINGS.ALIYUN_TTS_LANGUAGE

        dashscope.base_http_api_url = base_url

        print(f"[TTS] Aliyun TTS: model={model}, voice={voice}, text_len={len(text)}")

        audio_chunks = []

        def _stream_tts():
            response = dashscope.MultiModalConversation.call(
                model=model,
                api_key=api_key,
                text=text,
                voice=voice,
                language_type=language,
                stream=True
            )

            for chunk in response:
                if chunk.output is not None:
                    audio = chunk.output.audio
                    if audio and audio.data is not None:
                        wav_bytes = base64.b64decode(audio.data)
                        audio_chunks.append(wav_bytes)

                    if hasattr(chunk.output, 'finish_reason') and chunk.output.finish_reason == "stop":
                        print("[TTS] Stream finished")
                        break

        await asyncio.to_thread(_stream_tts)

        if audio_chunks:
            with open(output_path, 'wb') as f:
                for chunk in audio_chunks:
                    f.write(chunk)

            total_duration = sum(len(chunk) / 24000 for chunk in audio_chunks)

            return {
                "success": True,
                "audio_path": output_path,
                "duration": total_duration,
                "text": text
            }
        else:
            raise Exception("No audio data received from TTS API")

    async def _volcengine_tts(
        self,
        text: str,
        voice_id: str,
        speed: float,
        pitch: float,
        output_path: str
    ) -> Dict[str, Any]:
        """VolcEngine TTS - placeholder"""
        return await self._mock_tts(text, output_path)

    async def _mock_tts(
        self,
        text: str,
        output_path: str
    ) -> Dict[str, Any]:
        """Mock TTS for testing without API keys"""
        await asyncio.sleep(0.1)

        import wave
        import struct

        duration = max(1, len(text) * 0.1)
        sample_rate = 24000
        num_channels = 1
        num_samples = int(sample_rate * duration)

        wav_path = output_path.replace(".mp3", ".wav")
        with wave.open(wav_path, 'w') as wav_file:
            wav_file.setnchannels(num_channels)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            for _ in range(num_samples):
                wav_file.writeframes(struct.pack('<h', 0))

        return {
            "success": True,
            "audio_path": wav_path,
            "duration": duration,
            "text": text
        }


class BGMService:
    """Background music generation service"""

    def __init__(self):
        self.output_dir = SETTINGS.TEMP_DIR
        os.makedirs(self.output_dir, exist_ok=True)

    async def generate_bgm(
        self,
        mood: str = "轻松",
        duration: int = 180,
        bpm: Optional[int] = None,
        bgm_path: Optional[str] = None
    ) -> Dict[str, Any]:
        if bgm_path and os.path.exists(bgm_path):
            return {
                "success": True,
                "audio_path": bgm_path,
                "duration": duration,
                "mood": mood
            }

        output_path = os.path.join(
            self.output_dir,
            f"bgm_{uuid.uuid4().hex[:8]}.wav"
        )

        await asyncio.sleep(0.1)

        import wave
        import struct

        sample_rate = 24000
        num_channels = 2
        num_samples = int(sample_rate * duration)

        with wave.open(output_path, 'w') as wav_file:
            wav_file.setnchannels(num_channels)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            for _ in range(num_samples):
                wav_file.writeframes(struct.pack('<hh', 0, 0))

        return {
            "success": True,
            "audio_path": output_path,
            "duration": duration,
            "mood": mood
        }


# Global instances
tts_service = TTSService()
bgm_service = BGMService()
