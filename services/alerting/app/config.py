# app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # RabbitMQ
    rabbitmq_url: str
    anomaly_scores_exchange: str
    anomaly_scores_queue: str
    anomaly_scores_dlx: str
    anomaly_scores_dlq: str
    alerts_exchange: str
    alerts_dlx: str

    # Fleet API
    fleet_api_url: str

    # Keycloak — client credentials (service account)
    keycloak_url: str
    keycloak_realm: str
    keycloak_client_id: str
    keycloak_client_secret: str

    # Comportement métier
    threshold_cache_ttl_seconds: int
    critical_severity_delta: float


settings = Settings()