import asyncio
import time
from typing import Awaitable, Callable, Generic, TypeVar

T = TypeVar("T")


class TTLCache(Generic[T]):
    """Caches a single value in memory for ttl_seconds.

    - Errors are never cached: if the loader raises, the next call retries.
    - The lock makes concurrent requests wait for a single upstream call
      instead of all of them hitting the external API at the same time.
    """

    def __init__(self, ttl_seconds: float) -> None:
        self._ttl = ttl_seconds
        self._value: T | None = None
        self._expires_at = 0.0
        self._lock = asyncio.Lock()

    def _is_fresh(self) -> bool:
        return self._value is not None and time.monotonic() < self._expires_at

    async def get_or_load(self, loader: Callable[[], Awaitable[T]]) -> T:
        if self._is_fresh():
            return self._value  # type: ignore[return-value]

        async with self._lock:
            if self._is_fresh():
                return self._value  # type: ignore[return-value]

            value = await loader()
            self._value = value
            self._expires_at = time.monotonic() + self._ttl
            return value