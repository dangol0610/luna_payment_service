import json

import aio_pika
from aio_pika.abc import AbstractChannel, AbstractRobustConnection

from src.settings.settings import settings


class RabbitPublisher:
    """
    A class for publishing messages to RabbitMQ.
    """

    def __init__(self):
        """
        Initializes the RabbitPublisher with the RabbitMQ URL from settings.
        """
        self.url = settings.rabbitmq_url
        self.connection: AbstractRobustConnection | None = None
        self.channel: AbstractChannel | None = None

    async def connect(self):
        """
        Establishes a connection to RabbitMQ.
        """
        self.connection = await aio_pika.connect_robust(self.url)
        self.channel = await self.connection.channel()

    async def publish(self, message: dict, routing_key: str):
        """
        Publishes a message to RabbitMQ.

        :param message: The message to publish.
        :param routing_key: The routing key for the message.
        """
        if self.channel is None:
            await self.connect()

        body = json.dumps(message).encode()

        if self.channel is not None:
            await self.channel.default_exchange.publish(
                aio_pika.Message(
                    body=body,
                    content_type="application/json",
                    delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
                ),
                routing_key=routing_key,
            )

    async def close(self):
        """
        Closes the RabbitMQ connection and channel.
        """
        if self.channel:
            await self.channel.close()
        if self.connection and not self.connection.is_closed:
            await self.connection.close()


# RabbitMQ publisher instance
publisher = RabbitPublisher()
