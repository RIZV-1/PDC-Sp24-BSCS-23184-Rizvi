import pytest
import asyncio
from app.circuit_breaker import CircuitBreaker, CircuitState, CircuitBreakerOpenError


async def _succeed(x: str) -> str:
    return f"ok:{x}"


async def _fail(x: str) -> str:
    raise ConnectionError("service down")


async def _fallback(x: str) -> str:
    return f"fallback:{x}"


@pytest.mark.asyncio
async def test_closed_state_on_success():
    cb = CircuitBreaker(failure_threshold=3, recovery_timeout=1.0)
    result = await cb.call(_succeed, "hello")
    assert result == "ok:hello"
    assert cb.state == CircuitState.CLOSED


@pytest.mark.asyncio
async def test_opens_after_threshold_failures():
    cb = CircuitBreaker(failure_threshold=3, recovery_timeout=1.0)

    for _ in range(3):
        with pytest.raises(ConnectionError):
            await cb.call(_fail, "x")

    assert cb.state == CircuitState.OPEN


@pytest.mark.asyncio
async def test_open_state_uses_fallback():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=60.0)

    for _ in range(2):
        with pytest.raises(ConnectionError):
            await cb.call(_fail, "x")

    assert cb.state == CircuitState.OPEN

    result = await cb.call(_fail, "hello", fallback=_fallback)
    assert result == "fallback:hello"


@pytest.mark.asyncio
async def test_open_without_fallback_raises():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=60.0)

    for _ in range(2):
        with pytest.raises(ConnectionError):
            await cb.call(_fail, "x")

    with pytest.raises(CircuitBreakerOpenError):
        await cb.call(_fail, "hello")


@pytest.mark.asyncio
async def test_half_open_recovers_on_success():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.1)

    for _ in range(2):
        with pytest.raises(ConnectionError):
            await cb.call(_fail, "x")

    assert cb.state == CircuitState.OPEN

    await asyncio.sleep(0.15)
    assert cb.state == CircuitState.HALF_OPEN

    result = await cb.call(_succeed, "recover")
    assert result == "ok:recover"
    assert cb.state == CircuitState.CLOSED


@pytest.mark.asyncio
async def test_half_open_reopens_on_failure():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.1)

    for _ in range(2):
        with pytest.raises(ConnectionError):
            await cb.call(_fail, "x")

    await asyncio.sleep(0.15)
    assert cb.state == CircuitState.HALF_OPEN

    with pytest.raises(ConnectionError):
        await cb.call(_fail, "probe")

    assert cb.state == CircuitState.OPEN


@pytest.mark.asyncio
async def test_success_resets_failure_count():
    cb = CircuitBreaker(failure_threshold=3, recovery_timeout=1.0)

    with pytest.raises(ConnectionError):
        await cb.call(_fail, "x")
    with pytest.raises(ConnectionError):
        await cb.call(_fail, "x")

    result = await cb.call(_succeed, "reset")
    assert result == "ok:reset"
    assert cb._failure_count == 0
    assert cb.state == CircuitState.CLOSED
