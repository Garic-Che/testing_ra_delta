from datetime import datetime
import uuid

from sqlalchemy import (
    Integer,
    Column,
    String,
    Float,
    DateTime,
    ForeignKey,
    Index,
)

from db.mysql import Base


class CommonMixin:
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    modified_at = Column(
        DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )


class DeliveryType(CommonMixin, Base):
    __tablename__ = "delivery_type"

    id = Column(Integer, primary_key=True, autoincrement=True)
    # название типа посылки
    name = Column(String(255), nullable=False)

    def model_dump(self):
        return {
            "id": self.id,
            "name": self.name,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
        }

    # Индексы для оптимизации запросов
    __table_args__ = (Index("idx_delivery_type_name", "name"),)


class Delivery(CommonMixin, Base):
    __tablename__ = "delivery"

    id = Column(
        String(36),
        primary_key=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
    )
    # название посылки
    name = Column(String(255), nullable=False)
    # вес посылки
    weight = Column(Float, nullable=False)
    # ссылка на тип посылки
    delivery_type = Column(Integer, ForeignKey("delivery_type.id"))
    # стоимость содержимого посылки
    content_cost = Column(Float, nullable=False)
    # id пользователя
    user_id = Column(String(36), nullable=False)
    # стоимость доставки
    shipping_cost = Column(Float, nullable=True)

    def model_dump(self):
        result = {
            "id": self.id,
            "name": self.name,
            "weight": self.weight,
            "delivery_type": self.delivery_type,
            "content_cost": self.content_cost,
            "user_id": self.user_id,
            "shipping_cost": self.shipping_cost,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
        }
        # Добавляем type_name если он был установлен
        if hasattr(self, "type_name"):
            result["type_name"] = self.type_name
        return result

    # Индексы для оптимизации запросов
    __table_args__ = (
        # для фильтрации посылок по пользователю
        Index("idx_delivery_user_id", "user_id"),
        # для фильтрации посылок по типу
        Index("idx_delivery_delivery_type", "delivery_type"),
        # для сортировки по дате создания
        Index("idx_delivery_created_at", "created_at"),
        # для фильтрации по стоимости доставки
        Index("idx_delivery_shipping_cost", "shipping_cost"),
        # для запросов с пагинацией
        Index("idx_delivery_user_created", "user_id", "created_at"),
        # для фильтрации по пользователю и типу
        Index("idx_delivery_user_type", "user_id", "delivery_type"),
        # для фильтрации по пользователю и стоимости доставки
        Index("idx_delivery_user_shipping", "user_id", "shipping_cost"),
    )
