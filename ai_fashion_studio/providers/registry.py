"""Small provider registry that prevents nodes importing concrete adapters."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any


class UnknownProviderError(LookupError):
    pass


class ProviderRegistry:
    _factories: dict[str, Callable[[], Any]] = {}

    @classmethod
    def register(cls, name: str, factory: Callable[[], Any]) -> None:
        normalized = name.strip().lower()
        if not normalized:
            raise ValueError("provider name cannot be empty")
        cls._factories[normalized] = factory

    @classmethod
    def create(cls, name: str) -> Any:
        normalized = name.strip().lower()
        try:
            return cls._factories[normalized]()
        except KeyError as exc:
            raise UnknownProviderError(f"unknown provider: {name}") from exc

    @classmethod
    def available(cls) -> tuple[str, ...]:
        return tuple(sorted(cls._factories))
