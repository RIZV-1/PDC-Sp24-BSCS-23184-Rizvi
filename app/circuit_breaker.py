import time
import asyncio
from enum import Enum
from typing import Callable, Any


class CircuitState(str, Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class CircuitBreakerOpenError(Exception):
    pass


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: float = 10.0,
        half_open_max_calls: int = 1,
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time: float | None = None
        self._half_open_calls = 0

    @property
    def state(self) -> CircuitState:
        if self._state == CircuitState.OPEN and self._last_failure_time is not None:
            if time.monotonic() - self._last_failure_time >= self.recovery_timeout:
                self._state = CircuitState.HALF_OPEN
                self._half_open_calls = 0
        return self._state

    def record_success(self):
        self._failure_count = 0
        self._state = CircuitState.CLOSED
        self._half_open_calls = 0

    def record_failure(self):
        self._failure_count += 1
        self._last_failure_time = time.monotonic()
        if self._failure_count >= self.failure_threshold:
            self._state = CircuitState.OPEN

    async def _run_fallback(self, fallback, *args, **kwargs):
        if asyncio.iscoroutinefunction(fallback):
            return await fallback(*args, **kwargs)
        return fallback(*args, **kwargs)

    async def call(
        self,
        func: Callable[..., Any],
        *args,
        fallback: Callable[..., Any] | None = None,
        **kwargs,
    ) -> Any:
        current_state = self.state

        if current_state == CircuitState.OPEN:
            if fallback:
                return await self._run_fallback(fallback, *args, **kwargs)
            raise CircuitBreakerOpenError(
                f"Circuit breaker is OPEN. {self._failure_count} consecutive failures. "
                f"Recovery in {self.recovery_timeout}s."
            )

        if current_state == CircuitState.HALF_OPEN:
            if self._half_open_calls >= self.half_open_max_calls:
                if fallback:
                    return await self._run_fallback(fallback, *args, **kwargs)
                raise CircuitBreakerOpenError("Circuit is HALF_OPEN and probe limit reached.")
            self._half_open_calls += 1

        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            self.record_success()
            return result
        except Exception:
            self.record_failure()
            if fallback:
                return await self._run_fallback(fallback, *args, **kwargs)
            raise
