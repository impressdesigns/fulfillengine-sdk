"""Custom exceptions for the Fulfill Engine API."""


class FulfillEngineError(Exception):
    """Raised when Fulfill Engine refuses a request, with the status and the messages it gave."""

    def __init__(self, status_code: int, messages: list[str]) -> None:
        """Keep the status and messages for a caller that handles them."""
        self.status_code = status_code
        self.messages = messages
        super().__init__(f"Fulfill Engine answered {status_code}: {'; '.join(messages) or 'no message'}")


class RateLimitedError(FulfillEngineError):
    """Raised on a 429. ``retry_after`` is the seconds Fulfill Engine asked the caller to wait."""

    def __init__(self, messages: list[str], retry_after: int | None) -> None:
        """Keep the wait Fulfill Engine asked for."""
        self.retry_after = retry_after
        super().__init__(429, messages)
