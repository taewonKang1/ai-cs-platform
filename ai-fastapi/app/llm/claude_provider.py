from app.core.config import get_settings
from app.llm.base import BaseLLMProvider, LLMRequest, LLMResponse, build_rag_prompt


class ClaudeProvider(BaseLLMProvider):
    def generate(self, request: LLMRequest) -> LLMResponse:
        settings = get_settings()

        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY가 설정되지 않았습니다.")

        if not settings.claude_model:
            raise ValueError("CLAUDE_MODEL이 설정되지 않았습니다.")

        try:
            from langchain_anthropic import ChatAnthropic
        except ImportError as exc:
            raise ImportError(
                "Claude provider를 사용하려면 다음 명령어를 실행하세요: "
                "uv add langchain-anthropic"
            ) from exc

        llm = ChatAnthropic(
            anthropic_api_key=settings.anthropic_api_key,
            model=settings.claude_model,
            temperature=request.temperature,
        )

        response = llm.invoke(build_rag_prompt(request))

        return LLMResponse(
            content=response.content,
            provider="claude",
            model=settings.claude_model,
        )