from faststream.rabbit import ExchangeType, QueueType, RabbitExchange, RabbitQueue

"""Dead-letter exchange and queue for payment-related messages."""
dlx = RabbitExchange("dead-letter-exchange", type=ExchangeType.DIRECT)
dlq = RabbitQueue("dead-letter-queue", routing_key="payment.dlq")


"""Queue for payment created events."""
payment_created = RabbitQueue(
    name="payment.created",
    durable=True,
    queue_type=QueueType.QUORUM,
    arguments={
        "x-delivery-limit": 3,
        "x-dead-letter-exchange": "dead-letter-exchange",
        "x-dead-letter-routing-key": "payment.dlq",
    },
)
