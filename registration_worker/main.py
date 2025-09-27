import json
import logging

import asyncio
from pydantic_core import ValidationError

from service.broker import get_message_broker
from schema.models import (
    DeliveryDataWithShippingCost,
    DeliveryData,
    ExchangeRate,
)
from exception.app import RegWorkerException
from core.config import settings
from service.db import get_db_service, DBServiceABC
from service.api import get_api_service, ApiService
from service.cache import get_cache_service, CacheServiceABC


async def main() -> None:
    """Основная функция программы"""

    async with (
        get_message_broker() as message_broker,
        get_db_service() as db_service,
        get_api_service() as api_service,
        get_cache_service() as cache_service,
    ):
        async for incoming_message in message_broker.get_message(
            settings.queue_for_registration
        ):
            try:
                delivery = get_delivery_from_bytes(incoming_message)
                logging.info(f"Получено сообщение о посылке: {delivery}")

                shipping_cost = await calculate_shipping_cost(
                    api_service, cache_service, delivery
                )
                logging.info(f"Стоимость доставки: {shipping_cost}")
                if shipping_cost is not None:
                    delivery_with_shipping_cost = DeliveryDataWithShippingCost(
                        **delivery.model_dump(),
                        shipping_cost=shipping_cost,
                    )
                else:
                    raise RegWorkerException(
                        "Не удалось рассчитать стоимость доставки"
                    )

                await create_delivery(db_service, delivery_with_shipping_cost)
                logging.debug("Посылка создана успешно")
            except RegWorkerException as app_exception:
                logging.error(app_exception)


def get_delivery_from_bytes(message: bytes) -> DeliveryData:
    """Получение данных о посылке из байтов"""

    try:
        raw_message = json.loads(message.decode("utf-8"))
        delivery_data = DeliveryData(**raw_message)
    except (json.JSONDecodeError, ValidationError):
        raise RegWorkerException("Неверный формат сообщения")
    else:
        return delivery_data


async def calculate_shipping_cost(
    api_service: ApiService,
    cache_service: CacheServiceABC,
    delivery: DeliveryData,
) -> float | None:
    """Рассчет стоимости доставки"""

    exchange_rate = await get_exchange_rate(api_service, cache_service)
    if exchange_rate is None:
        raise RegWorkerException("Не удалось получить курс доллара")

    # Рассчет стоимости доставки
    shipping_cost = (
        delivery.weight * 0.5 + delivery.content_cost * 0.01
    ) * exchange_rate.value

    return shipping_cost


async def get_exchange_rate(
    api_service: ApiService, cache_service: CacheServiceABC
) -> ExchangeRate | None:
    """Получение курса доллара"""

    # Получаем данные из кэша
    exchange_data = await cache_service.get(settings.exchange_rate_url)
    if exchange_data:
        exchange_data = json.loads(exchange_data)
    else:
        # Если данных нет в кэше, то получаем их из API
        exchange_data = await api_service.get_data(settings.exchange_rate_url)
        if not exchange_data:
            return None
        # Сохраняем данные в кэш
        await cache_service.set(
            settings.exchange_rate_url,
            json.dumps(exchange_data),
            settings.redis_exchange_rate_cache_expire_in_seconds,
        )
    # Получаем курс доллара
    exchange_rate = exchange_data.get("Valute", {}).get("USD", {}).get("Value")
    if exchange_rate:
        exchange_rate = ExchangeRate(value=exchange_rate)

    return exchange_rate


async def create_delivery(
    db_service: DBServiceABC, delivery: DeliveryDataWithShippingCost
) -> None:
    """Создание посылки в базе данных"""

    try:
        await db_service.create_delivery(delivery)
    except ConnectionRefusedError:
        raise RegWorkerException("База данных не доступна")
    except Exception as e:
        raise RegWorkerException(f"Не удалось создать посылку: {e}")


if __name__ == "__main__":
    asyncio.run(main())
