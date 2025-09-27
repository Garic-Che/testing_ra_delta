from typing import Any
import aiohttp
import asyncio
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import insert, delete
from redis.asyncio import Redis
from jose import jwt

from tests.functional.settings import (
    mysql_settings,
    redis_settings,
    service_settings,
    jwt_settings,
)
from tests.functional.models.models import Delivery, DeliveryType


@pytest_asyncio.fixture(scope="session")
def event_loop():
    """Создание экземпляра event loop для сессии тестов."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(name="mysql_client")
async def mysql_client():
    dsn = mysql_settings.get_dsn()
    engine = create_async_engine(dsn, echo=True, future=True)
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    try:
        yield async_session
    finally:
        try:
            await engine.dispose()
        except Exception:
            pass


@pytest_asyncio.fixture(name="redis_client")
async def redis_client():
    redis_client = Redis(host=redis_settings.host, port=redis_settings.port)
    try:
        yield redis_client
    finally:
        try:
            await redis_client.aclose()
        except Exception:
            pass


@pytest_asyncio.fixture(name="redis_clear", autouse=True)
async def redis_flushall(redis_client: Redis):
    """Очистка Redis"""

    await redis_client.flushall()
    yield


@pytest_asyncio.fixture(name="mysql_clear_data", autouse=True)
async def mysql_clear_data(mysql_client: sessionmaker):
    """Очистка MySQL"""

    async with mysql_client() as session:
        await session.execute(delete(Delivery))
        await session.execute(delete(DeliveryType))
        await session.commit()

    yield


@pytest_asyncio.fixture(name="mysql_write_delivery")
def mysql_write_delivery(mysql_client: sessionmaker):
    async def inner(data: list[dict] | dict):
        """Запись посылок в MySQL"""

        if not data:
            return

        if not isinstance(data, list):
            data = [data]

        async with mysql_client() as session:
            await session.execute(insert(Delivery).values(data))
            await session.commit()

    return inner


@pytest_asyncio.fixture(name="mysql_write_delivery_types")
def mysql_write_delivery_types(mysql_client: sessionmaker):
    async def inner(data: list[dict] | dict):
        """Запись типов посылок в MySQL"""

        if not data:
            return

        if not isinstance(data, list):
            data = [data]

        async with mysql_client() as session:
            await session.execute(insert(DeliveryType).values(data))
            await session.commit()

    return inner


@pytest_asyncio.fixture(name="mysql_delete_data")
def mysql_delete_data(mysql_client: sessionmaker):
    async def inner():
        """Очистка MySQL"""

        async with mysql_client() as session:
            await session.execute(delete(Delivery))
            await session.execute(delete(DeliveryType))
            await session.commit()

    return inner


@pytest_asyncio.fixture
async def aiohttp_client():
    connector = aiohttp.TCPConnector(limit=100, limit_per_host=30)
    timeout = aiohttp.ClientTimeout(total=30)
    async with aiohttp.ClientSession(
        connector=connector, timeout=timeout
    ) as session:
        yield session


@pytest_asyncio.fixture(name="make_get_request")
def make_get_request(aiohttp_client: aiohttp.ClientSession):
    async def inner(
        path: str, parameters: dict[str, Any] = {}, token: str = None
    ):
        """Запрос к сервису"""

        url = service_settings.get_host() + path
        async with aiohttp_client.get(
            url,
            params=parameters,
            timeout=10,
            headers={"Authorization": f"Bearer {token}"},
        ) as response:
            body = await response.json()
            status = response.status
            print(f"GET {url} {parameters} {token}")
            print(status)
            print(body)
            print("-" * 50)

        return {"body": body, "status": status}

    return inner


@pytest_asyncio.fixture(name="make_post_request")
def make_post_request(aiohttp_client: aiohttp.ClientSession):
    async def inner(path: str, data: dict[str, Any] = {}, token: str = None):
        """Запрос к сервису"""

        url = service_settings.get_host() + path
        async with aiohttp_client.post(
            url,
            json=data,
            timeout=10,
            headers={"Authorization": f"Bearer {token}"},
        ) as response:
            body = await response.json()
            status = response.status
            print(f"POST {url} {data} {token}")
            print(status)
            print(body)
            print("-" * 50)

        return {"body": body, "status": status}

    return inner


@pytest_asyncio.fixture(name="encode_token")
def encode_token():
    async def inner(data: dict):
        """Кодирование токена"""

        return jwt.encode(
            data,
            jwt_settings.auth_secret_key,
            algorithm=jwt_settings.jwt_algorithm,
        )

    return inner
