"""Provider interfaces and implementations.

Importing this package registers every bundled provider. The OpenAI adapter
imports its SDK lazily at construction time, so registration stays safe in
environments without credentials or the SDK installed.
"""

from .mock import MockFashionProvider
from .openai import OpenAIProvider
from .registry import ProviderRegistry

__all__ = ["MockFashionProvider", "OpenAIProvider", "ProviderRegistry"]
