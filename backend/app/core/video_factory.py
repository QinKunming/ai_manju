"""
Video Provider Factory
"""
import asyncio
from typing import Protocol, Any
from abc import ABC, abstractmethod


class VideoResult:
    def __init__(self, task_id: str, status: str, video_url: str = None):
        self.task_id = task_id
        self.status = status
        self.video_url = video_url


class VideoProvider(ABC):
    """Abstract base class for video generation providers"""

    @abstractmethod
    async def generate(self, prompt: str, duration: int = 5, **kwargs) -> VideoResult:
        """Generate a video from prompt"""
        pass

    @abstractmethod
    async def get_status(self, task_id: str) -> VideoResult:
        """Check the status of a video generation task"""
        pass

    @abstractmethod
    async def download(self, task_id: str) -> bytes:
        """Download the generated video"""
        pass


class JimengProvider(VideoProvider):
    """ByteDance Jimeng (即梦) video generation API"""

    BASE_URL = "https://api.jimeng.jianying.com"

    def __init__(self, api_key: str, api_secret: str):
        self.api_key = api_key
        self.api_secret = api_secret

    async def generate(self, prompt: str, duration: int = 5, **kwargs) -> VideoResult:
        """Generate video using Jimeng API"""
        import httpx

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": "jimeng-2.0",
            "prompt": prompt,
            "duration": duration,
            "aspect_ratio": "16:9",
            "resolution": "720p",
            **kwargs
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.BASE_URL}/v1/video/generate",
                json=payload,
                headers=headers
            )

            if response.status_code != 200:
                raise Exception(f"Jimeng API error: {response.text}")

            data = response.json()
            return VideoResult(
                task_id=data.get("task_id", ""),
                status=data.get("status", "processing")
            )

    async def get_status(self, task_id: str) -> VideoResult:
        """Check Jimeng task status"""
        import httpx

        headers = {
            "Authorization": f"Bearer {self.api_key}",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.BASE_URL}/v1/video/task/{task_id}",
                headers=headers
            )

            data = response.json()
            return VideoResult(
                task_id=task_id,
                status=data.get("status", "processing"),
                video_url=data.get("video_url")
            )

    async def download(self, task_id: str) -> bytes:
        """Download video from Jimeng"""
        status = await self.get_status(task_id)
        if not status.video_url:
            raise Exception("Video not ready for download")

        import httpx
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.get(status.video_url)
            return response.content


class KlingProvider(VideoProvider):
    """Kuaishou Kling (可灵) video generation API"""

    BASE_URL = "https://api.kling.ai/v1"

    def __init__(self, api_key: str):
        self.api_key = api_key

    async def generate(self, prompt: str, duration: int = 5, **kwargs) -> VideoResult:
        import httpx

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "prompt": prompt,
            "duration": duration,
            "aspect_ratio": "16:9",
            **kwargs
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.BASE_URL}/video/generation",
                json=payload,
                headers=headers
            )

            data = response.json()
            return VideoResult(
                task_id=data.get("task_id", ""),
                status=data.get("status", "processing")
            )

    async def get_status(self, task_id: str) -> VideoResult:
        import httpx

        headers = {"Authorization": f"Bearer {self.api_key}"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(
                f"{self.BASE_URL}/video/task/{task_id}",
                headers=headers
            )

            data = response.json()
            return VideoResult(
                task_id=task_id,
                status=data.get("status", "processing"),
                video_url=data.get("video_url")
            )

    async def download(self, task_id: str) -> bytes:
        status = await self.get_status(task_id)
        if not status.video_url:
            raise Exception("Video not ready")

        import httpx
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.get(status.video_url)
            return response.content


class VolcEngineProvider(VideoProvider):
    """Volc Engine (火山引擎) Seedance 文生视频/图生视频API"""

    BASE_URL = "https://ark.cn-beijing.volces.com/api/plan/v3"

    def __init__(
        self,
        api_key: str,
        region: str = "cn-beijing",
        model_id: str = "doubao-seedance-1-5-pro-251215",
        image_model_id: str = "doubao-seedream-5-0-260128",
        base_url: str = None,
    ):
        self.api_key = api_key
        self.region = region
        self.model_id = model_id
        self.image_model_id = image_model_id
        self.base_url = base_url or self.BASE_URL
        # 延迟导入，只在实际使用时导入
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from volcenginesdkarkruntime import Ark
            self._client = Ark(
                base_url=self.base_url,
                api_key=self.api_key
            )
        return self._client

    async def generate_image(
        self,
        prompt: str,
        reference_image_url: str = None,
        **kwargs
    ) -> dict:
        """
        Generate image using Volc Engine image generation API.

        Args:
            prompt: Text prompt for image generation
            reference_image_url: URL of reference image for i2i mode (optional)
            **kwargs: Additional parameters (size, output_format, etc.)

        Returns:
            Dict with image_url and image_data (bytes)
        """
        def _call():
            if reference_image_url:
                # Image-to-Image mode - use reference image
                return self.client.images.generate(
                    model=self.image_model_id,
                    prompt=prompt,
                    image=reference_image_url,
                    size="2K",
                    output_format="png",
                    response_format="url",
                    watermark=False,
                    **kwargs
                )
            else:
                # Text-to-Image mode
                return self.client.images.generate(
                    model=self.image_model_id,
                    prompt=prompt,
                    size="2K",
                    output_format="png",
                    response_format="url",
                    watermark=False,
                    **kwargs
                )

        response = await asyncio.to_thread(_call)

        # 获取图片URL
        image_url = None
        if hasattr(response, 'data') and response.data:
            image_url = response.data[0].url if hasattr(response.data[0], 'url') else None

        # 下载图片数据
        image_data = None
        if image_url:
            import httpx
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.get(image_url)
                image_data = resp.content

        return {
            "image_url": image_url,
            "image_data": image_data
        }

    async def generate(
        self,
        prompt: str,
        duration: int = 5,
        first_frame_url: str = None,
        **kwargs
    ) -> VideoResult:
        """
        Generate video using Volc Engine Seedance API.

        Args:
            prompt: Text prompt for video generation
            duration: Video duration in seconds
            first_frame_url: URL of first frame image for i2v mode (optional)
            **kwargs: Additional parameters

        Returns:
            VideoResult with task_id and status
        """
        def _call():
            if first_frame_url:
                # Image-to-Video (i2v) mode - use first frame
                content = [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": first_frame_url}}
                ]
                generate_audio = False  # 音频由TTS处理，保证一致性
            else:
                # Text-to-Video (t2v) mode
                content = [{"type": "text", "text": prompt}]
                generate_audio = True

            return self.client.content_generation.tasks.create(
                model=self.model_id,
                content=content,
                ratio="16:9",
                duration=duration,
                watermark=False,
                generate_audio=generate_audio,
                **kwargs
            )

        response = await asyncio.to_thread(_call)

        # response 是 ContentGenerationTaskID 对象，只有 id 属性
        # 状态需要通过 get_status 查询
        return VideoResult(
            task_id=response.id,
            status="pending"  # 初始状态，之后通过 get_status 查询
        )

    async def get_status(self, task_id: str) -> VideoResult:
        """Check Volc Engine task status"""
        def _call():
            return self.client.content_generation.tasks.get(task_id=task_id)

        response = await asyncio.to_thread(_call)

        video_url = None
        # 从 response.content 获取 video_url
        if hasattr(response, 'content') and response.content:
            video_url = getattr(response.content, 'video_url', None)

        return VideoResult(
            task_id=task_id,
            status=response.status,
            video_url=video_url
        )

    async def download(self, task_id: str) -> bytes:
        """Download video from Volc Engine"""
        status = await self.get_status(task_id)
        if not status.video_url:
            raise Exception("Video not ready for download")

        import httpx
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.get(status.video_url)
            return response.content


class MockVideoProvider(VideoProvider):
    """Mock provider for testing without API keys"""

    async def generate(self, prompt: str, duration: int = 5, **kwargs) -> VideoResult:
        import asyncio
        await asyncio.sleep(1)  # Simulate API delay
        return VideoResult(
            task_id=f"mock_{hash(prompt) % 100000}",
            status="completed",
            video_url="https://example.com/mock_video.mp4"
        )

    async def get_status(self, task_id: str) -> VideoResult:
        return VideoResult(task_id=task_id, status="completed")

    async def download(self, task_id: str) -> bytes:
        # Return empty bytes for mock
        return b"mock_video_content"


class VideoProviderFactory:
    """Factory to create video provider instances"""

    PROVIDERS = {
        "jimeng": JimengProvider,
        "kling": KlingProvider,
        "volcengine": VolcEngineProvider,
        "mock": MockVideoProvider,
    }

    @classmethod
    def create(cls, provider_name: str, config: dict) -> VideoProvider:
        provider_class = cls.PROVIDERS.get(provider_name, MockVideoProvider)
        return provider_class(**config)

    @classmethod
    def get_available_providers(cls) -> list[str]:
        return list(cls.PROVIDERS.keys())
