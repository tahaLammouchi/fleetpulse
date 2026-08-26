# app/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    service_name: str = "ml-inference"

    rabbitmq_host: str = "localhost"
    rabbitmq_port: int = 5672
    rabbitmq_user: str
    rabbitmq_password: str

    telemetry_exchange: str = "telemetry"
    telemetry_queue: str = "ml-inference.telemetry"
    telemetry_dlx: str = "telemetry.dlx"
    telemetry_dlq: str = "ml-inference.telemetry.dlq"
    telemetry_routing_key: str = "vehicle.*"
    prefetch_count: int = 10

    anomaly_scores_exchange: str = "anomaly.scores"
    anomaly_scores_dlx: str = "anomaly-scores.dlx"

    model_version: str = "v1"
    models_dir: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),
    )

    @property
    def rabbitmq_url(self) -> str:
        return (
            f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}"
            f"@{self.rabbitmq_host}:{self.rabbitmq_port}/"
        )


settings = Settings()