from fastapi import Header, HTTPException, status

from app.core.config import get_settings


def verify_internal_api_key(
    x_internal_api_key: str | None = Header(default=None),
) -> None:
    """
    Spring Boot → FastAPI 내부 호출을 보호하기 위한 API Key 검증 함수.

    요청 Header에 다음 값이 있어야 한다.

    X-Internal-Api-Key: {INTERNAL_API_KEY}

    local 환경에서는 Swagger 테스트 편의를 위해 비어 있어도 허용한다.
    production 환경에서는 반드시 키가 필요하다.
    """
    settings = get_settings()

    if settings.env == "local":
        return

    if x_internal_api_key != settings.internal_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal API key",
        )