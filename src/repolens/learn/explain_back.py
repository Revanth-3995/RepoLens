"""C3: Deterministic Explain-it-back self-check (keyword coverage only, never a grade)."""

from __future__ import annotations

import re
from typing import Any


def _tokenize(text: str) -> set[str]:
    return {
        t
        for t in re.findall(r"[A-Za-z0-9_]{3,}", text.lower())
        if t not in {"the", "and", "for", "with", "that", "this", "from", "into", "when", "what", "does"}
    }


def evaluate_explain_back(
    target_facts: dict[str, Any],
    user_text: str,
) -> dict[str, Any]:
    """Compare user's explanation against key facts from a function/file lesson (not a grade)."""
    expected_terms: list[str] = []
    # Collect key facts deterministically from lesson payload
    if "identity" in target_facts:
        ident = target_facts["identity"]
        expected_terms.append(str(ident.get("name", "")))
        inputs = target_facts.get("inputs", [])
        if isinstance(inputs, dict):
            inputs = inputs.get("parameters", [])
        for p in inputs:
            expected_terms.append(str(p.get("name", "")))
        for se in target_facts.get("side_effects", []):
            expected_terms.append(str(se.get("category", "")).replace("_", " "))
        for rel in target_facts.get("relationships", {}).get("callees", [])[:5]:
            expected_terms.append(str(rel.get("target", "")).split(".")[-1])
        outputs = target_facts.get("outputs", {})
        if outputs.get("returns") or outputs.get("return_count"):
            expected_terms.append("return")
    elif "roles" in target_facts:
        for r in target_facts.get("roles", []):
            expected_terms.append(str(r.get("role", "")))
        for sym in target_facts.get("symbols", [])[:6]:
            expected_terms.append(str(sym.get("name", "")))

    clean_expected = []
    seen: set[str] = set()
    for term in expected_terms:
        t = term.strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            clean_expected.append(t)

    user_toks = _tokenize(user_text)
    covered: list[str] = []
    missed: list[str] = []
    for term in clean_expected:
        term_toks = _tokenize(term)
        if term_toks and (term_toks & user_toks) or term.lower() in user_text.lower():
            covered.append(term)
        else:
            missed.append(term)

    ratio = round(len(covered) / max(1, len(clean_expected)), 2) if clean_expected else 0.0
    return {
        "notice": "Self-check keyword coverage only (not a grade; RepoLens does not evaluate free-text understanding).",
        "coverage_ratio": ratio,
        "covered_points": covered,
        "missed_points": missed,
        "word_count": len(user_text.split()),
    }
