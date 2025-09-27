import aio_pika
import asyncio

from core.config import settings

RABBITMQ_URL = settings.get_rabbitmq_connection_string()
RABBITMQ_MAX_SIZE = settings.registration_broker_max_size
connection_pool = None


async def init_rabbitmq():
    global connection_pool
    connection_pool = aio_pika.pool.Pool(
        lambda: aio_pika.connect_robust(RABBITMQ_URL),
        max_size=RABBITMQ_MAX_SIZE,
        loop=asyncio.get_event_loop(),
    )
    return connection_pool


async def shutdown_rabbitmq():
    if connection_pool:
        await connection_pool.close()
