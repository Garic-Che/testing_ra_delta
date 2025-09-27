import os
from logging import config as logging_config
from core.logger import LOGGING
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Применяем настройки логирования
logging_config.dictConfig(LOGGING)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8"
    )

    # Настройки Debug
    debug: bool = Field(False, alias="DEBUG")

    # Название проекта
    project_name: str = "API для международной доставки посылок"
    project_description: str = "Информация о посылках и их статусах"
    project_version: str = "1.0.0"

    # Настройки Redis
    redis_host: str = Field(..., alias="REDIS_HOST")
    redis_port: int = Field(6379, alias="REDIS_PORT")
    redis_delivery_cache_expire_in_seconds: int = Field(
        60 * 5, alias="REDIS_DELIVERY_CACHE_EXPIRE_IN_SECONDS"
    )

    # Настройки Limiter Redis
    limiter_redis_host: str = Field(..., alias="LIMITER_REDIS_HOST")
    limiter_redis_port: int = Field(6379, alias="LIMITER_REDIS_PORT")

    # Настройки MySQL
    mysql_user: str = Field(..., alias="MYSQL_USER")
    mysql_password: str = Field(..., alias="MYSQL_PASSWORD")
    mysql_db: str = Field(..., alias="MYSQL_DB")
    mysql_host: str = Field(..., alias="MYSQL_HOST")
    mysql_port: int = Field(3306, alias="MYSQL_PORT")
    mysql_pool_size: int = Field(10, alias="MYSQL_POOL_SIZE")
    mysql_max_overflow: int = Field(20, alias="MYSQL_MAX_OVERFLOW")

    # Настройки Registration broker
    registration_broker_host: str = Field(
        ..., alias="REGISTRATION_BROKER_HOST"
    )
    registration_broker_port: int = Field(
        ..., alias="REGISTRATION_BROKER_PORT"
    )
    registration_broker_username: str = Field(
        ..., alias="REGISTRATION_BROKER_USERNAME"
    )
    registration_broker_password: str = Field(
        ..., alias="REGISTRATION_BROKER_PASSWORD"
    )
    registration_broker_max_size: int = Field(
        10, alias="REGISTRATION_BROKER_MAX_SIZE"
    )

    # Настройки Registration queue
    queue_for_registration: str = Field(..., alias="QUEUE_FOR_REGISTRATION")

    # Настройки Dead letter queue
    dlq_ending: str = Field(".dlq", alias="DLQ_ENDING")

    # Аутентификация
    jwt_secret_key: str = Field(..., alias="AUTH_SECRET_KEY")
    jwt_algorithm: str = Field("HS256", alias="JWT_ALGORITHM")

    # Настройки Rate limit
    # Количество запросов за период
    rate_limit_times: int = Field(10, alias="RATE_LIMIT_TIMES")
    # Длительность периода
    rate_limit_seconds: int = Field(10, alias="RATE_LIMIT_SECONDS")

    def get_rabbitmq_connection_string(self):
        username = self.registration_broker_username
        password = self.registration_broker_password
        host = self.registration_broker_host
        port = self.registration_broker_port
        return f"amqp://{username}:{password}@{host}:{port}/"


# Корень проекта
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

settings = Settings()
