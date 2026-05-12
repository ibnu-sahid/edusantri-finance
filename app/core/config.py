from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "EduSantri Finance Service"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_LOG_LEVEL: str = "debug"

    DATABASE_URL: str

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"

    AUTH_SERVICE_URL: str = "http://edusantri_auth:8001"

    RABBITMQ_URL: str = "amqp://edusantri_mq:RabbitMQSecurePass123@edusantri_rabbitmq:5672/edusantri_vhost"

    SERVICE_HOST: str = "0.0.0.0"
    SERVICE_PORT: int = 8003

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings: Settings = get_settings()
