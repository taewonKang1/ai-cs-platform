from app.core.config import get_settings
from app.llm.base import BaseLLMProvider, LLMRequest, LLMResponse, build_rag_prompt


class OpenAIProvider(BaseLLMProvider):
    def generate(self, request: LLMRequest) -> LLMResponse:
        settings = get_settings()

        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY가 설정되지 않았습니다.")

        if not settings.openai_model:
            raise ValueError("OPENAI_MODEL이 설정되지 않았습니다.")

        try:
            from langchain_openai import ChatOpenAI
        except ImportError as exc:
            raise ImportError(
                "OpenAI provider를 사용하려면 다음 명령어를 실행하세요: "
                "uv add langchain-openai"
            ) from exc

        llm = ChatOpenAI(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            temperature=request.temperature,
        )

        response = llm.invoke(build_rag_prompt(request))

        return LLMResponse(
            content=response.content,
            provider="openai",
            model=settings.openai_model,
        )