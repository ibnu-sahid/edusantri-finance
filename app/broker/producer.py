import json
import logging
import aio_pika

from app.core.config import settings

logger = logging.getLogger(__name__)

_connection: aio_pika.RobustConnection | None = None
_channel: aio_pika.RobustChannel | None = None
_exchange: aio_pika.RobustExchange | None = None

EXCHANGE_NAME = "finance_events"


async def setup_rabbitmq() -> None:
    global _connection, _channel, _exchange
    try:
        logger.info("Connecting to RabbitMQ...")
        _connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
        _channel = await _connection.channel()
        _exchange = await _channel.declare_exchange(
            EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True
        )
        logger.info(f"RabbitMQ connected. Exchange '{EXCHANGE_NAME}' ready.")
    except Exception as e:
        logger.error(f"Failed to connect to RabbitMQ: {e}")


async def close_rabbitmq() -> None:
    global _connection, _channel
    if _channel and not _channel.is_closed:
        await _channel.close()
    if _connection and not _connection.is_closed:
        await _connection.close()
    logger.info("RabbitMQ connection closed.")


async def publish_event(routing_key: str, payload: dict) -> None:
    if not _exchange:
        logger.warning("RabbitMQ exchange not initialized. Event not published.")
        return

    try:
        message_body = json.dumps(payload).encode("utf-8")
        message = aio_pika.Message(
            body=message_body,
            content_type="application/json",
            delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
        )
        await _exchange.publish(message, routing_key=routing_key)
        logger.debug(f"Event '{routing_key}' published: {payload}")
    except Exception as e:
        logger.error(f"Failed to publish event '{routing_key}': {e}")
