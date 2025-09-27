import logging

from db.db_engine import DBEngine
from models.models import (
    Delivery,
    DeliveryType,
    PaginatedDeliveries,
)


class DeliveryDBService:
    def __init__(self, db: DBEngine):
        self.db = db

    async def delivery_type_exists(self, delivery_type_id: int) -> bool:
        """Проверяет, существует ли тип посылки"""

        return await self.db.delivery_type_exists(delivery_type_id)

    async def get_delivery_type_id(self, type_name: str) -> int:
        """Получение id типа посылки из базы данных"""

        return await self.db.get_delivery_type_id(type_name)

    async def get_delivery_types(self) -> list[DeliveryType]:
        """Получение список типов посылок из базы данных"""

        delivery_types = await self.db.get_delivery_types()
        if not delivery_types:
            return []
        logging.info(
            f"Список типов посылок найден в базе данных: {delivery_types}"
        )
        return [
            DeliveryType.model_validate(item.model_dump())
            for item in delivery_types
        ]

    async def get_deliveries_by_params(
        self, parameters: dict[str, str]
    ) -> PaginatedDeliveries | None:
        """Получение список посылок по параметрам из базы данных"""

        if parameters.get("type"):
            try:
                parameters["type"] = int(parameters["type"])
            except (ValueError, TypeError):
                parameters["type"] = await self.get_delivery_type_id(
                    parameters["type"]
                )

        deliveries, total = await self.db.get_deliveries_by_params(parameters)

        if not deliveries or total == 0:
            return None

        # Формируем список посылок
        deliveries = PaginatedDeliveries(
            total=total,
            page_number=parameters.get("page_number"),
            page_size=parameters.get("page_size"),
            deliveries=[
                Delivery.model_validate(item.model_dump())
                for item in deliveries
            ],
        )
        logging.info(f"Список посылок найден в базе данных: {deliveries}")
        return deliveries

    async def get_delivery(self, delivery_id: str) -> Delivery | None:
        """Получение посылки из базы данных"""

        if delivery := await self.db.get_delivery(delivery_id):
            logging.info(f"Посылка найдена в базе данных: {delivery}")
            delivery = Delivery.model_validate(delivery.model_dump())
            return delivery
        return None
