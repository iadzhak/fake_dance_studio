import asyncio
from contextlib import contextmanager
from typing import Iterator

import aiohttp
from aiogoogle.excs import AiogoogleError, AuthError, HTTPError

from src.domain.errors import (
    CalendarAccessError,
    DomainError,
    ExternalServiceUnavailable,
    GoogleAuthError,
    NonRetryableError,
)

_AUTH_OAUTH_ERRORS = {'invalid_grant', 'invalid_client', 'unauthorized_client'}
_RETRYABLE_STATUSES = {429, 500, 502, 503, 504}
_RETRYABLE_403_REASONS = {'rateLimitExceeded', 'userRateLimitExceeded', 'quotaExceeded'}


def _json(exc: HTTPError) -> dict:
    data = getattr(exc.res, 'json', None)
    return data if isinstance(data, dict) else {}


def _retry_after(exc: HTTPError) -> float | None:
    headers = getattr(exc.res, 'headers', None) or {}
    value = headers.get('Retry-After') or headers.get('retry-after')
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _error_reason(exc: HTTPError) -> str | None:
    error = _json(exc).get('error')
    if isinstance(error, str):  # OAuth-эндпоинт: {"error": "invalid_grant"}
        return error
    if isinstance(error, dict):  # API: {"error": {"errors": [{"reason": ...}]}}
        errors = error.get('errors') or [{}]
        return errors[0].get('reason')
    return None


def translate(exc: Exception) -> Exception:
    """Переводит ошибки aiogoogle/сети в доменные; неизвестные возвращает как есть."""
    if isinstance(exc, DomainError):
        return exc
    if isinstance(exc, AuthError):
        return GoogleAuthError('Google отклонил авторизацию (401).')
    if isinstance(exc, HTTPError):
        status = exc.res.status_code if exc.res is not None else None
        reason = _error_reason(exc)
        if status == 400 and reason in _AUTH_OAUTH_ERRORS:
            return GoogleAuthError(f'Google отклонил креды: {reason}.')
        if status in _RETRYABLE_STATUSES or (status == 403 and reason in _RETRYABLE_403_REASONS):
            return ExternalServiceUnavailable(
                f'Google Calendar временно недоступен (HTTP {status}).',
                retry_after=_retry_after(exc),
            )
        if status in (403, 404):
            return CalendarAccessError(f'Нет доступа к календарю или он не найден (HTTP {status}).')
        return NonRetryableError(f'Ошибка Google API (HTTP {status}).')
    if isinstance(exc, (aiohttp.ClientError, asyncio.TimeoutError)):
        return ExternalServiceUnavailable('Не удалось связаться с Google.')
    if isinstance(exc, AiogoogleError):
        return NonRetryableError(f'Ошибка aiogoogle: {exc}')
    return exc


@contextmanager
def translate_errors() -> Iterator[None]:
    try:
        yield
    except Exception as e:
        translated = translate(e)
        if translated is e:
            raise
        raise translated from e
