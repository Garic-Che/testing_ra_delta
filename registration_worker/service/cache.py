import logging
from typing import Any, AsyncGenerator
from contextlib import asynccontextmanager
from abc import ABC, abstractmethod

from redis.asyncio import Redis
from redis.exceptions import ConnectionError
import backoff

from core.config import settings


async def init_redis() -> Redis:
    """Инициализация Redis"""

    redis = Redis(
        host=settings.redis_host,
        port=settings.redis_port,
    )
    await redis.ping()

    return redis


class CacheServiceABC(ABC):
    @abstractmethod
    async def get(self, key: str) -> Any | None:
        pass

    @abstractmethod
    async def set(self, key: str, value: Any, expire: int) -> None:
        pass


class CacheService(CacheServiceABC):
    def __init__(self, redis: Redis):
        self.redis = redis

    @backoff.on_exception(backoff.expo, exception=ConnectionError, max_time=60)
    async def get(self, key: str) -> Any | None:
        """Получение данных из кэша"""

        data = await self.redis.get(key)
        if data:
            logging.info(f"Get from cache: {key}")
        return data

    @backoff.on_exception(backoff.expo, exception=ConnectionError, max_time=60)
    async def set(self, key: str, value: Any, expire: int) -> None:
        """Сохранение данных в кэш"""

        if value:
            await self.redis.set(key, value, ex=expire)
            logging.info(f"Put to cache: {key}")


@asynccontextmanager
async def get_cache_service() -> AsyncGenerator[CacheServiceABC, Any]:
    """Получение сервиса кэша"""

    redis = await init_redis()
    try:
        yield CacheService(redis)
    except Exception:
        await redis.close()
        raise
    finally:
        await redis.close()
