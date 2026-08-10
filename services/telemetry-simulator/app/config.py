from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # ==========================================
    # Fleet API
    # ==========================================

    fleet_api_url: str

    # ==========================================
    # Ingestion
    # ==========================================

    ingestion_url: str

    # ==========================================
    # Keycloak
    # ==========================================

    keycloak_url: str
    keycloak_client_id: str
    keycloak_client_secret: str

    # ==========================================
    # Simulator
    # ==========================================

    interval_seconds: float
    accelerated_mode: bool = False
    acceleration_factor: float = 1.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()