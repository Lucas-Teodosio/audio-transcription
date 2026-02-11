import json
import pika
from typing import Dict, Any

from shared.config.rabbitmq import (
    RABBITMQ_HOST,
    RABBITMQ_PORT,
    RABBITMQ_USER,
    RABBITMQ_PASSWORD,
    STT_EXCHANGE,
    STT_ROUTING_KEY,
)


def publish_transcription_job(message: Dict[str, Any]) -> None:
    credentials = pika.PlainCredentials(
        RABBITMQ_USER,
        RABBITMQ_PASSWORD,
    )

    params = pika.ConnectionParameters(
        host=RABBITMQ_HOST,
        port=RABBITMQ_PORT,
        credentials=credentials,
    )

    connection = pika.BlockingConnection(params)
    channel = connection.channel()

    channel.basic_publish(
        exchange=STT_EXCHANGE,
        routing_key=STT_ROUTING_KEY,
        body=json.dumps(message),
        properties=pika.BasicProperties(
            content_type="application/json",
            delivery_mode=2,  # persistente
        ),
    )

    connection.close()
