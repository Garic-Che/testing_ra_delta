"""функциональные тесты для регистрации посылки"""

import json
import time

import pytest

from tests.functional.testdata.delivery_data import (
    generate_one_delivery_data,
    generate_one_delivery_type_data,
)


# регистрация посылки
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "delivery_data",
    [
        (generate_one_delivery_data()),
    ],
    ids=["delivery registered"],
)
async def test_register_delivery(
    mysql_write_delivery_types,
    rabbitmq_publish,
    mysql_read_delivery,
    delivery_data,
):
    # генерируем тип посылки
    delivery_type_id = delivery_data["delivery_type"]
    delivery_type_data = generate_one_delivery_type_data(
        delivery_type_id=delivery_type_id
    )
    await mysql_write_delivery_types(delivery_type_data)
    # убираем shipping_cost из данных посылки.
    del delivery_data["shipping_cost"]

    # отправляем сообщение в RabbitMQ
    await rabbitmq_publish(json.dumps(delivery_data))
    # ждем 10 секунд, чтобы обработка сообщения в RabbitMQ завершилась
    time.sleep(10)
    # получаем данные из MySQL
    delivery = await mysql_read_delivery(delivery_data["id"])

    assert delivery is not None
    assert delivery.name == delivery_data["name"]
    assert delivery.weight == delivery_data["weight"]
    assert delivery.delivery_type == delivery_type_id
    assert delivery.content_cost == delivery_data["content_cost"]
    assert delivery.user_id == delivery_data["user_id"]
