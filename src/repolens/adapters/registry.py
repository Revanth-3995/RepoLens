"""Adapter registry mapping languages to Tier 1 LanguageAdapter instances."""

from __future__ import annotations

from repolens.adapters.base import LanguageAdapter
from repolens.adapters.c_cpp_adapter import CAdapter, CppAdapter
from repolens.adapters.go_adapter import GoAdapter
from repolens.adapters.java_adapter import JavaAdapter
from repolens.adapters.js_ts_adapter import JavaScriptAdapter, TypeScriptAdapter
from repolens.adapters.python_adapter import PythonAdapter
from repolens.graph.enums import Tier


class AdapterRegistry:
    """Stateless registry of all available Phase 1 LanguageAdapters."""

    def __init__(self, adapters: list[LanguageAdapter] | None = None) -> None:
        default_adapters: list[LanguageAdapter] = [
            PythonAdapter(),
            JavaScriptAdapter(),
            TypeScriptAdapter(),
            JavaAdapter(),
            GoAdapter(),
            CAdapter(),
            CppAdapter(),
        ]
        self._by_language: dict[str, LanguageAdapter] = {}
        for adapter in adapters if adapters is not None else default_adapters:
            cap = adapter.capabilities()
            self._by_language[cap.language] = adapter

    def get(self, language: str) -> LanguageAdapter | None:
        """Return the adapter for `language`, or None for Tier 0 text files."""
        return self._by_language.get(language)

    def tier_lookup(self) -> dict[str, Tier]:
        """Return mapping of language -> Tier for all registered adapters."""
        return {lang: ad.capabilities().tier for lang, ad in self._by_language.items()}

    def all_adapters(self) -> list[LanguageAdapter]:
        """Return all registered adapters sorted by language name."""
        return [self._by_language[k] for k in sorted(self._by_language)]
