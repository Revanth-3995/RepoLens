"""Versioned, deterministic rule-based question router (zero ML, zero LLM)."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

_RULES_PATH = Path(__file__).resolve().parent / "rules.yaml"

_PRONOUN_TARGETS = frozenset({"it", "this", "that", "this function", "this symbol", "the function"})

_PROSE_PARTICIPLES = frozenset(
    {
        "checked",
        "handled",
        "validated",
        "implemented",
        "stored",
        "configured",
        "initialized",
        "loaded",
        "parsed",
        "sent",
        "logged",
        "created",
        "enforced",
        "verified",
        "processed",
        "rendered",
        "computed",
        "managed",
        "used",
    }
)


@dataclass(frozen=True, slots=True)
class RoutedQuestion:
    """Deterministic parse of a natural-language user question."""

    intent: str
    sub_intent: str
    target: str
    matched_rule: str
    rules_hash: str


@lru_cache(maxsize=1)
def load_router_rules() -> tuple[dict[str, Any], str]:
    """Load versioned regex/token rules from `rules.yaml` with canonical hash."""
    raw = _RULES_PATH.read_bytes()
    data = yaml.safe_load(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ask/rules.yaml must parse to a YAML mapping")
    rhash = hashlib.sha256(raw).hexdigest()[:16]
    return dict(data), rhash


def router_rules_hash() -> str:
    """Return canonical 16-char SHA-256 prefix of `ask/rules.yaml`."""
    _, rhash = load_router_rules()
    return rhash


def _clean_target(raw: str, session_target: str | None = None) -> str:
    txt = raw.strip().strip("`'\"").rstrip("?!.,;:")
    if txt.lower() in _PRONOUN_TARGETS and session_target:
        return session_target.strip()
    return txt


def _looks_like_concept_target(target: str, *, explicit_define: bool = False) -> bool:
    """Reject multi-word prose targets so conceptual queries route cleanly to CONCEPT."""
    if not target:
        return True
    # Paths or qualified names (`a::b`, `a.b`, `a/b`, `_`) look like concrete symbols/files
    if any(ch in target for ch in ("/", "\\", ".", ":", "_")):
        return False
    words = target.lower().split()
    if len(words) > 2:
        return True
    return bool(
        not explicit_define
        and len(words) == 2
        and (words[-1] in _PROSE_PARTICIPLES or words[0] in {"how", "why", "when", "where"})
    )


def route_question(
    query: str,
    *,
    force_intent: str | None = None,
    session_target: str | None = None,
) -> RoutedQuestion:
    """Route a plain-English question deterministically without ML or an LLM."""
    rules, rhash = load_router_rules()
    q = (query or "").strip()

    if force_intent:
        fi = force_intent.strip().upper()
        if fi == "CONCEPT":
            return RoutedQuestion(
                intent="CONCEPT",
                sub_intent="",
                target=q,
                matched_rule="user_override:CONCEPT",
                rules_hash=rhash,
            )

    if not q:
        return RoutedQuestion(
            intent="CONCEPT",
            sub_intent="",
            target="",
            matched_rule="empty_fallback",
            rules_hash=rhash,
        )

    impact = re.match(
        r"(?i)^\s*(?:what\s+(?:breaks|is\s+affected)\s+if\s+(?:I|we)\s+(?:modify|change|edit)"
        r"|(?:what\s+is\s+the\s+)?(?:change\s+)?impact\s+of(?:\s+(?:changing|modifying|editing))?)"
        r"\s+(.+?)\s*[?!.]*\s*$",
        q,
    )
    if impact:
        return RoutedQuestion("IMPACT", "", _clean_target(impact.group(1)), "IMPACT:change", rhash)

    if re.match(
        r"(?i)^\s*(?:explain|describe|summarize)\s+(?:the\s+)?architecture\s+of\s+.+[?!.]*\s*$", q
    ):
        return RoutedQuestion("OVERVIEW", "architecture", "", "OVERVIEW:architecture", rhash)

    ranking = re.match(
        r"(?i)^\s*how\s+does\s+(.+?)\s+(?:rank|sort|score)\s+(?:the\s+)?"
        r"(?:results|matches|candidates|documents|hits)\s*[?!.]*\s*$",
        q,
    )
    if ranking:
        target = _clean_target(ranking.group(1))
        if " " in target:
            target = "_".join(target.split())
        return RoutedQuestion("EXPLAIN", "ranking", target, "EXPLAIN:ranking", rhash)

    intents_sorted = sorted(rules.get("intents", []), key=lambda x: int(x.get("priority", 999)))
    for rule in intents_sorted:
        rname = str(rule["name"])

        if rname == "HOTSPOTS":
            for sub_spec in rule.get("sub_intents", []):
                sub_nm = str(sub_spec["sub"])
                for idx, pat in enumerate(sub_spec.get("patterns", [])):
                    if re.search(pat, q):
                        return RoutedQuestion(
                            intent="HOTSPOTS",
                            sub_intent=sub_nm,
                            target="",
                            matched_rule=f"HOTSPOTS:{sub_nm}[{idx}]",
                            rules_hash=rhash,
                        )
            continue

        if rname == "IMPORTS":
            for sub_spec in rule.get("sub_patterns", []):
                sub_nm = str(sub_spec["sub"])
                for idx, pat in enumerate(sub_spec.get("patterns", [])):
                    m = re.match(pat, q)
                    if m:
                        raw_t = (m.groupdict().get("target") or "").strip()
                        tgt = _clean_target(raw_t, session_target=session_target)
                        if tgt:
                            return RoutedQuestion(
                                intent="IMPORTS",
                                sub_intent=sub_nm,
                                target=tgt,
                                matched_rule=f"IMPORTS:{sub_nm}[{idx}]",
                                rules_hash=rhash,
                            )
            continue

        for idx, pat in enumerate(rule.get("patterns", [])):
            m = re.match(pat, q)
            if not m:
                continue
            gd = m.groupdict()
            raw_t = next((v.strip() for v in gd.values() if v and v.strip()), "")
            tgt = _clean_target(raw_t, session_target=session_target)
            if rname == "OVERVIEW":
                return RoutedQuestion(
                    intent="OVERVIEW",
                    sub_intent="",
                    target=tgt,
                    matched_rule=f"OVERVIEW[{idx}]",
                    rules_hash=rhash,
                )
            if not tgt:
                continue
            explicit_def = rname == "DEFINE" and idx == 0
            if rname in ("DEFINE", "EXPLAIN", "CALLERS", "CALLEES", "TESTS", "FLOW") and _looks_like_concept_target(
                tgt, explicit_define=explicit_def
            ):
                continue
            return RoutedQuestion(
                intent=rname,
                sub_intent="",
                target=tgt,
                matched_rule=f"{rname}[{idx}]",
                rules_hash=rhash,
            )

    return RoutedQuestion(
        intent="CONCEPT",
        sub_intent="",
        target=q,
        matched_rule="fallback:CONCEPT",
        rules_hash=rhash,
    )
