"""OpenAI LLM Client."""
from typing import Any, Dict, Optional

from openai import AsyncOpenAI

from app.core.config import settings
from app.llm.json_utils import parse_json_object
from app.llm.router import ModelRouter


class OpenAIClient:
    """Client for OpenAI API interactions"""

    def __init__(self):
        self.client = (
            AsyncOpenAI(api_key=settings.openai_api_key)
            if settings.openai_api_key
            else None
        )
        self.model = settings.openai_model
        self.model_router = ModelRouter()
        self.last_usage: Dict[str, Any] = {}
        self.last_model_route: Optional[Dict[str, str]] = None

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        model_tier: str = "balanced",
        **kwargs
    ) -> str:
        """Generate text using OpenAI Responses API."""
        response = await self._create_response(
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            model_tier=model_tier,
            **kwargs,
        )
        return response.output_text

    async def generate_json(
        self,
        prompt: str,
        schema_name: str,
        schema: Dict[str, Any],
        temperature: float = 0.1,
        max_tokens: int = 1000,
        model_tier: str = "balanced",
        **kwargs,
    ) -> Dict[str, Any]:
        """Generate JSON using Responses API structured outputs."""
        response = await self._create_response(
            prompt=prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            model_tier=model_tier,
            text={
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "schema": schema,
                    "strict": True,
                }
            },
            **kwargs,
        )
        return parse_json_object(response.output_text)

    async def _create_response(
        self,
        prompt: str,
        temperature: float,
        max_tokens: int,
        model_tier: str,
        **kwargs,
    ):
        if self.client is None:
            raise RuntimeError("OPENAI_API_KEY is not configured")

        route = self.model_router.resolve(model_tier)
        try:
            response = await self.client.responses.create(
                model=route.model,
                input=prompt,
                temperature=temperature,
                max_output_tokens=max_tokens,
                reasoning={"effort": route.reasoning_effort},
                **kwargs
            )
            self.last_model_route = {
                "tier": route.tier,
                "model": route.model,
                "reasoning_effort": route.reasoning_effort,
            }
            self.last_usage = self._usage_to_dict(getattr(response, "usage", None))
            return response
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")

    def _usage_to_dict(self, usage) -> Dict[str, Any]:
        if usage is None:
            return {}
        if hasattr(usage, "model_dump"):
            return usage.model_dump()
        if isinstance(usage, dict):
            return usage
        return {
            key: getattr(usage, key)
            for key in ("input_tokens", "output_tokens", "total_tokens")
            if hasattr(usage, key)
        }
