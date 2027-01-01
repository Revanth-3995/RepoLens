"""Deterministic rule-based question routing and template Q&A engine (no LLM)."""

from repolens.ask.answer import (
    DISCLAIMER_TEXT,
    PLAIN_LABELS,
    answer_question,
    generate_example_questions,
)
from repolens.ask.router import (
    RoutedQuestion,
    load_router_rules,
    route_question,
    router_rules_hash,
)

__all__ = [
    "DISCLAIMER_TEXT",
    "PLAIN_LABELS",
    "RoutedQuestion",
    "answer_question",
    "generate_example_questions",
    "load_router_rules",
    "route_question",
    "router_rules_hash",
]
