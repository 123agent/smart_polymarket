from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'Polymarket NG Clean'
    environment: str = 'dev'
    database_url: str = 'sqlite+aiosqlite:///./polymarket_ng_clean.db'
    gamma_base_url: str = 'https://gamma-api.polymarket.com'
    default_market_limit: int = 100
    gamma_timeout_seconds: float = 8.0
    gamma_retry_attempts: int = 2
    book_freshness_seconds: int = 90
    ws_ui_broadcast_seconds: float = 2.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
