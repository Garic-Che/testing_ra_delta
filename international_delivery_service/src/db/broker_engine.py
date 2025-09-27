from typing import AsyncGenerator
from abc import ABC, abstractmethod
import logging
from aio_pika import Channel, Queue, Message

from fastapi import Depends, Request

from core.config import settings


class BrokerEngineFactory(ABC):
    @abstractmethod
    async def declare_queue(
        self, queue: str, arguments: dict | None = None
    ) -> Queue:
        """Объявление очереди"""
        pass

    @abstractmethod
    async def send_message(
        self, message: str, queue: str = settings.queue_for_registration
    ) -> bool:
        """Отправка сообщения в очередь"""
        pass


class BrokerEngine(BrokerEngineFactory):
    def __init__(self, channel: Channel):
        self.channel: Channel = channel

    async def declare_queue(
        self, queue: str, arguments: dict | None = None
    ) -> Queue:
        """Объявление очереди"""
        if not self.channel:
            logging.error("Channel is not connected")
            raise ValueError("Channel is not connected")

        # Создаем exchange
        await self.channel.declare_exchange(queue, type="direct", durable=True)
        # Создаем очередь
        queue_obj = await self.channel.declare_queue(
            queue, durable=True, arguments=arguments
        )
        await queue_obj.bind(exchange=queue, routing_key=queue)
        return queue_obj

    async def send_message(
        self, message: str, queue: str = settings.queue_for_registration
    ) -> bool:
        """Отправка сообщения в очередь"""
        if not self.channel:
            logging.error("Channel is not connected")
            raise ValueError("Channel is not connected")

        await self.declare_queue(
            queue,
            arguments={
                "x-dead-letter-exchange": "",
                "x-dead-letter-routing-key": f"{queue}{settings.dlq_ending}",
            },
        )

        exchange = await self.channel.get_exchange(queue)
        await exchange.publish(
            Message(body=message.encode()),
            routing_key=queue,
        )
        logging.debug(f"Сообщение отправлено в очередь: {message}")
        return True


async def get_rabbitmq_channel(request: Request):
    connection_pool = request.app.state.rabbitmq_engine
    async with connection_pool.acquire() as connection:
        async with connection.channel() as channel:
            yield channel


async def get_broker(
    channel: Channel = Depends(get_rabbitmq_channel),
) -> AsyncGenerator[BrokerEngineFactory, None]:
    """
    Асинхронный генератор для внедрения зависимости RabbitMQBroker
    """
    broker = BrokerEngine(channel)
    try:
        yield broker
    finally:
        pass
