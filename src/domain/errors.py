class DomainError(Exception):
    """Базовое исключение приложения."""


class RetryableError(DomainError):
    """Временный сбой: повтор запроса имеет смысл."""

    def __init__(self, message: str = '', retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class ExternalServiceUnavailable(RetryableError):
    """Внешний сервис недоступен: сеть, таймаут, 5xx, 429."""


class NonRetryableError(DomainError):
    """Повтор бесполезен, нужно вмешательство."""


class GoogleAuthError(NonRetryableError):
    """Нет кредов/refresh_token, invalid_grant или 401: нужна реавторизация через /google/auth."""


class CalendarAccessError(NonRetryableError):
    """Нет доступа к календарю или он не найден (403/404)."""
