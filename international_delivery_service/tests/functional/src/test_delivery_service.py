"""функциональные тесты эндпоинтов"""

from http import HTTPStatus
import uuid

import pytest

from tests.functional.testdata.delivery_data import (
    generate_deliveries_data,
    generate_one_delivery_data,
    generate_one_delivery_type_data,
    generate_delivery_types_data,
)


# регистрация посылки
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "delivery_data, delivery_type_id, expected_status",
    [
        (
            generate_one_delivery_data(delivery_type_id=1),
            1,
            HTTPStatus.CREATED,
        ),
        (
            generate_one_delivery_data(delivery_type_id=5),
            2,
            HTTPStatus.NOT_FOUND,
        ),
    ],
    ids=["delivery registered", "delivery not registered"],
)
async def test_register_delivery(
    make_post_request,
    mysql_write_delivery_types,
    encode_token,
    delivery_data,
    delivery_type_id,
    expected_status,
):
    # генерируем тип посылки
    delivery_type_data = generate_one_delivery_type_data(
        delivery_type_id=delivery_type_id
    )
    await mysql_write_delivery_types(delivery_type_data)
    # убираем shipping_cost из данных посылки.
    # В запросе на регистрацию его не передают.
    del delivery_data["shipping_cost"]

    token = await encode_token({"user_id": delivery_data["user_id"]})
    response = await make_post_request(
        "/api/v1/delivery/register", data=delivery_data, token=token
    )

    assert response["status"] == expected_status


# вывод всех посылок
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "deliveries_len, deliveries_len_second_user, param_data, expected_answer",
    [
        (0, 0, {"cost": 1}, {"status": HTTPStatus.NOT_FOUND}),
        (10, 0, {"cost": 1}, {"status": HTTPStatus.OK, "length": 10}),
        (10, 10, {"cost": 1}, {"status": HTTPStatus.OK, "length": 10}),
        (60, 0, {"cost": 1}, {"status": HTTPStatus.OK, "length": 50}),
        (
            20,
            0,
            {"cost": 1, "page_size": 10},
            {"status": HTTPStatus.OK, "length": 10},
        ),
        (
            60,
            0,
            {"cost": 1, "page_number": 3},
            {"status": HTTPStatus.NOT_FOUND},
        ),
    ],
)
async def test_show_all_deliveries(
    make_get_request,
    mysql_write_delivery,
    mysql_write_delivery_types,
    encode_token,
    deliveries_len,
    deliveries_len_second_user,
    param_data,
    expected_answer,
):
    # генерируем тип посылки
    delivery_type_data = generate_one_delivery_type_data(delivery_type_id=1)
    await mysql_write_delivery_types(delivery_type_data)
    # генерируем данные основного юзера
    user_id = str(uuid.uuid4())
    deliveries_data = generate_deliveries_data(
        deliveries_len=deliveries_len,
        user_id=user_id,
        delivery_type_id=1,
    )
    await mysql_write_delivery(deliveries_data)
    # генерируем данные второго юзера
    user_id2 = str(uuid.uuid4())
    deliveries_data_second_user = generate_deliveries_data(
        deliveries_len=deliveries_len_second_user,
        user_id=user_id2,
        delivery_type_id=1,
    )
    await mysql_write_delivery(deliveries_data_second_user)

    token = await encode_token({"user_id": user_id})
    response = await make_get_request(
        "/api/v1/delivery", parameters=param_data, token=token
    )

    assert response["status"] == expected_answer["status"]
    if expected_answer["status"] == HTTPStatus.NOT_FOUND:
        return
    assert len(response["body"].get("deliveries")) == expected_answer["length"]


# вывод посылки по id
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "delivery_id, expected_status",
    [
        ("3e5351d6-4e4a-486b-8529-977672177a07", HTTPStatus.OK),
        ("aaefd58e-4f58-43b6-89ed-e639580bbf78", HTTPStatus.NOT_FOUND),
    ],
    ids=["delivery exist", "delivery not exist"],
)
async def test_one_delivery(
    make_get_request,
    mysql_write_delivery,
    mysql_write_delivery_types,
    encode_token,
    delivery_id,
    expected_status,
):
    # генерируем тип посылки
    delivery_type_data = generate_one_delivery_type_data(delivery_type_id=1)
    await mysql_write_delivery_types(delivery_type_data)
    # генерируем данные посылки
    user_id = str(uuid.uuid4())
    delivery_data = generate_one_delivery_data(
        delivery_id="3e5351d6-4e4a-486b-8529-977672177a07",
        user_id=user_id,
        delivery_type_id=1,
    )
    await mysql_write_delivery(delivery_data)

    token = await encode_token({"user_id": user_id})
    response = await make_get_request(
        f"/api/v1/delivery/{delivery_id}", token=token
    )

    assert response["status"] == expected_status


# вывод списка посылок с учётом кеша в Redis
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "deliveries_len, param_data, expected_answer",
    [
        (0, {"cost": 1}, {"status": HTTPStatus.NOT_FOUND}),
        (10, {"cost": 1}, {"status": HTTPStatus.OK, "length": 10}),
        (60, {"cost": 1}, {"status": HTTPStatus.OK, "length": 50}),
        (
            20,
            {"cost": 1, "page_size": 10},
            {"status": HTTPStatus.OK, "length": 10},
        ),
        (
            50 * 11,
            {"cost": 1, "page_number": 11},
            {"status": HTTPStatus.NOT_FOUND},
        ),
    ],
)
async def test_cache_all_delivery(
    make_get_request,
    mysql_write_delivery,
    mysql_write_delivery_types,
    mysql_delete_data,
    encode_token,
    deliveries_len,
    param_data,
    expected_answer,
):
    # генерируем тип посылки
    delivery_type_data = generate_one_delivery_type_data(delivery_type_id=1)
    await mysql_write_delivery_types(delivery_type_data)
    # генерируем данные посылок
    user_id = str(uuid.uuid4())
    deliveries_data = generate_deliveries_data(
        deliveries_len=deliveries_len,
        user_id=user_id,
        delivery_type_id=1,
    )
    await mysql_write_delivery(deliveries_data)

    token = await encode_token({"user_id": user_id})
    response = await make_get_request(
        "/api/v1/delivery", parameters=param_data, token=token
    )
    await mysql_delete_data()
    response = await make_get_request(
        "/api/v1/delivery", parameters=param_data, token=token
    )

    assert response["status"] == expected_answer["status"]
    if expected_answer["status"] == HTTPStatus.NOT_FOUND:
        return
    assert len(response["body"].get("deliveries")) == expected_answer["length"]


# вывод типов посылок
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "types_len, expected_status",
    [
        (1, HTTPStatus.OK),
        (0, HTTPStatus.NOT_FOUND),
    ],
    ids=["delivery exist", "delivery not exist"],
)
async def test_delivery_types(
    make_get_request,
    mysql_write_delivery_types,
    types_len,
    expected_status,
):
    # генерируем данные типов посылок
    delivery_data_types = generate_delivery_types_data(
        delivery_types_len=types_len,
    )
    await mysql_write_delivery_types(delivery_data_types)
    response = await make_get_request("/api/v1/delivery/types")

    assert response["status"] == expected_status
    if expected_status == HTTPStatus.OK:
        assert len(response["body"]) == types_len
