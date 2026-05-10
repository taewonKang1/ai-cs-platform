"""
OpenAI LLM Client
"""
import openai
from openai import AsyncOpenAI

from app.core.config import settings


class OpenAIClient:
    """Client for OpenAI API interactions"""

    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> str:
        """Generate text using OpenAI"""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            return response.choices[0].message.content
        except Exception as e:
            # Fallback or error handling
            raise Exception(f"OpenAI API error: {str(e)}")