"""
LLM Client for AI Manga Drama
"""
import json
import asyncio
from typing import Optional
from openai import OpenAI
import anthropic


class LLMClient:
    """Unified LLM client supporting OpenAI-compatible APIs and Anthropic"""

    def __init__(
        self,
        provider: str,
        api_key: str,
        model: str = "gpt-4o",
        base_url: str = None,
        timeout: float = 600.0
    ):
        self.provider = provider
        self.model = model
        self.base_url = base_url
        self.timeout = timeout

        if provider == "openai" or provider == "openai-compatible":
            # OpenAI 或兼容 OpenAI API 的服务（如智谱GLM、阿里通义等）
            self.client = OpenAI(
                api_key=api_key,
                base_url=base_url if base_url else None,
                timeout=timeout
            )
        elif provider == "anthropic":
            self.client = anthropic.Anthropic(
                api_key=api_key,
                timeout=timeout
            )
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")

    async def chat(self, system: str, user: str) -> str:
        """Send a chat request and return the response"""

        def _call_openai():
            return self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user}
                ],
                temperature=0.8,
                max_tokens=8192
            )

        def _call_anthropic():
            return self.client.messages.create(
                model=self.model,
                max_tokens=8192,
                system=system,
                messages=[{"role": "user", "content": user}]
            )

        try:
            if self.provider == "anthropic":
                response = await asyncio.wait_for(
                    asyncio.to_thread(_call_anthropic),
                    timeout=self.timeout
                )
                return response.content[0].text
            else:
                response = await asyncio.wait_for(
                    asyncio.to_thread(_call_openai),
                    timeout=self.timeout
                )
                return response.choices[0].message.content
        except asyncio.TimeoutError:
            raise TimeoutError(f"LLM request timed out after {self.timeout}s")


def create_llm_client(
    provider: str,
    api_key: str,
    model: str = None,
    base_url: str = None,
    timeout: float = 600.0
) -> LLMClient:
    """Factory function to create LLM client"""
    if provider == "openai":
        model = model or "gpt-4o"
    elif provider == "anthropic":
        model = model or "claude-3-5-sonnet-20241022"
    elif provider in ("zhipu", "qwen", "deepseek", "minimax", "openai-compatible"):
        model = model or "default"

    return LLMClient(provider, api_key, model, base_url, timeout)
