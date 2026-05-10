"""
Core configuration for Agent Runtime
"""
import os
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # API Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Environment
    environment: str = os.getenv("ENVIRONMENT", "development")

    # LLM Settings
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    openai_model: str = "gpt-4-turbo-preview"

    # Vector DB Settings
    vector_db_url: str = os.getenv("VECTOR_DB_URL", "localhost:6379")
    vector_db_type: str = "redis"  # redis, faiss, etc.

    # Redis Settings
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")

    # MongoDB Settings (for metadata)
    mongodb_url: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    mongodb_db: str = "agent_runtime"

    # Security
    secret_key: str = os.getenv("SECRET_KEY", "your-secret-key-here")

    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()