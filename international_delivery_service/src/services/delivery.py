from functools import lru_cache
from http import HTTPStatus
import logging
import json
import uuid

from fastapi import Depends, HTTPException

from services.delivery_cache import DeliveryCacheService
from services.delivery_db import DeliveryDBService
from db.db_engine import DBEngine
from db.db_engine import get_db_engine
from db.cache import get_cache_storage, CacheRules, CacheStorage
from models.models import (
    Delivery,
    DeliveryType,
    DeliveryCreate,
    DeliveryCommon,
    PaginatedDeliveries,
)
from db.broker_engine import BrokerEngine, get_broker


class DeliveryService:
    def __init__(
        self,
        cache_service: DeliveryCacheService,
        db_service: DeliveryDBService,
        broker: BrokerEngine,
    ):
        self.cache_service = cache_service
        self.db_service = db_service
        self.broker = broker

    async def register_delivery(
        self, delivery_data: DeliveryCreate, user: dict | None = None
    ) -> Delivery:
        """Регистрирует посылку"""
        if not user:
            raise HTTPException(
                status_code=HTTPStatus.UNAUTHORIZED,
                detail="User not found",
            )
        logging.debug(f"Регистрация посылки: {delivery_data}")

        delivery_data_filled = DeliveryCommon(
            **delivery_data.model_dump(), user_id=user["user_id"]
        )

        # Если недавно такую посылку уже отправляли на регистрацию,
        # будем считать эту дубликатом, и отдадим BAD_REQUEST
        if await self.cache_service.has_delivery_to_register(
            delivery_data_filled
        ):
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail="Delivery already registered",
            )

        if not await self.db_service.delivery_type_exists(
            delivery_data_filled.delivery_type
        ):
            raise HTTPException(
                status_code=HTTPStatus.NOT_FOUND,
                detail="Delivery type not found",
            )

        # Резервируем id посылки
        delivery_data_filled.id = str(uuid.uuid4())
        i = 0
        max_attempts = 100
        while (
            await self.cache_service.get_delivery(delivery_data_filled.id)
            is not None
            or await self.db_service.get_delivery(delivery_data_filled.id)
            is not None
        ):
            i += 1
            if i > max_attempts:
                raise HTTPException(
                    status_code=HTTPStatus.NOT_FOUND,
                    detail="Delivery not sent. Cannot get unique id.",
                )
            delivery_data_filled.id = str(uuid.uuid4())
        # Отправка сообщения в брокер
        if await self.broker.send_message(
            json.dumps(delivery_data_filled.model_dump())
        ):
            await self.cache_service.put_delivery_to_register(
                delivery_data_filled
            )
            return delivery_data_filled
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND,
            detail="Delivery not sent. Cannot send message to broker.",
        )

    async def get_delivery_types(self) -> list[DeliveryType]:
        """Возвращает список типов посылок"""
        logging.debug("Получение списка типов посылок")
        delivery_types = await self.cache_service.get_delivery_types()
        if not delivery_types:
            delivery_types = await self.db_service.get_delivery_types()
            if not delivery_types:
                raise HTTPException(
                    status_code=HTTPStatus.NOT_FOUND,
                    detail="Delivery types not found",
                )
            await self.cache_service.put_delivery_types(delivery_types)

        return delivery_types

    async def get_deliveries_by_parameters(
        self, parameters: dict[str, str], user: dict | None = None
    ) -> PaginatedDeliveries | None:
        """Возвращает список объектов посылок или None"""
        if not user:
            raise HTTPException(
                status_code=HTTPStatus.UNAUTHORIZED,
                detail="User not found",
            )
        parameters["user_id"] = user["user_id"]
        parameters["page_size"] = int(parameters.get("page_size", 50))
        parameters["page_number"] = int(parameters.get("page_number", 1))
        logging.debug(f"Получение списка посылок по параметрам: {parameters}")
        deliveries = await self.cache_service.get_paginated_deliveries(
            parameters
        )
        if deliveries is None:
            deliveries = await self.db_service.get_deliveries_by_params(
                parameters
            )
            if deliveries is None:
                raise HTTPException(
                    status_code=HTTPStatus.NOT_FOUND,
                    detail="Deliveries not found",
                )
            await self.cache_service.put_paginated_deliveries(
                deliveries, parameters
            )
        return deliveries

    async def get_delivery_by_id(
        self, delivery_id: str, user: dict | None = None
    ) -> Delivery | None:
        """Возвращает объект посылки или None"""
        if not user:
            raise HTTPException(
                status_code=HTTPStatus.UNAUTHORIZED,
                detail="User not found",
            )
        logging.debug(f"Получение посылки по id: {delivery_id}")
        delivery = await self.cache_service.get_delivery(delivery_id)
        if not delivery:
            delivery = await self.db_service.get_delivery(delivery_id)
            if not delivery:
                raise HTTPException(
                    status_code=HTTPStatus.NOT_FOUND,
                    detail="Delivery not found",
                )
            await self.cache_service.put_delivery(delivery)

        if delivery.user_id != user["user_id"]:
            raise HTTPException(
                status_code=HTTPStatus.FORBIDDEN,
                detail="User not allowed to access this delivery",
            )
        return delivery


@lru_cache()
def get_delivery_service(
    cache_storage: CacheStorage = Depends(get_cache_storage),
    db: DBEngine = Depends(get_db_engine),
    broker: BrokerEngine = Depends(get_broker),
) -> DeliveryService:
    cache_service = DeliveryCacheService(
        cache=cache_storage, cache_rules=CacheRules()
    )
    db_service = DeliveryDBService(db)
    return DeliveryService(cache_service, db_service, broker)
