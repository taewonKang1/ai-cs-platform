from abc import ABC, abstractmethod
from dataclasses import dataclass


SYSTEM_PROMPT = """너는 고객지원 AI 상담원이다.

반드시 아래 [문서 내용]만 근거로 답변한다.
문서에 없는 내용은 추측하지 않는다.
정확한 답변이 어려우면 상담원 연결이 필요하다고 안내한다.
환불, 결제, 계정 문제는 단정하지 말고 필요한 경우 상담원 확인을 안내한다.
답변은 한국어로 한다.
답변은 고객이 이해하기 쉽게 간결하게 작성한다.
"""


@dataclass(frozen=True)
class LLMRequest:
    question: str
    context: str
    temperature: float = 0.2


@dataclass(frozen=True)
class LLMResponse:
    content: str
    provider: str
    model: str


class BaseLLMProvider(ABC):
    @abstractmethod
    def generate(self, request: LLMRequest) -> LLMResponse:
        pass


def build_rag_prompt(request: LLMRequest) -> str:
    return f"""{SYSTEM_PROMPT}

[문서 내용]
{request.context}

[고객 질문]
{request.question}

[답변]
"""