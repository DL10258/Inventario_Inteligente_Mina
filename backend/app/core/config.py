from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "Sistema de Inventario Minero y Mantenimiento Predictivo"
    api_v1_str: str = "/api/v1"
    environment: str = "development"
    database_url: str = "sqlite:///./mining_inventory.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    telemetry_api_key: str = "dev-chip-secret-key-2026"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
