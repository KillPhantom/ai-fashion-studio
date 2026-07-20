"""Bounded retry helpers for transient provider failures.

Retries are classified from exception attributes rather than SDK imports so
this module stays importable without any provider SDK installed. Only
transient failures (rate limits, server errors, timeouts, connection
problems) are retried; client errors such as authentication or validation
fail immediately.
"""

from __future__ import annotations

from collections.abc import Callable
import time
from typing import Any, TypeVar

T = TypeVar("T")

# Status codes that justify another attempt.
_TRANSIENT_STATUS_CODES = frozenset({408, 409, 429, 500, 502, 503, 504})


def is_transient_error(error: BaseException) -> bool:
    """Return True when the failure is worth retrying.

    Classification uses the ``status_code`` attribute that OpenAI SDK
    exceptions carry, then falls back to well-known transient exception
    types and SDK class names (timeout/connection errors do not always
    derive from the builtin types).
    """

    status_code = getattr(error, "status_code", None)
    if isinstance(status_code, int):
        return status_code in _TRANSIENT_STATUS_CODES
    if isinstance(error, (TimeoutError, ConnectionError)):
        return True
    class_name = type(error).__name__
    return "Timeout" in class_name or "Connection" in class_name


def call_with_retries(
    operation: Callable[[], T],
    *,
    max_retries: int,
    base_delay_seconds: float = 1.0,
    max_delay_seconds: float = 20.0,
    sleep: Callable[[float], None] = time.sleep,
    on_retry: Callable[[int, BaseException, float], None] | None = None,
) -> T:
    """Run ``operation`` with exponential backoff on transient errors.

    ``max_retries`` counts additional attempts after the first call, so a
    value of 0 means exactly one attempt. Backoff doubles per attempt and is
    capped at ``max_delay_seconds``.
    """

    if max_retries < 0:
        raise ValueError("max_retries cannot be negative")
    attempt = 0
    while True:
        try:
            return operation()
        except Exception as error:
            if attempt >= max_retries or not is_transient_error(error):
                raise
            delay = min(base_delay_seconds * (2**attempt), max_delay_seconds)
            if on_retry is not None:
                on_retry(attempt + 1, error, delay)
            sleep(delay)
            attempt += 1
