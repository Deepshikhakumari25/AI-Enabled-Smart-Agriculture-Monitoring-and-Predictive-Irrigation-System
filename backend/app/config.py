from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env."""

    app_name: str = "AI-Enabled Smart Agriculture API"
    app_version: str = "1.0.0"
    environment: str = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://farm:farm@localhost:5432/farm"
    auto_create_tables: bool = False
    seed_default_config: bool = True

    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    mqtt_enabled: bool = True
    mqtt_client_id: str = "smart-agri-backend"
    mqtt_topic_prefix: str = "farm"
    mqtt_keepalive: int = 30

    cors_origins: str = "*"

    # Estimation parameters. These are assumptions, not measurements.
    pump_flow_liters_per_minute: float = 4.0
    irrigation_seconds_per_percent: float = 30.0
    device_offline_after_seconds: int = 90

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
