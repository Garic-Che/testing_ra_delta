from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Any
import logging
import uuid

from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy import (
    insert,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Index,
)
from datetime import datetime

from core.config import settings
from exception.app import RegWorkerException
from schema.models import DeliveryDataWithShippingCost

MYSQL_POOL_SIZE = settings.mysql_pool_size
MYSQL_MAX_OVERFLOW = settings.mysql_max_overflow

# Создаём базовый класс для будущих моделей
Base = declarative_base()
# Создаём движок
dsn = (
    f"mysql+aiomysql://{settings.mysql_user}:{settings.mysql_password}@"
    f"{settings.mysql_host}:{settings.mysql_port}/{settings.mysql_db}"
)
engine = create_async_engine(
    dsn,
    echo=settings.debug,
    future=True,
    pool_size=MYSQL_POOL_SIZE,
    max_overflow=MYSQL_MAX_OVERFLOW,
    pool_pre_ping=True,
)
async_session = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)


class Delivery(Base):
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
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    modified_at = Column(
        DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )

    # Индексы для оптимизации запросов
    __table_args__ = (
        Index("idx_delivery_user_id", "user_id"),
        Index("idx_delivery_delivery_type", "delivery_type"),
        Index("idx_delivery_created_at", "created_at"),
        Index("idx_delivery_shipping_cost", "shipping_cost"),
        Index("idx_delivery_user_created", "user_id", "created_at"),
        Index("idx_delivery_user_type", "user_id", "delivery_type"),
        Index("idx_delivery_user_shipping", "user_id", "shipping_cost"),
    )


class DBServiceABC(ABC):
    @abstractmethod
    async def create_delivery(
        self, delivery_data: DeliveryDataWithShippingCost
    ) -> None:
        """Создание посылки в базе данных"""

        pass


class DBService(DBServiceABC):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        logging.debug(f"Инициализирована сессия: {self.session}")

    async def create_delivery(
        self, delivery_data: DeliveryDataWithShippingCost
    ) -> None:
        """Создание посылки в базе данных"""

        if not self.session:
            raise RegWorkerException("Сессия не инициализирована")
        await self.session.execute(
            insert(Delivery).values(delivery_data.model_dump())
        )
        await self.session.commit()
        logging.info(f"Посылка создана в базе данных: {delivery_data}")


@asynccontextmanager
async def get_db_service() -> AsyncGenerator[DBServiceABC, Any]:
    """Получение сервиса базы данных"""

    async with async_session() as session:
        try:
            yield DBService(session)
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
