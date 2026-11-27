"""External-source lookup (web search) — pluggable, offline-safe by default.

The paper's provenance agent traces outputs to potential training sources,
including web search. The bundled :class:`NullWebSearch` returns no hits so the
offline build never touches the network; a real implementation (free-tier search
API, reverse-image lookup) can be slotted in behind the same interface.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class WebHit:
    url: str
    title: str
    snippet: str = ""


class WebSearchProvider(ABC):
    @abstractmethod
    def search(self, query: str, limit: int = 5) -> list[WebHit]:
        """Search for external sources matching ``query``."""


class NullWebSearch(WebSearchProvider):
    """Offline stub — returns no hits."""

    def search(self, query: str, limit: int = 5) -> list[WebHit]:
        return []


def get_web_search() -> WebSearchProvider:
    """Return the configured web-search provider (always the null stub for now)."""
    return NullWebSearch()
