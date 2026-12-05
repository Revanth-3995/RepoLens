"""Ingestion package exports."""

from repolens.ingest.discovery import DiscoveredSource, DiscoveryResult, discover_codebase
from repolens.ingest.language import detect_language
from repolens.ingest.snapshot import build_snapshot_record
from repolens.ingest.source_reader import SourceIntegrityError, SourceReader

__all__ = [
    "DiscoveredSource",
    "DiscoveryResult",
    "SourceIntegrityError",
    "SourceReader",
    "build_snapshot_record",
    "detect_language",
    "discover_codebase",
]
