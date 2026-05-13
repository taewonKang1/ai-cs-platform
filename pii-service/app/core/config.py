# Loads runtime settings for the PII service from environment variables.
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App settings
    app_name: str = "PII Service"
    debug: bool = False

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000

    # Security settings
    secret_key: str = "your-secret-key-here"  # In production, use environment variable

    # PII processing settings
    max_text_length: int = 10000
    default_language: str = "ko"

    # Timeout settings
    request_timeout: int = 30  # seconds

    model_config = {
        "env_file": ".env",
        "env_ignore_empty": True,
        "env_prefix": "PII_SERVICE_",
        "extra": "ignore",
    }


settings = Settings()
