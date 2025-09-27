from datetime import datetime
import uuid

from sqlalchemy import Integer, Column, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class CommonMixin:
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    modified_at = Column(
        DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )


class DeliveryType(CommonMixin, Base):
    __tablename__ = "delivery_type"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)

    def model_dump(self):
        return {
            "id": self.id,
            "name": self.name,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
        }


class Delivery(CommonMixin, Base):
    __tablename__ = "delivery"

    id = Column(
        String(36),
        primary_key=True,
        nullable=False,
        default=lambda: str(uuid.uuid4()),
    )
    name = Column(String(255), nullable=False)
    weight = Column(Float, nullable=False)
    delivery_type = Column(Integer, ForeignKey("delivery_type.id"))
    content_cost = Column(Float, nullable=False)
    user_id = Column(String(36), nullable=False)
    shipping_cost = Column(Float, nullable=True)

    def model_dump(self):
        return {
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
