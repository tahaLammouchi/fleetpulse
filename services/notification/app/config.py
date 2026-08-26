# app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # RabbitMQ
    rabbitmq_url: str
    alerts_exchange: str
    alerts_queue: str
    alerts_dlx: str
    alerts_dlq: str

    # Fleet API
    fleet_api_url: str

    # Keycloak
    keycloak_url: str
    keycloak_realm: str
    keycloak_client_id: str
    keycloak_client_secret: str

    # SMTP
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    smtp_use_tls: bool
    email_from_address: str
    email_from_name: str

    # Dashboard (lien dans l'email)
    frontend_base_url: str


settings = Settings()