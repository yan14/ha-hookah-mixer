"""Nothing is stored: the demo starts anew with every visit."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


class Store[T]:
    first: Any = None  # what the demo starts with

    def __init__(self, *_args: Any, **_options: Any) -> None:
        pass

    async def async_load(self) -> T | None:
        return self.first

    def async_delay_save(self, _data: Callable[[], T], _delay: float = 0) -> None:
        pass
