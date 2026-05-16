from app.core.config import get_settings
from app.llm.base import BaseLLMProvider, LLMRequest, LLMResponse
from app.llm.claude_provider import ClaudeProvider
from app.llm.gemini_provider import GeminiProvider
from app.llm.groq_provider import GroqProvider
from app.llm.openai_provider import OpenAIProvider


def get_llm_provider(provider_name: str | None = None) -> BaseLLMProvider:
    settings = get_settings()

    selected_provider = (provider_name or settings.llm_provider).lower().strip()

    if selected_provider == "openai":
        return OpenAIProvider()

    if selected_provider == "gemini":
        return GeminiProvider()

    if selected_provider == "groq":
        return GroqProvider()

    if selected_provider == "claude":
        return ClaudeProvider()

    raise ValueError(
        f"지원하지 않는 LLM_PROVIDER입니다: {selected_provider}. "
        "사용 가능 값: gemini, groq, openai, claude"
    )


def generate_llm_answer(
    *,
    question: str,
    context: str,
    provider_name: str | None = None,
    temperature: float = 0.2,
) -> LLMResponse:
    provider = get_llm_provider(provider_name)

    return provider.generate(
        LLMRequest(
            question=question,
            context=context,
            temperature=temperature,
        )
    )
