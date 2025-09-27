import asyncio
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import insert, delete, select
from redis.asyncio import Redis
from aio_pika import Channel, Queue, Message, connect_robust

from tests.functional.settings import (
    mysql_settings,
    redis_settings,
    rabbitmq_settings,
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


@pytest_asyncio.fixture(name="rabbitmq_channel")
async def rabbitmq_channel():
    url = rabbitmq_settings.get_url()
    connection = await connect_robust(url=url)
    channel = await connection.channel()
    try:
        yield channel
    finally:
        await channel.close()
        await connection.close()


@pytest_asyncio.fixture(name="rabbitmq_queue")
async def rabbitmq_queue(rabbitmq_channel: Channel):
    queue = await rabbitmq_channel.declare_queue(
        rabbitmq_settings.queue_name,
        durable=True,
        arguments={
            "x-dead-letter-exchange": "",
            "x-dead-letter-routing-key": (
                f"{rabbitmq_settings.queue_name}.dlq"
            ),
        },
    )
    return queue


@pytest_asyncio.fixture(name="rabbitmq_purge", autouse=True)
async def rabbitmq_purge(rabbitmq_queue: Queue):
    """Очистка RabbitMQ"""

    async def inner():
        await rabbitmq_queue.purge()

    return inner


@pytest_asyncio.fixture(name="rabbitmq_publish")
async def rabbitmq_publish(rabbitmq_channel: Channel, rabbitmq_queue: Queue):
    """Публикация сообщения в RabbitMQ"""

    async def inner(message: str):
        await rabbitmq_channel.default_exchange.publish(
            Message(body=message.encode()),
            routing_key=rabbitmq_queue.name,
        )

    return inner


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


@pytest_asyncio.fixture(name="mysql_read_delivery")
def mysql_read_delivery(mysql_client: sessionmaker):
    async def inner(delivery_id: str) -> Delivery:
        """Чтение посылки из MySQL"""

        if not delivery_id:
            return None

        async with mysql_client() as session:
            response = await session.execute(
                select(Delivery).where(Delivery.id == delivery_id)
            )
            return response.scalar_one_or_none()

    return inner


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
