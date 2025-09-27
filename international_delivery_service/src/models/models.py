from pydantic import BaseModel, BeforeValidator
from typing import Annotated


class DeliveryCreate(BaseModel):
    """Создание посылки"""

    name: str | None = None
    weight: float | None = None
    delivery_type: int | None = None
    content_cost: float | None = None


class DeliveryCommon(DeliveryCreate):
    """Общие сведения о посылке"""

    id: str | None = None
    user_id: str | None = None


class Delivery(DeliveryCommon):
    """Посылка"""

    id: str
    type_name: str | None = None
    shipping_cost: Annotated[
        float | str,
        BeforeValidator(lambda x: "Не рассчитано" if x is None else x),
    ]


class PaginatedDeliveries(BaseModel):
    """Список посылок с пагинацией"""

    total: int = 0
    page_number: int = 1
    page_size: int = 10
    deliveries: list[Delivery] = []


class DeliveryType(BaseModel):
    """Тип посылки"""

    id: int
    name: str | None = None


class DeliveryTypeList(BaseModel):
    """Список типов посылок"""

    delivery_types: list[DeliveryType] = []
