class DatabaseError(Exception):
    """Base exception for database errors."""

    pass


class PaymentNotFoundError(Exception):
    """Exception raised when a payment is not found."""

    pass


class PaymentProcessingError(Exception):
    """Exception raised when a payment processing error occurs."""

    pass


class WebhookDeliveryError(Exception):
    """Exception raised when a webhook delivery fails."""

    pass
