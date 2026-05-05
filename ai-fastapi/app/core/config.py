from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI CS FastAPI Server"
    env: str = "local"

    upload_dir: str = "./data/uploads"
    chroma_dir: str = "./data/chroma"

    internal_api_key: str = "dev-internal-key"
    
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()