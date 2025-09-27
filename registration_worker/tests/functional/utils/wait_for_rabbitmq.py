from pika import BlockingConnection, ConnectionParameters, PlainCredentials
import backoff

from helpers import RabbitMQSettings


@backoff.on_exception(backoff.expo, exception=ValueError, max_time=60)
def check_rabbitmq_connection(connection: BlockingConnection):
    """Проверяет, что соединение с RabbitMQ активно"""
    if connection.is_closed:
        raise ValueError("Connection is closed")

    try:
        channel = connection.channel()
        channel.close()
    except Exception as e:
        raise ValueError(f"Connection failed: {e}")


if __name__ == "__main__":
    rabbitmq_settings = RabbitMQSettings()

    credentials = PlainCredentials(
        username=rabbitmq_settings.username,
        password=rabbitmq_settings.password,
    )
    rabbitmq_client = BlockingConnection(
        ConnectionParameters(
            host=rabbitmq_settings.host,
            port=rabbitmq_settings.port,
            credentials=credentials,
        )
    )

    try:
        check_rabbitmq_connection(rabbitmq_client)
        print("RabbitMQ connection is healthy")
    except Exception as e:
        raise e
    finally:
        rabbitmq_client.close()
