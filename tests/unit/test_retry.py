import pytest

from ai_fashion_studio.services.retry import call_with_retries, is_transient_error


class FakeApiError(Exception):
    def __init__(self, status_code):
        super().__init__(f"status {status_code}")
        self.status_code = status_code


def test_transient_classification() -> None:
    class APITimeoutError(Exception):
        pass

    class APIConnectionError(Exception):
        pass

    assert is_transient_error(FakeApiError(429)) is True
    assert is_transient_error(FakeApiError(503)) is True
    assert is_transient_error(TimeoutError("timed out")) is True
    assert is_transient_error(APITimeoutError("timed out")) is True
    assert is_transient_error(APIConnectionError("unreachable")) is True
    assert is_transient_error(FakeApiError(401)) is False
    assert is_transient_error(FakeApiError(400)) is False
    assert is_transient_error(ValueError("bad input")) is False


def test_retries_transient_errors_until_success() -> None:
    attempts = []
    delays = []

    def operation() -> str:
        attempts.append(1)
        if len(attempts) < 3:
            raise FakeApiError(429)
        return "ok"

    result = call_with_retries(
        operation, max_retries=3, base_delay_seconds=0.5, sleep=delays.append
    )

    assert result == "ok"
    assert len(attempts) == 3
    assert delays == [0.5, 1.0]


def test_non_transient_errors_fail_immediately() -> None:
    def operation() -> None:
        raise FakeApiError(401)

    with pytest.raises(FakeApiError):
        call_with_retries(operation, max_retries=5, sleep=lambda _: None)


def test_retry_budget_is_respected() -> None:
    attempts = []

    def operation() -> None:
        attempts.append(1)
        raise FakeApiError(500)

    with pytest.raises(FakeApiError):
        call_with_retries(operation, max_retries=2, sleep=lambda _: None)

    assert len(attempts) == 3
