"""Core configuration for Agent Runtime."""
import os
from typing import Optional

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    model_config = ConfigDict(env_file=".env", case_sensitive=False)

    # API Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # Environment
    environment: str = os.getenv("ENVIRONMENT", "development")

    # LLM Settings
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
    openai_fast_model: str = os.getenv("OPENAI_FAST_MODEL", "gpt-5.4-nano")
    openai_balanced_model: str = os.getenv("OPENAI_BALANCED_MODEL", "gpt-5.4-mini")
    openai_premium_model: str = os.getenv("OPENAI_PREMIUM_MODEL", "gpt-5.5")
    openai_batch_model: str = os.getenv("OPENAI_BATCH_MODEL", "gpt-5.4-nano")

    # Vector DB Settings
    vector_db_type: str = os.getenv("VECTOR_DB_TYPE", "faiss")
    vector_db_url: str = os.getenv("VECTOR_DB_URL", "http://localhost:6333")
    embedding_dimension: int = int(os.getenv("EMBEDDING_DIMENSION", "1536"))

    # Qdrant Settings
    qdrant_url: str = os.getenv("QDRANT_URL", vector_db_url)
    qdrant_api_key: Optional[str] = os.getenv("QDRANT_API_KEY")
    qdrant_collection: str = os.getenv(
        "QDRANT_COLLECTION",
        "aics_knowledge_chunks",
    )

    # Redis Settings
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")

    # MongoDB Settings (for metadata)
    mongodb_url: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    mongodb_db: str = "agent_runtime"

    # Security
    secret_key: str = os.getenv("SECRET_KEY", "your-secret-key-here")

    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    trace_log_path: str = os.getenv("TRACE_LOG_PATH", "logs/agent_traces.jsonl")

    # Tool Gateway
    tool_gateway_url: str = os.getenv(
        "TOOL_GATEWAY_URL",
        "http://localhost:8080/api/v1/tools/execute",
    )
    tool_gateway_timeout_seconds: float = float(
        os.getenv("TOOL_GATEWAY_TIMEOUT_SECONDS", "3.0")
    )


settings = Settings()
