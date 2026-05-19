"""OpenAI LLM Client."""
from openai import AsyncOpenAI

from app.core.config import settings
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

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        model_tier: str = "balanced",
        **kwargs
    ) -> str:
        """Generate text using OpenAI Responses API."""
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
            return response.output_text
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")
