from typing import AsyncGenerator

from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

from core.config import settings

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


# Функция понадобится при внедрении зависимостей
# Dependency
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        try:
            yield session
        except Exception as e:
            await session.rollback()
            raise e
        finally:
            await session.close()


async def create_database() -> None:
    """Создание базы данных (не для продакшена)"""

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def purge_database() -> None:
    """Удаление базы данных (не для продакшена)"""

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
