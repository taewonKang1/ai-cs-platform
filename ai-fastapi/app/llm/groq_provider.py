from app.core.config import get_settings
from app.llm.base import BaseLLMProvider, LLMRequest, LLMResponse, build_rag_prompt


class GroqProvider(BaseLLMProvider):
    def generate(self, request: LLMRequest) -> LLMResponse:
        settings = get_settings()

        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY is not configured.")

        if not settings.groq_model:
            raise ValueError("GROQ_MODEL is not configured.")

        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise ImportError(
                "To use the Groq provider, install the dependency with: "
                "uv add langchain-openai"
            ) from exc

        llm = ChatOpenAI(
            api_key=settings.groq_api_key,
            base_url=settings.groq_base_url,
            model=settings.groq_model,
            temperature=request.temperature,
        )

        response = llm.invoke(build_rag_prompt(request))

        return LLMResponse(
            content=response.content,
            provider="groq",
            model=settings.groq_model,
        )
