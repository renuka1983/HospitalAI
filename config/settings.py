from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Hospital Analytics Platform"
    app_version: str = "1.0.0"
    debug: bool = False

    database_url: str = "postgresql+asyncpg://hospital_user:hospital_pass@localhost:5432/hospital_analytics"
    database_sync_url: str = "postgresql://hospital_user:hospital_pass@localhost:5432/hospital_analytics"

    redis_url: str = "redis://localhost:6379/0"

    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_index_prefix: str = "hospital"

    secret_key: str = "change-me-to-a-random-secret-key-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    log_level: str = "INFO"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"
    openai_timeout_seconds: int = 45

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
