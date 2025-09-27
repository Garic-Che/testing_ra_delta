from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class JWTSettings(BaseSettings):
    auth_secret_key: str = ...
    jwt_algorithm: str = ...


class CommonSettings(BaseSettings):
    protocol: str = Field("http://")
    host: str = ...
    port: int = ...

    def get_host(self):
        return f"{self.protocol}{self.host}:{self.port}"


class RedisSettings(CommonSettings):
    model_config = SettingsConfigDict(env_prefix="redis_")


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
    model_config = SettingsConfigDict(
        env_prefix="DELIVERY_SERVICE_"
    )
