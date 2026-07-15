from functools import cached_property
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "sqlite:///./lifestyle_agent.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    open_meteo_enabled: bool = True
    default_city: str = "Cleveland"
    deepseek_api_key: str | None = None
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    deepseek_timeout_seconds: float = 12
    amap_api_key: str | None = None
    amap_base_url: str = "https://restapi.amap.com/v3"
    amap_timeout_seconds: float = 8
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @cached_property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

settings = Settings()
