from abc import ABC, abstractmethod
from typing import Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from models.db_models import Delivery, DeliveryType
from db.mysql import get_session


class DBEngine(ABC):

    @abstractmethod
    async def get_delivery_types(self) -> list[DeliveryType]:
        """Получение списка типов посылок из базы данных"""

        pass

    @abstractmethod
    async def get_deliveries_by_params(
        self, parameters: dict[str, Any]
    ) -> tuple[list[Delivery], int] | None:
        """Получение списка посылок по параметрам из базы данных"""

        pass

    @abstractmethod
    async def get_delivery(self, delivery_id: str) -> Delivery | None:
        """Получение посылки по id из базы данных"""

        pass

    @abstractmethod
    async def delivery_type_exists(self, delivery_type_id: int) -> bool:
        """Проверяет, существует ли тип посылки"""

        pass

    @abstractmethod
    async def get_delivery_type_id(self, type_name: str) -> int:
        """Получение id типа посылки из базы данных"""

        pass


class MysqlEngine(DBEngine):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_delivery_types(self) -> list[DeliveryType]:
        """Получение списка типов посылок из базы данных"""

        response = await self.session.execute(select(DeliveryType))
        return response.scalars().all()

    async def get_deliveries_by_params(
        self, parameters: dict[str, Any]
    ) -> tuple[list[Delivery], int] | None:
        """Получение списка посылок по параметрам из базы данных"""

        if not parameters.get("user_id"):
            return None, 0

        # Устанавливаем значения по умолчанию для пагинации
        page_size = parameters.get("page_size")
        page_number = parameters.get("page_number")

        # Инициализируем базовые условия
        where_conditions = [Delivery.user_id == parameters["user_id"]]

        # Обработка фильтра по типу посылки
        type_id = parameters.get("type")
        if type_id is not None and type_id != "":
            where_conditions.append(Delivery.delivery_type == type_id)

        # Обработка фильтра по наличию стоимости доставки
        cost_param = parameters.get("cost")
        if cost_param == 1:
            where_conditions.append(Delivery.shipping_cost.isnot(None))
        elif cost_param == 0:
            where_conditions.append(Delivery.shipping_cost.is_(None))

        # Получаем общее количество
        total = (
            await self.session.execute(
                select(func.count())
                .select_from(Delivery)
                .where(*where_conditions)
            )
        ).scalar_one()

        # Вычисляем offset для пагинации
        offset = (page_number - 1) * page_size

        response = await self.session.execute(
            select(Delivery, DeliveryType.name.label("type_name"))
            .where(*where_conditions)
            .limit(page_size)
            .offset(offset)
            .order_by(Delivery.created_at.desc())
            .join(DeliveryType, Delivery.delivery_type == DeliveryType.id)
        )

        # Обрабатываем результат и добавляем type_name к каждому объекту
        results = []
        for delivery, type_name in response.all():
            delivery.type_name = type_name
            results.append(delivery)

        return results, total

    async def get_delivery(self, delivery_id: str) -> Delivery | None:
        """Получение посылки по id из базы данных"""

        response = await self.session.execute(
            select(Delivery, DeliveryType.name.label("type_name"))
            .where(Delivery.id == delivery_id)
            .join(DeliveryType, Delivery.delivery_type == DeliveryType.id)
        )

        result = response.first()
        if result:
            delivery, type_name = result
            delivery.type_name = type_name
            return delivery
        return None

    async def delivery_type_exists(self, delivery_type_id: int) -> bool:
        """Проверяет, существует ли тип посылки"""

        response = await self.session.execute(
            select(DeliveryType).where(DeliveryType.id == delivery_type_id)
        )
        return response.scalar_one_or_none() is not None

    async def get_delivery_type_id(self, type_name: str) -> int:
        """Получение id типа посылки из базы данных"""

        response = await self.session.execute(
            select(DeliveryType.id).where(DeliveryType.name == type_name)
        )
        return response.scalar_one_or_none()


def get_db_engine(
    session: AsyncSession = Depends(get_session),
) -> MysqlEngine:
    """Получение движка базы данных"""

    return MysqlEngine(session)
