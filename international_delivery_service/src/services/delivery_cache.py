from typing import Dict, Any
import logging

from common.services_functions import make_cache_key
from db.cache import CacheRules, CacheStorage
from models.models import (
    Delivery,
    DeliveryCommon,
    PaginatedDeliveries,
    DeliveryType,
    DeliveryTypeList,
)
from core.config import settings


CACHE_PREFIX = "delivery"


class DeliveryCacheService:
    def __init__(self, cache: CacheStorage, cache_rules: CacheRules):
        self.cache = cache
        self.cache_rules = cache_rules

    async def get_delivery_types(self) -> list[DeliveryType]:
        """Получение списка типов посылок из кэша"""

        data = await self.cache.get(f"{CACHE_PREFIX}?delivery_types")
        if not data:
            return None

        delivery_types = DeliveryTypeList.model_validate_json(data)
        logging.debug(f"Список типов посылок найден в кэше: {delivery_types}")
        return delivery_types.delivery_types

    async def put_delivery_types(self, delivery_types: list[DeliveryType]):
        """Запись списка типов посылок в кэш"""

        await self.cache.set(
            key=f"{CACHE_PREFIX}?delivery_types",
            value=DeliveryTypeList(
                delivery_types=delivery_types
            ).model_dump_json(),
            expire=settings.redis_delivery_cache_expire_in_seconds,
        )
        logging.debug(f"Список типов посылок записан в кэш: {delivery_types}")

    async def get_delivery(self, delivery_id: str) -> Delivery | None:
        """Получение посылки из кэша"""

        data = await self.cache.get(f"{CACHE_PREFIX}?{delivery_id}")
        if not data:
            return None

        delivery = Delivery.model_validate_json(data)
        logging.debug(f"Посылка найдена в кэше: {delivery}")
        return delivery

    async def put_delivery(self, delivery: Delivery):
        """Запись посылки в кэш"""

        await self.cache.set(
            key=f"{CACHE_PREFIX}?{delivery.id}",
            value=delivery.model_dump_json(),
            expire=settings.redis_delivery_cache_expire_in_seconds,
        )
        logging.debug(f"Посылка записана в кэш: {delivery}")

    async def has_delivery_to_register(self, delivery: DeliveryCommon) -> bool:
        """Проверка наличия посылки для регистрации в кэше"""

        data = await self.cache.get(
            f"{CACHE_PREFIX}?register&{delivery.name}"
            f"&{delivery.delivery_type}"
            f"&{delivery.weight}"
            f"&{delivery.content_cost}"
            f"&{delivery.user_id}"
        )
        if data:
            logging.debug("Посылка для регистрации найдена в кэше")
            return True
        return False

    async def put_delivery_to_register(self, delivery: DeliveryCommon):
        """Запись посылки для регистрации в кэш"""

        await self.cache.set(
            key=(
                f"{CACHE_PREFIX}?register&{delivery.name}"
                f"&{delivery.delivery_type}"
                f"&{delivery.weight}"
                f"&{delivery.content_cost}"
                f"&{delivery.user_id}"
            ),
            value="true",
            expire=settings.redis_delivery_cache_expire_in_seconds,
        )
        logging.debug(f"Посылка для регистрации записана в кэш: {delivery}")

    async def get_paginated_deliveries(
        self, parameters: Dict[str, Any]
    ) -> PaginatedDeliveries | None:
        """Получение списка посылок по параметрам из кэша"""

        if not self.cache_rules.need_cache(
            parameters.get("page_number", None)
        ):
            return None

        data = await self.cache.get(make_cache_key(CACHE_PREFIX, parameters))
        if not data:
            return None

        deliveries = PaginatedDeliveries.model_validate_json(data)
        logging.debug(f"Список посылок найден в кэше: {deliveries}")
        return deliveries

    async def put_paginated_deliveries(
        self,
        deliveries: PaginatedDeliveries,
        parameters: Dict[str, Any],
    ):
        """Запись списка посылок по параметрам в кэш"""

        if not self.cache_rules.need_cache(
            parameters.get("page_number", None)
        ):
            return None

        await self.cache.set(
            key=make_cache_key(CACHE_PREFIX, parameters),
            value=deliveries.model_dump_json(),
            expire=settings.redis_delivery_cache_expire_in_seconds,
        )
        logging.debug(f"Список посылок записан в кэш: {deliveries}")
