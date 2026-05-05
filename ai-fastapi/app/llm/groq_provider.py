from app.core.config import get_settings
from app.llm.base import BaseLLMProvider, LLMRequest, LLMResponse, build_rag_prompt


class GroqProvider(BaseLLMProvider):
    def generate(self, request: LLMRequest) -> LLMResponse:
        settings = get_settings()

        if not settings.groq_api_key:
            return LLMResponse(
                content=(
                    "GROQ_API_KEY가 설정되지 않아 임시 답변을 반환합니다.\n\n"
                    "검색된 문서 기준으로는 다음 내용을 참고할 수 있습니다.\n\n"
                    f"{request.context[:1000]}"
                ),
                provider="groq",
                model=settings.groq_model,
            )

        from langchain_groq import ChatGroq

        llm = ChatGroq(
            groq_api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=request.temperature,
        )

        response = llm.invoke(build_rag_prompt(request))

        return LLMResponse(
            content=response.content,
            provider="groq",
            model=settings.groq_model,
        )