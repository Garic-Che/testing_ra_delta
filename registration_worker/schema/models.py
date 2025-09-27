from pydantic import BaseModel


class DeliveryData(BaseModel):
    """Сведения о поступившей посылке"""

    id: str
    name: str
    weight: float
    delivery_type: int
    content_cost: float
    user_id: str


class DeliveryDataWithShippingCost(DeliveryData):
    """Сведения о посылке с рассчитанной стоимостью доставки"""

    shipping_cost: float


class ExchangeRate(BaseModel):
    """Курс доллара"""

    value: float
