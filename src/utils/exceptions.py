class DatabaseError(Exception):
    """Base exception for database errors."""

    pass


class PaymentNotFoundError(Exception):
    """Exception raised when a payment is not found."""

    pass
