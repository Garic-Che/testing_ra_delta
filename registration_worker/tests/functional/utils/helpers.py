from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class QueueSettings(BaseSettings):
    queue_name: str = Field(..., alias="QUEUE_FOR_REGISTRATION")


class CommonSettings(BaseSettings):
    protocol: str = Field("http://")
    host: str = ...
    port: int = ...

    def get_host(self):
        return f"{self.protocol}{self.host}:{self.port}"


class RedisSettings(CommonSettings):
    model_config = SettingsConfigDict(env_prefix="redis_")


class RabbitMQSettings(CommonSettings, QueueSettings):
    model_config = SettingsConfigDict(env_prefix="REGISTRATION_BROKER_")
    username: str = ...
    password: str = ...

    def get_url(self):
        return (
            f"amqp://{self.username}:{self.password}@{self.host}:{self.port}"
        )


class MySQLSettings(CommonSettings):
    model_config = SettingsConfigDict(env_prefix="mysql_")
    db: str = ...
    user: str = ...
    password: str = ...

    def get_dsn(self):
        return (
            f"mysql+aiomysql://{self.user}:{self.password}@"
            f"{self.host}:{self.port}/{self.db}"
        )

    def get_dsn_sync(self):
        return (
            f"mysql+pymysql://{self.user}:{self.password}@"
            f"{self.host}:{self.port}/{self.db}"
        )


class ServiceSettings(CommonSettings):
    model_config = SettingsConfigDict(env_prefix="DELIVERY_SERVICE_")
