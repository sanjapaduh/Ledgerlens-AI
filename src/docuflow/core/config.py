from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_env: str = "local"
    database_url: str
    secret_key: str

@lru_cache()
def get_settings() -> Settings:
    return Settings()