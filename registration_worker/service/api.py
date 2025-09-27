from typing import Any, AsyncGenerator
from contextlib import asynccontextmanager
import logging
from abc import ABC, abstractmethod
import json

import aiohttp


class ApiServiceABC(ABC):
    @abstractmethod
    async def get_data(self, url: str) -> dict[str, Any]:
        """Получение данных из API"""
        pass

    @abstractmethod
    async def close(self) -> None:
        """Закрытие соединения с API"""
        pass


class ApiService(ApiServiceABC):
    def __init__(self) -> None:
        connector = aiohttp.TCPConnector(ssl=False, force_close=True)
        timeout = aiohttp.ClientTimeout(total=30)
        self.session = aiohttp.ClientSession(
            connector=connector, timeout=timeout
        )

    async def get_data(self, url: str) -> dict[str, Any]:
        """Получение данных из API"""
        logging.info(f"GET запрос к: {url}")
        async with self.session.get(url) as response:
            response.raise_for_status()
            # Получаем текст ответа и парсим как JSON
            response_text = await response.text()
            return json.loads(response_text)

    async def close(self):
        """Закрытие соединения с API"""
        await self.session.close()


@asynccontextmanager
async def get_api_service() -> AsyncGenerator[ApiServiceABC, Any]:
    api_service = ApiService()
    try:
        yield api_service
    except Exception:
        await api_service.close()
        raise
    finally:
        await api_service.close()
