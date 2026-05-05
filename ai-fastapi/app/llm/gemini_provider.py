from app.core.config import get_settings
from app.llm.base import BaseLLMProvider, LLMRequest, LLMResponse, build_rag_prompt


class GeminiProvider(BaseLLMProvider):
    def generate(self, request: LLMRequest) -> LLMResponse:
        settings = get_settings()

        if not settings.google_api_key:
            raise ValueError("GOOGLE_API_KEY가 설정되지 않았습니다.")

        if not settings.gemini_model:
            raise ValueError("GEMINI_MODEL이 설정되지 않았습니다.")

        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
        except ImportError as exc:
            raise ImportError(
                "Gemini provider를 사용하려면 다음 명령어를 실행하세요: "
                "uv add langchain-google-genai"
            ) from exc

        llm = ChatGoogleGenerativeAI(
            google_api_key=settings.google_api_key,
            model=settings.gemini_model,
            temperature=request.temperature,
        )

        response = llm.invoke(build_rag_prompt(request))

        return LLMResponse(
            content=response.content,
            provider="gemini",
            model=settings.gemini_model,
        )