from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI CS FastAPI Server"
    env: str = "local"

    upload_dir: str = "./data/uploads"
    chroma_dir: str = "./data/chroma"
    chroma_collection: str = "aics_documents"

    internal_api_key: str = "dev-internal-key"

    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    # LLM Provider
    llm_provider: str = "groq"

    # OpenAI
    openai_api_key: str | None = None
    openai_model: str | None = None

    # Gemini
    google_api_key: str | None = None
    gemini_model: str | None = "gemini-2.5-flash"

    # Groq
    groq_api_key: str | None = None
    groq_model: str | None = "openai/gpt-oss-120b"
    groq_base_url: str = "https://api.groq.com/openai/v1"

    # Claude
    anthropic_api_key: str | None = None
    claude_model: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
