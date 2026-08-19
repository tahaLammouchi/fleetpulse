from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    service_name: str = "telemetry-simulator"

    # ==========================================
    # Fleet API
    # ==========================================

    fleet_api_url: str
    fleet_api_timeout_seconds: float = 10.0

    # ==========================================
    # Ingestion
    # ==========================================

    ingestion_url: str
    ingestion_timeout_seconds: float = 5.0

    # ==========================================
    # Keycloak
    # ==========================================

    keycloak_url: str
    keycloak_realm: str
    keycloak_client_id: str
    keycloak_client_secret: str

    # ==========================================
    # Simulator
    # ==========================================

    interval_seconds: float
    accelerated_mode: bool = False
    acceleration_factor: float = 1.0
    anomaly_rate: float = 0.03
    environment_ttl_seconds: float = 900.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()