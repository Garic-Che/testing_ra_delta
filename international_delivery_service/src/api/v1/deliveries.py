from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi_limiter.depends import RateLimiter

from services.delivery import DeliveryService, get_delivery_service
from api.v1.schemes import (
    DeliveryCreate,
    DeliveryType,
    DeliveryID,
    Delivery,
    PaginatedDeliveries,
)
from api.v1.pagination import PaginatedParams
from services.bearer import security_jwt
from core.config import settings

router = APIRouter()


@router.post(
    "/register",
    response_model=DeliveryID,
    summary="Регистрация посылки",
    status_code=HTTPStatus.CREATED,
    dependencies=[
        Depends(
            RateLimiter(
                times=settings.rate_limit_times,
                seconds=settings.rate_limit_seconds,
            )
        )
    ],
)
async def register_delivery(
    user: Annotated[dict, Depends(security_jwt)],
    delivery_data: DeliveryCreate,
    delivery_service: DeliveryService = Depends(get_delivery_service),
) -> DeliveryID:
    delivery = await delivery_service.register_delivery(delivery_data, user)
    if not delivery:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND, detail="delivery not registered"
        )

    return DeliveryID(id=delivery.id)


@router.get(
    "/types",
    response_model=list[DeliveryType],
    summary="Типы посылок",
    status_code=HTTPStatus.OK,
    dependencies=[
        Depends(
            RateLimiter(
                times=settings.rate_limit_times,
                seconds=settings.rate_limit_seconds,
            )
        )
    ],
)
async def delivery_types(
    delivery_service: DeliveryService = Depends(get_delivery_service),
) -> list[DeliveryType]:
    delivery_types = await delivery_service.get_delivery_types()
    if not delivery_types:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND, detail="delivery types not found"
        )

    return [
        DeliveryType.model_validate(delivery_type.model_dump())
        for delivery_type in delivery_types
    ]


@router.get(
    "/",
    response_model=PaginatedDeliveries,
    summary="Получение списка своих посылок",
    status_code=HTTPStatus.OK,
    dependencies=[
        Depends(
            RateLimiter(
                times=settings.rate_limit_times,
                seconds=settings.rate_limit_seconds,
            )
        )
    ],
)
async def delivery_list(
    user: Annotated[dict, Depends(security_jwt)],
    pagination: PaginatedParams = Depends(),
    delivery_service: DeliveryService = Depends(get_delivery_service),
) -> PaginatedDeliveries:
    parameters = {
        "type": pagination.type,
        "cost": pagination.cost,
        "page_size": pagination.page_size,
        "page_number": pagination.page_number,
    }
    deliveries = await delivery_service.get_deliveries_by_parameters(
        parameters, user
    )
    if not deliveries:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND, detail="deliveries not found"
        )

    return PaginatedDeliveries.model_validate(deliveries.model_dump())


@router.get(
    "/{delivery_id}",
    response_model=Delivery,
    summary="Полная информация по посылке",
    status_code=HTTPStatus.OK,
    dependencies=[
        Depends(
            RateLimiter(
                times=settings.rate_limit_times,
                seconds=settings.rate_limit_seconds,
            )
        )
    ],
)
async def delivery_details(
    user: Annotated[dict, Depends(security_jwt)],
    delivery_id: str,
    delivery_service: DeliveryService = Depends(get_delivery_service),
) -> Delivery:
    delivery = await delivery_service.get_delivery_by_id(delivery_id, user)
    if not delivery:
        raise HTTPException(
            status_code=HTTPStatus.NOT_FOUND, detail="delivery not found"
        )

    return Delivery.model_validate(delivery.model_dump())
