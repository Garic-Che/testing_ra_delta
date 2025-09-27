from http import HTTPStatus
from datetime import datetime, timezone

from fastapi import APIRouter

from core.config import settings
from .schemes import Health

router = APIRouter()


@router.get(
    "/",
    response_model=Health,
    summary="Health Check",
    status_code=HTTPStatus.OK,
)
async def health_check():
    """
    Health Check для сервиса международной доставки.
    Возвращает основную информацию о сервисе и статус.
    """
    return Health(
        status="ok",
        service="international-delivery-service",
        timestamp=datetime.now(timezone.utc).isoformat(),
        version=settings.project_version,
    )
