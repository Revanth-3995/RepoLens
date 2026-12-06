"""Deterministic O17 Evidence Engine (`repolens.evidence`)."""

from repolens.evidence.builder import (
    SCHEMA_VERSION,
    build_evidence_bundle,
    load_evidence_schema,
    load_evidence_templates,
    validate_evidence_bundle,
)
from repolens.evidence.paths import (
    ALLOWED_EVIDENCE_KINDS,
    PathStep,
    find_evidence_paths,
    node_display_label,
)
from repolens.evidence.render import render_bundle_markdown, render_bundle_text
from repolens.evidence.stats import (
    compute_evidence_stats_for_run,
    compute_evidence_stats_from_bundles,
)

__all__ = [
    "ALLOWED_EVIDENCE_KINDS",
    "SCHEMA_VERSION",
    "PathStep",
    "build_evidence_bundle",
    "compute_evidence_stats_for_run",
    "compute_evidence_stats_from_bundles",
    "find_evidence_paths",
    "load_evidence_schema",
    "load_evidence_templates",
    "node_display_label",
    "render_bundle_markdown",
    "render_bundle_text",
    "validate_evidence_bundle",
]
