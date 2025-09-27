import logging
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="allow"
    )

    # Настройки Debug
    debug: bool = Field(False, alias="DEBUG")

    # Настройки API
    exchange_rate_url: str = Field(
        "https://www.cbr-xml-daily.ru/daily_json.js", alias="EXCHANGE_RATE_URL"
    )

    # Настройки Redis
    redis_host: str = Field(..., alias="REDIS_HOST")
    redis_port: int = Field(..., alias="REDIS_PORT")
    redis_exchange_rate_cache_expire_in_seconds: int = Field(
        3600, alias="REDIS_EXCHANGE_RATE_CACHE_EXPIRE_IN_SECONDS"
    )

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

    # Настройки Registration queue
    queue_for_registration: str = Field(..., alias="QUEUE_FOR_REGISTRATION")
    queue_reconnection_period: int = Field(
        ..., alias="REGISTRATION_BROKER_RECONNECTION_PERIOD_SECONDS"
    )

    # Настройки Dead letter queue
    dlq_ending: str = Field(".dlq", alias="DLQ_ENDING")

    def get_rabbitmq_connection_string(self):
        username = self.registration_broker_username
        password = self.registration_broker_password
        host = self.registration_broker_host
        port = self.registration_broker_port
        return f"amqp://{username}:{password}@{host}:{port}/"


settings = Settings()


if settings.debug:
    logging.basicConfig(level=logging.DEBUG)
else:
    logging.basicConfig(level=logging.INFO)
