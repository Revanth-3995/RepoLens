"""Tier-2 edge resolution package."""

from repolens.resolve.base import ProviderOutput, ResolutionOptions, ResolutionProvider
from repolens.resolve.naive_provider import NaiveNameProvider
from repolens.resolve.native_provider import NativeResolutionProvider
from repolens.resolve.registry import ProviderRegistry, resolve_database, resolve_graph_in_memory

__all__ = [
    "NaiveNameProvider",
    "NativeResolutionProvider",
    "ProviderOutput",
    "ProviderRegistry",
    "ResolutionOptions",
    "ResolutionProvider",
    "resolve_database",
    "resolve_graph_in_memory",
]
