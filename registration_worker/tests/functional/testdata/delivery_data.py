import uuid


def generate_deliveries_data(
    deliveries_len: int = 1,
    user_id: str = "123e4567-e89b-12d3-a456-426614174000",
    delivery_type_id: int = 1,
):
    deliveries_data = [
        generate_one_delivery_data(
            delivery_name=f"Delivery{delivery_count}",
            user_id=user_id,
            delivery_type_id=delivery_type_id,
        )
        for delivery_count in range(deliveries_len)
    ]
    return deliveries_data


def generate_one_delivery_data(
    delivery_id: str = "",
    delivery_name: str = "Default Delivery",
    user_id: str = "123e4567-e89b-12d3-a456-426614174000",
    delivery_type_id: int = 1,
):
    delivery_id = delivery_id or str(uuid.uuid4())

    # Генерация уникального названия с использованием UUID или случайной строки
    # Добавление короткой части UUID для уникальности
    unique_name = f"{delivery_name}-{uuid.uuid4().hex[:6]}"

    delivery_data = {
        "id": delivery_id,
        "name": unique_name,
        "weight": 10.0,
        "delivery_type": delivery_type_id,
        "content_cost": 100.0,
        "user_id": user_id,
        "shipping_cost": 10.0,
    }
    return delivery_data


def generate_one_delivery_type_data(
    delivery_type_id: int = 1,
    delivery_type_name: str = "Test Delivery Type",
):
    delivery_type_data = {
        "id": delivery_type_id,
        "name": delivery_type_name,
    }
    return delivery_type_data


def generate_delivery_types_data(
    delivery_types_len: int = 1,
):
    delivery_types_data = [
        generate_one_delivery_type_data(
            delivery_type_id=delivery_type_id + 1,
            delivery_type_name=f"Test Delivery Type {delivery_type_id}",
        )
        for delivery_type_id in range(delivery_types_len)
    ]
    return delivery_types_data
