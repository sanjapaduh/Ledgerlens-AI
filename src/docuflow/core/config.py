from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "local"
    database_url: str
    secret_key: str
    access_token_expire_minutes: int = 30
    redis_url: str = "redis://localhost:6379/0"

    #s3 simple storage services
    s3_endpoint : str = "http://localhost:9000"
    s3_access_key: str = "minioadmin"
    s3_secret_key: str = "minioadmin"
    s3_bucket: str = "docuflow"
    s3_region: str = "us-east-1"
    max_uploaded_bytes : int = 20 * 1024 * 1024

@lru_cache()
def get_settings() -> Settings:
    return Settings()
